# 角色与穿戴

GLM 学姐使用向两侧展开的黑狐耳、灰白耳绒、窄蕾丝发箍和一条白尖黑尾。耳朵跟随头部，尾巴绕腰后摆动。用 Blender 单独打开 [glm.blend](glm.blend) 可检查 180 帧转身动画。剧本中的造型定义见 [glm.py](../../studio/glm.py)。`scholar.glb` 是侧边 Z 字发饰。

`index.json` 的 `base` 从上游 R6 模型目录加载，`variant` 指定衣装和动作，`face` 指定贴图文件前缀。AI 娘的基础发色、衬色、衣料和饰边读取 `palette` 的十六进制 sRGB 色值。男主礼服的配色记录在 `palette`，实际编辑请修改 `tuxedo.glb` 中对应的线性 RGB 材质。

`wear` 是可增删的 GLB 部件列表。`asset` 不带扩展名，`parent` 是 R6 部位名，`loc` 使用该部位的局部坐标，正 Y 朝前，正 Z 朝上。`scale` 是整体缩放倍率，可选 `rot` 为 XYZ 弧度值。修改 `wear` 即可在下一次载入时更换饰品。索引示例见 [index.json](index.json)。

Blender EEVEE 的 [draw.py](../../studio/blender_scene/draw.py) 导入身体，[wardrobe.py](../../studio/blender_scene/wardrobe.py) 的 `dress` 装配服饰，`update` 每帧更新表情、口型和附件。千问的礼服、帽徽和辫子见 [qianwen.py](../../studio/qianwen.py)。

修改后在项目根目录运行 `./town build`，再用 `./town render examples/reel.json --width 360 --samples 1` 试镜。可以追加 `--out output/cast-eevee` 另存试镜。Windows 请将 `./town` 换成 `.\town.cmd`。

`t` 是绝对秒数。`talk` 在 0 到 1 间变化，超过 0.13 微张，超过 0.5 张大。表情支持 smile、joy、shock、angry 和 love 等。角色会自动眨眼。

`eyes/` 内 150 张 PNG 和千问徽章均由随附的 Pillow 脚本绘制。使用装有 Pillow 的 Python 在本目录运行下列命令可以重新生成。

```sh
python3 faces.py
python3 narrator_faces.py
python3 badge.py
```
