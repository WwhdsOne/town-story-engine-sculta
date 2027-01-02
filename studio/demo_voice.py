"""在本机生成普通话试音。系统没有可用的中文语音时使用 eSpeak NG。"""

import json

from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
import wave

import numpy as np

RATE = 48_000
SAY = "/usr/bin/say"


def _run(*args, data=None):
    return subprocess.run(args, input=data, capture_output=True, timeout=10, check=True).stdout


def _say(folder, lines=None):
    listing = _run(SAY, "-v", "?").decode("utf-8", errors="replace")
    names = re.findall(r"^(.+?)\s+zh[_-]CN\b", listing, re.MULTILINE)
    if not names:
        raise ValueError("No Mandarin voice installed")

    def select(*choices):
        return next((name for key in choices for name in names if name.startswith(key)), names[0])

    male = select("Eddy", "Reed", "Rocko", "Li-mu", "Grandpa")
    female = select("Tingting", "Ting-Ting", "Flo", "Shelley", "Sandy", "Grandma")
    if lines is None:
        phrases = [(male, "大小姐，嫁给我吧！", 152), (female, "笨蛋，", 115), (female, "我愿意。", 180)]
    else:
        phrases = [(male if actor == "user" else female, text, speed) for actor, text, speed in lines]
    for i, (voice, text, speed) in enumerate(phrases):
        _run(SAY, "-v", voice, "-r", str(speed), "-o", folder / f"{i}.aiff", "--", text)


def _espeak(folder):
    import ctypes as c
    import os
    import espeakng_loader

    lib = c.CDLL(espeakng_loader.get_library_path())
    # eSpeak 会截断长路径，只在独立语音进程中切换目录。
    folder = folder.resolve()
    os.chdir(Path(espeakng_loader.get_data_path()).parent)
    data = b"."
    rate = lib.espeak_Initialize(2, 0, data, 0x8000)  # synchronous, no audio device, don't exit
    if rate <= 0:
        raise RuntimeError("Could not initialize eSpeak NG")

    @c.CFUNCTYPE(c.c_int, c.c_void_p, c.c_int, c.c_void_p)
    def collect(samples, count, events):
        if samples and count > 0:
            audio.extend(c.string_at(samples, count * 2))
        return 0

    lib.espeak_SetSynthCallback(collect)
    script = folder / "lines.json"
    if script.exists():
        lines = json.loads(script.read_text(encoding="utf8"))
        phrases = [
            (b"cmn+m3" if who == "user" else b"cmn+f3", text.encode("utf8"), speed)
            for who, text, speed in lines
        ]
    else:
        phrases = [
            (b"cmn-latn-pinyin+m3", b"da4 xiao2 jie3, jia4 gei2 wo3 ba5!", 180),
            (b"cmn-latn-pinyin+f3", b"ben4 dan4,", 155),
            (b"cmn-latn-pinyin+f3", b"wo3 yuan4 yi4.", 185),
        ]
    for i, (voice, text, speed) in enumerate(phrases):
        audio = bytearray()
        if lib.espeak_SetVoiceByName(voice) or lib.espeak_SetParameter(1, speed, 0):
            raise RuntimeError("Missing eSpeak NG Mandarin voice")
        if lib.espeak_Synth(text, c.c_size_t(len(text) + 1), 0, 1, 0, 1, None, None) or not audio:
            raise RuntimeError("eSpeak NG speech synthesis failed")
        with wave.open(str(folder / f"{i}.wav"), "wb") as wav:
            wav.setparams((1, 2, rate, 0, "NONE", "not compressed"))
            wav.writeframes(audio)
    lib.espeak_Terminate()


def _clip(take, limit=None):
    import imageio_ffmpeg

    ffmpeg = (imageio_ffmpeg.get_ffmpeg_exe(), "-v", "error", "-nostdin")
    pcm = ("-ar", str(RATE), "-ac", "1", "-f", "s16le")
    audio = np.frombuffer(_run(*ffmpeg, "-i", take, *pcm, "-"), dtype="<i2")
    active = np.flatnonzero(np.abs(audio.astype(float)) > 100)
    if not active.size:
        raise ValueError("语音为空")
    audio = audio[max(0, active[0] - 240) : active[-1] + 480]
    if limit and len(audio) > limit:
        tempo = f"atempo={len(audio) / limit * 1.03}"
        data = _run(*ffmpeg, *pcm, "-i", "-", "-af", tempo, *pcm, "-", data=audio.tobytes())
        audio = np.frombuffer(data, dtype="<i2")[:limit]
    samples = audio.astype(float)
    if len(samples) < 480 or not samples.any():
        raise ValueError("试音过短，请延长镜头")
    fade = np.linspace(0, 1, 240)
    samples[:240] *= fade
    samples[-240:] *= fade[::-1]
    return (samples * min(26000 / np.abs(samples).max(), 4100 / samples.std())).astype("<i2")


def script_voice(script, destination):
    """为每句生成独立 WAV。保留指定的镜头时长，无指定时按录音长度拍摄。"""
    from .plan import FPS, STEP

    with TemporaryDirectory(dir=destination) as temp:
        folder = Path(temp)
        shots = [s for scene in script["scenes"] for s in scene["shots"]]
        numbered = [(i, s) for i, s in enumerate(shots, 1) if s.get("say")]
        if not numbered:
            return
        lines = [(s["actor"], s["say"], 166 if s["actor"] == "user" else 178) for _, s in numbered]
        try:
            _say(folder, lines)
            ext = "aiff"
        except (OSError, subprocess.SubprocessError, ValueError):
            (folder / "lines.json").write_text(json.dumps(lines, ensure_ascii=False), encoding="utf8")
            subprocess.run(
                [sys.executable, __file__, "--espeak", folder], check=True, timeout=30 + len(lines) * 5
            )
            ext = "wav"
        for i, (number, shot) in enumerate(numbered):
            limit = None
            if "duration" in shot:
                limit = max(1, round(shot["duration"] * FPS) - 2) * STEP
            audio = _clip(folder / f"{i}.{ext}", limit)
            shot["voice"] = f"{number:03}.wav"
            with wave.open(str(destination / shot["voice"]), "wb") as output:
                output.setparams((1, 2, RATE, 0, "NONE", ""))
                output.writeframes(audio.tobytes())


def _speech(folder, extension):
    mix = np.zeros(5 * RATE, dtype="<i2")
    for i, (start, end) in enumerate(((0.25, 2.006), (2.5, 3.14), (3.5, 4.196))):
        slot = mix[round(start * RATE) : round(end * RATE)]
        audio = _clip(folder / f"{i}.{extension}", len(slot))
        slot[: len(audio)] = audio
    return mix


def demo_voice(path: Path):
    """写入单声道 16 位 PCM。两种引擎均无法合成时明确报错。"""
    path.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=path.parent) as temp:
        folder = Path(temp)
        try:
            _say(folder)
            mix = _speech(folder, "aiff")
        except (OSError, subprocess.SubprocessError, ValueError):
            print("Using offline Mandarin speech (eSpeak NG).", file=sys.stderr)
            # 本机离线合成与 macOS 语音使用相同的超时限制。
            try:
                _run(sys.executable, __file__, "--espeak", folder)
                mix = _speech(folder, "wav")
            except (OSError, subprocess.SubprocessError, ValueError) as exc:
                raise RuntimeError("Mandarin speech unavailable. Re-run install-preview.sh.") from exc
    with wave.open(str(path), "wb") as wav:
        wav.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
        wav.writeframes(mix.tobytes())


if __name__ == "__main__" and len(sys.argv) == 3 and sys.argv[1] == "--espeak":
    _espeak(Path(sys.argv[2]))
