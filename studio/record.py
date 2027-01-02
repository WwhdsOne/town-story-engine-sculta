"""选用本地 Fish Audio Drama 3 时，通过创作者已有的配音环境运行。"""

from hashlib import sha256
from pathlib import Path
import json
import os
import sys
import tempfile

import soundfile as sf


def record(config, plan, folder):
    tools, library = [Path(config[k]).expanduser().resolve() for k in ("tools", "library")]
    os.environ["NOVEL_PROJECT_DIR"] = str(library)
    sys.path.insert(0, str(tools))
    from 合成 import Fish, selected_references, trim_silence

    roles = {
        "user": "我",
        "user2": "Kimi",
        "claude": "Claude小姐",
        "gemini": "Gemini小姐",
        "deepseek": "DeepSeek小姐",
        "qianwen": "千问",
        "gpt": "GPT小姐",
        "grok": "Grok",
        "glm": "GLM",
        "doubao": "豆包",
        **config.get("roles", {}),
    }
    lines = [shot for scene in plan["scenes"] for shot in scene["shots"]]
    names = [roles[shot["actor"]] for shot in lines if shot.get("say")]
    refs = selected_references(library, names)
    fish = Fish()
    for i, shot in enumerate(lines, 1):
        if not shot.get("say"):
            continue
        text = shot["say"]
        ref, transcript = refs[roles[shot["actor"]]]
        key = sha256(ref.read_bytes() + json.dumps([transcript, text, "drama3-v2"]).encode()).hexdigest()
        dest = folder / (key + ".wav")
        if not dest.exists():
            for attempt in range(3):
                try:
                    samples = trim_silence(
                        fish.generate(text, ref, transcript, seed=int(key[:7], 16) + attempt), 44100
                    )
                    break
                except ValueError:
                    if attempt == 2:
                        raise
            with tempfile.TemporaryDirectory(dir=folder) as temp:
                tmp = Path(temp) / "take.wav"
                sf.write(tmp, samples, 44100, subtype="PCM_16")
                tmp.replace(dest)
        print(f"第 {i} 镜 · {shot['actor']} · {sf.info(dest).duration:.2f}s", flush=True)
        shot["voice"] = dest.name
        shot.pop("duration", None)
    return plan


if __name__ == "__main__":
    config, script, folder = map(Path, sys.argv[1:])
    result = record(
        json.loads(config.read_text(encoding="utf8")), json.loads(script.read_text(encoding="utf8")), folder
    )
    script.write_text(json.dumps(result, ensure_ascii=False), encoding="utf8")
