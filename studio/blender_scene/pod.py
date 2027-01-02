"""在部署舱上绑定两扇沿轨道压缩收起的门。"""

import bpy


def init(root):
    """返回可反向播放和任意跳帧的开门函数，0 闭合，1 全开。"""
    sides = [[part for part in root.children if part.name.startswith(prefix)] for prefix in ("LT", "RT")]
    if not sides[0] or len(sides[0]) != len(sides[1]):
        raise ValueError("部署舱必须有配对的 LT 和 RT 门扇")
    tracks = []
    for prefix, parts in zip(("Left", "Right"), sides):
        track = bpy.data.objects.new("Pod" + prefix, None)
        root.users_collection[0].objects.link(track)
        track.parent = root
        for part in parts:
            part.parent = track
        tracks.append(track)

    def ease(x):
        x = min(1.0, max(0.0, x))
        return x * x * (3 - 2 * x)

    def animate(progress):
        amount = ease(progress)
        for sign, track in zip((-1, 1), tracks):
            track.location = (sign * 2.57 * amount, 0.12 * ease(progress * 5), 0)
            track.scale.x = 1 - 0.69 * ease((amount - 0.08) / 0.92)

    animate(0.0)
    return animate
