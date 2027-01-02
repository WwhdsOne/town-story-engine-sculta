"""将对白或 JSON 分镜转换为逐帧对齐的声音、镜头和 R6 动作。"""

import json
from math import isfinite, radians, tan
import re
import subprocess
import sys

import numpy as np
from . import ENGINE, FPS, catalog

sys.path[:0] = [str(ENGINE / "bounce" / p) for p in ("core", "moves", "camera")]
import act
import anim
import sit
import walk

HZ = 48000
STEP = HZ // FPS
act.POSES["present"] = {"rarm.swing": 57, "rarm.twist": 15, "larm.raise": 14, "head.nod": 3}
MOTIONS = sorted(set(act.POSES) | {"walk", "run", "nod", "surprise"})
FACES = {p.stem for p in (ENGINE / "assets/generated/faces").glob("*.png")}


def from_text(text):
    cast = catalog("cast")
    names = {r["name"]: k for k, r in cast.items()}
    names.update({r["name"].split()[0] + "小姐": k for k, r in cast.items()})
    names.update(
        {"我": "user", "千问": "qianwen", "千问大小姐": "qianwen", "用户 2.0": "user2", "分身": "user2"}
    )
    scenes = []
    for block in re.split(r"\n\s*\n", text.strip()):
        stage, shots = "lane", []
        for raw in block.splitlines():
            if raw.startswith("@"):
                stage = raw[1:].strip()
                continue
            pair = re.split("[：:]", raw.strip(), maxsplit=1)
            if len(pair) != 2 or not pair[1].strip():
                raise ValueError(f"需要 角色：台词 → {raw}")
            actor, words = map(str.strip, pair)
            actor = names.get(actor, actor.lower())
            alarm = words.endswith(("！", "!"))
            question = words.endswith(("？", "?"))
            emotion = "joy" if any(word in words for word in ("愿意", "新郎", "太好", "开心")) else "shock"
            shots.append(
                dict(
                    actor=actor,
                    say=words,
                    motion=("tada" if emotion == "joy" else "surprise")
                    if alarm
                    else "shrug"
                    if question
                    else ("wave", "point", "hips")[len(shots) % 3],
                    face=emotion if alarm else "sus" if question else "happy",
                )
            )
        keys = list(dict.fromkeys(s["actor"] for s in shots))
        actors = {}
        for i, key in enumerate(keys):
            x = (len(keys) - 1 - 2 * i) * 2.16
            actors[key] = [x, 0, max(-25, min(25, x * 8))]
        scenes.append(dict(set=stage, actors=actors, shots=shots))
    return {"scenes": scenes}


def read(path):
    text = path.read_text(encoding="utf-8-sig")
    return json.loads(text) if path.suffix == ".json" else from_text(text)


def vector(value, size=3):
    return (
        isinstance(value, (list, tuple))
        and len(value) == size
        and all(isinstance(x, (float, int)) and isfinite(x) for x in value)
    )


def validate(plan):
    cast, props, sets = map(catalog, ("cast", "props", "sets"))
    if not plan.get("scenes"):
        raise ValueError("剧本为空")
    for n, scene in enumerate(plan["scenes"], 1):

        def check(ok, what):
            if not ok:
                raise ValueError(f"第 {n} 场，检查 {what}")

        check(scene.get("set") in sets, "set")
        actors = scene.get("actors", {})
        check(actors and scene.get("shots"), "actors / shots")
        for key, xyz in actors.items():
            check(key in cast and vector(xyz), f"演员 {key} [x,y,yaw]")
        for shot in scene["shots"]:
            check(shot.get("actor") in actors, f"未入场的角色 {shot.get('actor')}")
            motion = shot.get("motion", "rest")
            check(motion in MOTIONS, f"动作 {motion}")
            if motion in ("walk", "run"):
                check(vector(shot.get("to"), 2), "移动终点 to")
            check(shot.get("face", "happy") in FACES, "face")
            check(isinstance(shot.get("say", ""), str), "say")
            if "duration" in shot:
                check(0.16 <= shot["duration"] <= 600, "duration 应在 0.16 到 600 秒内")
            if "camera" in shot:
                check(vector(shot["camera"], 6) and shot["camera"][3] > 0, "camera [x,y,z,height,az,el]")
            if "voice" in shot:
                check(re.fullmatch(r"[\w.-]+\.wav", shot["voice"]), "voice 仅接受文件名.wav")
        for item in scene.get("props", []):
            name = item["id"]
            check(name in props, f"道具 {name}")
            if "hand" in item:
                check(item["hand"] in actors and props[name]["hand"], "手持道具和角色")
                check(item.get("bone", "Right Arm") in ("Right Arm", "Left Arm"), "bone")
            for key in ("at", "rotation"):
                if key in item:
                    check(vector(item[key]), key)
            check(0 < item.get("scale", 1) < 100, "scale")
            if "open" in item:
                check(
                    name == "pod" and vector(item["open"], 2) and 0 <= item["open"][0] < item["open"][1],
                    "舱门时段",
                )


def ffmpeg():
    from imageio_ffmpeg import get_ffmpeg_exe

    return get_ffmpeg_exe()


def dialogue(shot, voice_dir, number):
    data = np.empty(0, dtype=np.float32)
    if voice_dir and shot.get("say"):
        fn = voice_dir / shot.get("voice", f"{number:03}.wav")
        if not fn.is_file():
            raise ValueError(f"缺少配音 {fn}")
        raw = subprocess.check_output(
            [
                ffmpeg(),
                "-nostdin",
                "-loglevel",
                "error",
                "-f",
                "wav",
                "-i",
                fn.resolve(),
                "-ac",
                "1",
                "-ar",
                str(HZ),
                "-f",
                "f32le",
                "-",
            ]
        )
        data = np.frombuffer(raw, dtype="<f4")
        if not data.size or not np.all(np.isfinite(data)):
            raise ValueError(f"配音无效 {fn}")
    seconds = shot.get(
        "duration", len(data) / HZ + 0.23 if data.size else max(1.1, len(shot.get("say", "")) * 0.19 + 0.4)
    )
    count = round(seconds * FPS)
    if len(data) > count * STEP:
        raise ValueError(f"第 {number} 句配音长于镜头，请移除 duration 自动对齐")
    offset = min(STEP * 2, count * STEP - len(data))
    pcm = np.pad(data, (offset, count * STEP - offset - len(data)))
    if data.size:
        amp = np.max(np.abs(pcm.reshape(count, STEP)), axis=1)
        lips = np.where(amp < 0.028, 0, np.minimum(0.96, amp * 2.8))
    else:
        lips = (
            np.resize([0, 0.36, 0.9, 0.55, 0.13, 0.71, 0.42, 0], count)
            if shot.get("say")
            else np.zeros(count)
        )
    return count, pcm, lips


def bake(spec, first=1, voice_dir=None):
    cast = catalog("cast")
    shots = spec["shots"]
    tracks = [dialogue(shot, voice_dir, first + i) for i, shot in enumerate(shots)]
    total = sum(n for n, _, _ in tracks)
    scene = anim.Scene(f"take{first}", total / FPS, set_name=spec["set"])
    actors = {}
    starts = dict(spec["actors"])
    for key, (x, y, yaw) in starts.items():
        a = actors[key] = scene.actor(key, cast[key]["base"], x=x, y=y, yaw=yaw)
        a.face(0, "happy")
        a.key(0, act.POSES["rest"])
        sit.hold(a, 0, scene.duration, kind="alive")
        for channel in a.ch.values():
            channel.keys = [k for k in channel.keys if k[0] < scene.duration]
    frame = 0
    for i, (shot, (n, _, _)) in enumerate(zip(shots, tracks)):
        t, duration = frame / FPS, n / FPS
        who = shot["actor"]
        a = actors[who]
        x, y, yaw = starts[who]
        sign = -1 if i % 2 else 1
        motion, face = shot.get("motion", "rest"), shot.get("face", "happy")
        if motion in ("walk", "run"):
            x2, y2 = shot["to"]
            walk.walk(a, t, x2, y2, scene=scene, gait=motion)
            starts[who] = [x2, y2, yaw]
        elif motion == "wave":
            act.wave(a, t, n=2 if duration > 1 else 1, face=face, scene=scene)
        elif motion == "surprise":
            act.shock(a, t, scene=scene)
        elif motion == "nod":
            act.nod(a, t, scene=scene)
        else:
            act.pose(a, t, motion, face=face, scene=scene)
        a.face(t, face)
        act.look(a, t + 0.08, 6 * sign, 4, -5 * sign, scene=scene)
        if duration > 1:
            act.look(a, t + 0.65 * duration, -5 * sign, -4, 4 * sign, scene=scene)
        for k, actor in actors.items():
            if k != who:
                act.look(actor, t + 0.14, 12 if starts[k][0] > x else -12, 0, 3 * sign, scene=scene)
        tx, ty, tz, h, az, el = shot.get(
            "camera", [x, y + 0.12, 3.64, 8.4 if i % 2 == 0 else 7.65, yaw * 0.57 + sign * 10, 4]
        )
        dist = h / (2 * tan(radians(47 / 2)))
        camera = scene.cut(t, tx=tx, ty=ty, tz=tz, dist=dist, az=az, el=el, fov=47, roll=2 * sign)
        camera.move(t, min(2.5, duration), dist=dist * 0.90, az=az - 10 * sign, roll=0)
        if motion in ("walk", "run") and "camera" not in shot:
            camera.follow(a)
        frame += n
    job = scene.bake(FPS)
    job["items"] = spec.get("props", [])
    parts = []
    frame = 0
    for shot, (n, _, lips) in zip(shots, tracks):
        who = shot["actor"]
        for j, w in enumerate(lips):
            st = job["frames"][frame + j]["actors"][who]
            st["talk"] = round(float(w), 2)
        if shot.get("say"):
            parts.append((frame, frame + n, who, shot["say"]))
        frame += n
    return job, parts, np.concatenate([d for _, d, _ in tracks])
