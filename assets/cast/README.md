# 角色与穿戴

## 在 Blender 里试镜

九位 AI 娘各有一份独立的 Blender 工程。下载单个 `.blend` 文件，用 Blender 5.x 打开，按空格播放 7.5 秒转身动画（24 fps，共 180 帧）。贴图和关键帧都在文件里，无需安装小镇引擎。

| 角色 | 剧本 ID | 试镜工程 |
| --- | --- | --- |
| 千问大小姐 | `qianwen` | [qianwen.blend](qianwen.blend) |
| GPT 龙娘 | `gpt` | [gpt.blend](gpt.blend) |
| Gemini 猫娘 | `gemini` | [gemini.blend](gemini.blend) |
| DeepSeek 小鲸鱼 | `deepseek` | [deepseek.blend](deepseek.blend) |
| Claude 老师 | `claude` | [claude.blend](claude.blend) |
| GLM 学姐 | `glm` | [glm.blend](glm.blend) |
| Grok 妹妹 | `grok` | [grok.blend](grok.blend) |
| 豆包店主 | `doubao` | [doubao.blend](doubao.blend) |
| 用户 2.0 | `user2` | [user2.blend](user2.blend) |

## 在剧本里使用角色

用表中的 ID 指定演员。引擎拍摄时按[角色索引](index.json)、GLB 穿戴和造型代码重新装配角色，单独修改试镜工程不会改变剧本成片。

GLM 学姐使用向两侧展开的黑狐耳、灰白耳绒、窄蕾丝发箍和一条白尖黑尾。耳朵跟随头部，尾巴绕腰后摆动。剧本中的造型定义见 [glm.py](../../studio/glm.py)。`scholar.glb` 是侧边 Z 字发饰。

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
