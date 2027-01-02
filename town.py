"""扎啤小镇 Blender 版 · 资产、剧本和影片的本地入口。"""

import argparse
import json
from pathlib import Path
import subprocess
import tempfile

from studio import ROOT, ENGINE, FPS, CACHE, catalog


def series(script, args):
    config_path = ROOT / "local/config.json"
    config = json.loads(config_path.read_text(encoding="utf8"))
    args.voices = CACHE / "voices"
    args.voices.mkdir(exist_ok=True, parents=True)
    if not args.bgm and config.get("bgm"):
        args.bgm = Path(config["bgm"]).expanduser()
    with tempfile.TemporaryDirectory(dir=CACHE) as tmp:
        file = Path(tmp) / "plan.json"
        file.write_text(json.dumps(script, ensure_ascii=False), encoding="utf8")
        subprocess.run(
            [
                Path(config["python"]).expanduser(),
                ROOT / "studio/record.py",
                config_path,
                file,
                args.voices,
            ],
            check=True,
            cwd=ROOT,
        )
        return json.loads(file.read_text(encoding="utf8"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="cmd", required=True)
    commands.add_parser("list", help="查看演员、场景、道具和动作")
    commands.add_parser("build", help="检查 Blender 的 GLB 模型和清单")
    for cmd, help_text in [
        ("plan", "将纯文本展开为可编辑的 JSON 分镜"),
        ("check", "预检分镜与配音时长"),
        ("render", "制作动画、混音和字幕"),
    ]:
        sub = commands.add_parser(cmd, help=help_text)
        sub.add_argument("script", type=Path)
        if cmd == "plan":
            sub.add_argument("--out", type=Path, required=True)
        else:
            sub.add_argument("--voices", type=Path, help="每句一个本地 WAV 文件的目录")
        if cmd == "render":
            sub.add_argument("--backend", choices=["blender"], default="blender", help="使用 Blender EEVEE")
            sub.add_argument(
                "--series", action="store_true", help="用 local/config.json 指向的本地原声线工具自动配音"
            )
            sub.add_argument("--tts", action="store_true", help="本机普通话试音，无需账号或音频素材")
            sub.add_argument("--bgm", type=Path, help="本地音乐文件")
            sub.add_argument("--out", type=Path, help="输出目录，默认 output/剧本名")
            sub.add_argument("--width", type=int, choices=[270, 360, 540, 720, 1080], default=540)
            sub.add_argument("--samples", type=int, choices=range(1, 33), default=6, metavar="1-32")
            sub.add_argument(
                "--jobs",
                type=int,
                choices=range(1, 9),
                help="同时拍摄的场数，默认 1 场",
            )
    args = parser.parse_args()
    from studio.models import compile_all

    if args.cmd == "build":
        compile_all()
        return
    if not (ENGINE / "bounce/core/anim.py").exists():
        raise ValueError("缺少动作库，请重新运行项目安装命令")
    from studio import plan

    if args.cmd == "list":
        for kind in ("cast", "sets", "props"):
            print(kind, " · ".join(f"{k} {v['name']}" for k, v in catalog(kind).items()))
        print("motions", " ".join(plan.MOTIONS))
        return
    script = plan.read(args.script)
    plan.validate(script)
    if getattr(args, "tts", False):
        if args.voices or args.series:
            parser.error("--tts、--series 和 --voices 仅能选择一项")
        from studio.demo_voice import script_voice

        with tempfile.TemporaryDirectory() as tmp:
            args.voices = Path(tmp)
            script_voice(script, args.voices)
            return produce(script, args)
    if getattr(args, "series", False):
        if args.voices:
            parser.error("--series 和 --voices 请选择一项")
        script = series(script, args)
    if args.cmd == "plan":
        args.out.parent.mkdir(parents=True, exist_ok=True)
        with args.out.open("x", encoding="utf8") as f:
            json.dump(script, f, ensure_ascii=False, indent=2)
        return
    return produce(script, args)


def produce(script, args):
    from studio import plan
    from studio.models import compile_all
    from studio.shoot import shoot, used
    import numpy as np

    models = compile_all()
    jobs, captions, voices = [], [], []
    frame, number = 0, 1
    for spec in script["scenes"]:
        job, parts, pcm = plan.bake(spec, number, args.voices)
        for key in used(job):
            if key not in models:
                raise ValueError(f"缺少模型 {key}")
        jobs.append(job)
        voices.append(pcm)
        captions.extend((start + frame, end + frame, who, words) for start, end, who, words in parts)
        number += len(spec["shots"])
        frame += len(job["frames"])
    print(f"{len(jobs)} 场 · {number - 1} 镜 · {frame} 帧 · {frame / FPS:.2f} s", flush=True)
    if args.cmd == "check":
        return
    from studio.export import deliver, font_path

    if captions:
        font_path()
    if args.bgm and not args.bgm.is_file():
        raise ValueError(f"缺少音乐 {args.bgm}")
    if not args.voices:
        print("无对白录音，使用示意口型。可通过 --voices 指定 WAV 目录。")
    paths = shoot(jobs, models, args.width, args.samples, args.jobs, args.backend)
    deliver(
        paths,
        captions,
        np.concatenate(voices),
        args.width,
        args.out or ROOT / "output" / args.script.stem,
        args.bgm,
    )


if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, TypeError, OSError, RuntimeError, subprocess.CalledProcessError) as e:
        raise SystemExit(f"制作失败 · {e}")
