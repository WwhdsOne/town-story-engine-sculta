"""应用系列鲜艳调色，合成字幕和音轨。"""

from collections import deque
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from pathlib import Path
import math
import os
import re
import subprocess
import sys
import tempfile
import wave

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from . import ENGINE, FPS, ROOT
from .plan import HZ, STEP, ffmpeg

sys.path.insert(0, str(ENGINE / "bounce/tools"))
import grade

cv2.setNumThreads(1)
colors = dict(
    user="#ffe279",
    user2="#ffbdde",
    claude="#ffd3a0",
    qianwen="#dfccff",
    deepseek="#a4eaff",
    grok="#ffc99b",
    gemini="#dfd2ff",
    doubao="#ffbabb",
    glm="#a9f4ee",
)
preset = grade.PRESETS["vivid"]
z, y, x = np.mgrid[0:33, 0:33, 0:33]
table = grade.grade(
    np.stack((x, y, z), axis=-1).reshape(-1, 33, 3).astype("float32") / 32, dict(preset, clarity=0)
)
lut = ImageFilter.Color3DLUT(33, table.reshape(-1, 3))


def font_path():
    candidates = [
        os.environ.get("TOWN_FONT"),
        ROOT / ".cache/studio/NotoSansSC.ttf",
        Path.home() / "Library/Fonts/NotoSansSC[wght].ttf",
        "/System/Library/Fonts/PingFang.ttc",
        "/System/Library/Fonts/STHeiti Medium.ttc",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
        "C:/Windows/Fonts/msyhbd.ttc",
    ]
    for candidate in candidates:
        if candidate and Path(candidate).is_file():
            return str(candidate)
    raise ValueError("请用 TOWN_FONT 指定本机中文字体")


def captions(parts):
    for start, end, who, text in parts:
        units = re.findall(r"[^，。！？、…；]+[，。！？、…；]*", text)
        chunks = []
        for phrase in units or [text]:
            if chunks and len(chunks[-1] + phrase) <= 11:
                chunks[-1] += phrase
            else:
                chunks.append(phrase)
        t = start
        used = 0
        for i, phrase in enumerate(chunks):
            used += len(phrase)
            stop = end if i == len(chunks) - 1 else round(start + (end - start) * used / len(text))
            if stop > t:
                yield t, stop, who, phrase.rstrip("，。") or phrase
            t = stop


def stamp(n):
    ms = round(n * 1000 / FPS)
    return f"{ms // 3600000:02}:{ms // 60000 % 60:02}:{ms // 1000 % 60:02},{ms % 1000:03}"


@lru_cache(256)
def sticker(width, who, words):
    size = max(12, round(width * 0.079))
    font = ImageFont.truetype(font_path(), size)
    if hasattr(font, "get_variation_axes"):
        try:
            axes = font.get_variation_axes()
            font.set_variation_by_axes(
                [a["maximum"] if a["name"] == b"Weight" else a["default"] for a in axes]
            )
        except OSError:
            pass
    lines = max(1, math.ceil(font.getlength(words) / (0.88 * width)))
    count = math.ceil(len(words) / lines)
    words = "\n".join(words[k : k + count] for k in range(0, len(words), count))
    edge = max(1, round(size * 0.10))
    tile = Image.new("RGBA", (width, round((lines + 1) * size * 1.24)))
    d = ImageDraw.Draw(tile)
    for dy, color in [(edge, "#100913"), (0, colors.get(who, "white"))]:
        d.multiline_text(
            (width / 2, tile.height / 2 + dy),
            words,
            font=font,
            fill=color,
            stroke_width=edge,
            stroke_fill="#171220",
            anchor="mm",
            align="center",
            spacing=edge * 2,
        )
    return tile


def compose(path, width, label):
    bgr = cv2.imdecode(np.fromfile(path, np.uint8), cv2.IMREAD_COLOR)
    h = width * 16 // 9
    if bgr is None or bgr.shape != (h, width, 3):
        raise ValueError(f"坏帧 {path}")
    small = cv2.resize(bgr, (width // 6, h // 6), interpolation=cv2.INTER_AREA)
    low = cv2.GaussianBlur(small, (0, 0), preset["clarity_sigma"] * width / 6)
    img = cv2.addWeighted(bgr, 1.135, cv2.resize(low, (width, h)), -0.135, 0)
    im = Image.fromarray(cv2.cvtColor(img, cv2.COLOR_BGR2RGB)).filter(lut)
    if label:
        who, words, tick = label
        tile = sticker(width, who, words)
        if tick in (0, 1, 2, 3):
            scale = [0.93, 1.025, 1.047, 1.024][tick]
            tile = tile.resize(
                (round(tile.width * scale), round(tile.height * scale)), Image.Resampling.BICUBIC
            )
        im.paste(tile, ((width - tile.width) // 2, round(h * 0.777 - tile.height / 2)), tile)
    return im.tobytes()


def verify(video, count):
    # 分批解码，长视频的验收不需要把音视频帧全部装入内存。
    def decoded_size(stream, options):
        command = [
            ffmpeg(),
            "-v",
            "error",
            "-xerror",
            "-nostdin",
            "-i",
            video,
            "-map",
            stream,
            *options,
            "pipe:1",
        ]
        with subprocess.Popen(command, stdout=subprocess.PIPE) as process:
            size = 0
            while block := process.stdout.read(256 * 1024):
                size += len(block)
        if process.returncode:
            raise RuntimeError("无法完整解码成片")
        return size

    # 逐帧完整解码后只计数，裁出固定大小的区域，省去整帧缩放。
    pixels = decoded_size("0:v:0", ["-vf", "crop=16:16,format=gray", "-f", "rawvideo"])
    samples = decoded_size("0:a:0", ["-ac", "1", "-ar", str(HZ), "-f", "s16le"]) // 2
    if pixels != count * 256 or abs(samples - count * STEP) >= STEP:
        raise RuntimeError("导出后音画检查失败")


def mix(audio, bgm, path):
    if bgm:
        if not bgm.is_file():
            raise ValueError(f"没有找到本地 BGM {bgm}")
        data = subprocess.check_output(
            [
                ffmpeg(),
                "-v",
                "error",
                "-nostdin",
                "-protocol_whitelist",
                "file,pipe",
                "-i",
                bgm.resolve(),
                "-t",
                str(len(audio) / HZ),
                "-ar",
                str(HZ),
                "-ac",
                "1",
                "-f",
                "f32le",
                "-",
            ]
        )
        bed = np.frombuffer(data, "<f4")
        if len(bed) < STEP:
            raise ValueError("BGM 太短")
        bed = np.resize(bed, len(audio))
        rms = np.sqrt(np.mean(audio.reshape(-1, STEP) ** 2, axis=1))
        mask = np.convolve(np.pad((rms > 0.012).astype(float), 3), np.ones(7) / 7, mode="valid")
        gain = (0.058 - 0.029 * mask).repeat(STEP).astype(np.float32)
        fade = min(HZ // 3, len(audio) // 2)
        gain[:fade] *= np.linspace(0, 1, fade)
        gain[-fade:] *= np.linspace(1, 0, fade)
        audio = audio + bed * gain / max(0.0001, float(np.sqrt(np.mean(bed**2))))
    audio = audio * min(1.0, 0.93 / max(0.001, float(np.max(np.abs(audio)))))
    with wave.open(str(path), "wb") as f:
        f.setparams((1, 2, HZ, 0, "NONE", ""))
        f.writeframes((audio * 32767).astype("<i2").tobytes())


def write_frames(stream, render, frames, workers=4):
    """按帧号写入，保留两轮任务，让下一帧与编码并行。"""
    with ThreadPoolExecutor(workers) as pool:
        pending = deque()
        for frame in frames:
            pending.append(pool.submit(render, frame))
            if len(pending) == 2 * workers:
                stream.write(pending.popleft().result())
        for task in pending:
            stream.write(task.result())


def deliver(paths, parts, audio, width, target, bgm=None):
    if len(audio) != len(paths) * STEP:
        raise ValueError("声画长度不同")
    target.mkdir(parents=True, exist_ok=True)
    labels = [None] * len(paths)
    srt = []
    for i, (a, b, who, words) in enumerate(captions(parts), 1):
        labels[a:b] = [(who, words, n - a) for n in range(a, b)]
        srt.append(f"{i}\n{stamp(a)} --> {stamp(b)}\n{words}\n\n")
    with tempfile.TemporaryDirectory(dir=target) as temp:
        work = Path(temp)
        (work / "subtitles.srt").write_text("".join(srt), encoding="utf8")
        mix(audio, bgm, work / "audio.wav")
        video = work / "video.mp4"
        cmd = [
            ffmpeg(),
            "-v",
            "error",
            "-nostdin",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "-s",
            f"{width}x{width * 16 // 9}",
            "-r",
            str(FPS),
            "-i",
            "pipe:0",
            "-i",
            work / "audio.wav",
            "-vf",
            "scale=in_range=full:out_range=tv:out_color_matrix=bt709,format=yuv420p",
            "-colorspace",
            "bt709",
            "-color_primaries",
            "bt709",
            "-color_trc",
            "bt709",
            "-c:v",
            "libx264",
            "-preset",
            "fast",
            "-threads",
            "6",
            "-crf",
            "17",
            "-g",
            "48",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-movflags",
            "+faststart",
            video,
        ]

        def frame(n):
            return compose(paths[n], width, labels[n])

        with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:
            write_frames(proc.stdin, frame, range(len(paths)))
            proc.stdin.close()
            if proc.wait():
                raise RuntimeError("FFmpeg 编码失败")
        verify(video, len(paths))
        for name in ("audio.wav", "subtitles.srt", "video.mp4"):
            (work / name).replace(target / name)
        print(f"完成 · {len(paths)} 帧 · {len(paths) / FPS:.2f} s · {target / 'video.mp4'}")
