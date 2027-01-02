# 扎啤小镇制作引擎 · Blender 版

写两句对白，选好演员和片场，就能在本机拍一条带普通话配音、口型和字幕的竖屏 3D 动画。**9 位 AI 娘、1 位男主、5 个片场和 15 件道具**都能直接用。

[安装 Skill](skills/town-studio/SKILL.md) · [安装测试记录](https://github.com/WwhdsOne/town-story-engine-blender/actions/workflows/install.yml) · [下载九位 AI 娘模型](#models) · [全员图鉴](docs/cast.jpg) · [B 站找 UP 主](https://space.bilibili.com/85778548)

## 一句话安装 · One-line install

把下面任一句发给能运行本地命令的编程助手。

> 请从 https://github.com/WwhdsOne/town-story-engine-blender 安装扎啤小镇制作引擎，为这台 Windows 或 Mac 装齐依赖，用 Blender EEVEE 试拍并验证带普通话配音和中文字幕的样片，然后给我看 MP4。

> Install Town Story Engine from https://github.com/WwhdsOne/town-story-engine-blender with all dependencies on this Windows PC or Mac, render and verify a sample with Mandarin dialogue and Chinese subtitles in Blender EEVEE, then show me the MP4.

也可在终端运行对应的一行命令。首次安装需要联网，脚本会下载并执行本仓库代码。可先查看 [Mac 脚本](install-preview.sh) 和 [Windows 脚本](install.ps1)。

**macOS 终端**

```sh
curl -fsSL --retry 3 https://raw.githubusercontent.com/WwhdsOne/town-story-engine-blender/main/install-preview.sh | /bin/sh
```

**Windows PowerShell**

```powershell
Invoke-RestMethod https://raw.githubusercontent.com/WwhdsOne/town-story-engine-blender/main/install.ps1 | Invoke-Expression
```

**自动安装支持 Apple Silicon Mac 和 Windows x64**，默认装到用户主目录下的 `Town-Blender`，无需预装 Git 或 Python。安装器准备 Python、FFmpeg、中文字库、离线语音和动作素材，优先复用 Blender 5.x。若本机缺少 Blender，安装器从官方获取 5.3.1，验证校验值后装到项目的 `.cache/studio/blender/`。Intel Mac 需自备兼容的 Blender 5.x 才能渲染，可先用 `--check-only` 验证剧本与模型。

安装器检查 35 个 GLB，试拍[街头请柬](examples/quick.json)并逐帧核对有声 MP4，末尾打印 `output/quick-*/video.mp4`。相同目录再次运行会沿用已有代码。升级、指定安装目录或只检查环境，请看[本地安装说明](skills/town-studio/SKILL.md)。

<a id="models"></a>

## 九位 AI 娘的 Blender 模型

点击角色名直接下载对应的 `.blend`。用 Blender 5.x 打开后按空格，能看到 7.5 秒的转身试镜。每份文件都带有角色、服装、贴图、关键帧、灯光和摄影机，可离线编辑和渲染。

| [千问大小姐](https://raw.githubusercontent.com/WwhdsOne/town-story-engine-blender/main/assets/cast/qianwen.blend) · `qianwen` | [GPT 龙娘](https://raw.githubusercontent.com/WwhdsOne/town-story-engine-blender/main/assets/cast/gpt.blend) · `gpt` | [Gemini 猫娘](https://raw.githubusercontent.com/WwhdsOne/town-story-engine-blender/main/assets/cast/gemini.blend) · `gemini` |
| :---: | :---: | :---: |
| [DeepSeek 小鲸鱼](https://raw.githubusercontent.com/WwhdsOne/town-story-engine-blender/main/assets/cast/deepseek.blend) · `deepseek` | [Claude 老师](https://raw.githubusercontent.com/WwhdsOne/town-story-engine-blender/main/assets/cast/claude.blend) · `claude` | [GLM 学姐](https://raw.githubusercontent.com/WwhdsOne/town-story-engine-blender/main/assets/cast/glm.blend) · `glm` |
| [Grok 妹妹](https://raw.githubusercontent.com/WwhdsOne/town-story-engine-blender/main/assets/cast/grok.blend) · `grok` | [豆包店主](https://raw.githubusercontent.com/WwhdsOne/town-story-engine-blender/main/assets/cast/doubao.blend) · `doubao` | [用户 2.0](https://raw.githubusercontent.com/WwhdsOne/town-story-engine-blender/main/assets/cast/user2.blend) · `user2` |

<p align="center">
  <img src="docs/glm.webp" width="234" alt="GLM 学姐转身试镜，黑狐耳随头部转动，白尖黑尾从腰后摆动">
  <img src="docs/cast.jpg" width="390" alt="Blender 实拍角色图鉴，九位 AI 娘和用户">
</p>

剧本里使用表中的 ID 或角色名，例如 `glm：同一篇论文，隔三天换一个研究对象。`

拍摄时引擎按[角色索引和造型代码](assets/cast/README.md)装配人物。单独编辑试镜文件不会改动剧本中的角色。

想加新角色？欢迎带上能分享的模型源码、索引和试镜图[提交 PR](https://github.com/WwhdsOne/town-story-engine-blender/pulls)，也可以去 [UP 主的 B 站空间](https://space.bilibili.com/85778548) 留言，告诉我你想看谁出场。

## 试拍两行台词

[花园求婚](examples/wedding.txt) 中，第一行指定场景，接下来每人说一句。

```text
@vows
我：大小姐，嫁给我吧！
千问大小姐：我愿意。
```

**macOS**

```sh
cd ~/Town-Blender
./town render examples/wedding.txt --tts --width 360
```

**Windows PowerShell**

```powershell
Set-Location "$HOME\Town-Blender"
.\town.cmd render examples\wedding.txt --tts --width 360
```

打开 `output/wedding/video.mp4`。把 `@vows` 换成 `@council`，求婚就变成了在会议厅答辩。把“我”换成“分身”，就轮到用户 2.0 求婚。下面示例在项目根目录执行，Windows 请把 `./town` 换成 `.\town.cmd`。

## 渲染与复拍

三维动画全程使用 Blender 5.x。EEVEE 直接渲染项目内的 GLB 模型，Python 调度 [Town Story Engine](https://github.com/CocajolaOffical/town-story-engine) 的 R6 动作和运镜，FFmpeg 合成画面、字幕和声音。可设置 `BLENDER` 选择可执行文件，macOS 指向应用包内的 `Contents/MacOS/Blender`，Windows 指向 `blender.exe`。拍摄需要支持 EEVEE 的图形设备。启动或渲染失败时会停止并报告原因。

默认逐场拍摄。多场剧本可用 `--jobs 2` 并行，代价是更高的内存峰值。终端显示“复用”表示使用了已拍的帧，更改输出目录不会强制重拍。只想重剪字幕或换音乐时，保持镜头、动作、口型及时长不变即可。

## 从对白到分镜

每行写角色和台词，空行切场，场首用 `@场景ID` 指定布景。角色可用清单里的 ID 或展示名。将个人剧本保存在不入库的 `local/` 目录。

```text
@lane
我：大小姐，你怎么又给我送请柬了？
千问大小姐：笨蛋，这次轮到你当新郎啦！

@vows
user2：我愿意。
```

```sh
./town render examples/first.txt --tts
./town plan examples/first.txt --out local/cuts.json
./town check local/cuts.json
./town render local/cuts.json --tts --width 1080 --samples 6
```

纯文本模式按照说话顺序、句尾标点和关键词安排站位、表情、动作和推镜。需要精确机位、手持物或走位时先用 `plan` 展开，再改 JSON。建议把长独白分成多个镜头。已有分镜可反复渲染，`plan` 拒绝覆盖已编辑的文件。

| 位置 | 可填写的内容 |
|---|---|
| 场景 | `set` 选 lane、vows、lab、cafe 或 council，`actors` 按角色填写 [X, Y, 朝向角度] |
| 镜头 | `actor` 必须在场，`say` 可省略，`duration` 以秒计。默认由录音时长或字数决定 |
| 表演 | `motion` 从 `list` 的动作名选择，walk 和 run 另填 `to: [x, y]`。`face` 常用 happy、sus、shock、joy、blushing |
| 摄影 | `camera` 为 [目标 X, Y, Z, 取景高度, 方位角, 俯角]。省略时对准发言人 |
| 道具 | `props` 是整场可见的物品列表。`{"id":"invitation","hand":"user"}` 会跟随手臂。大型物品用 `at` 放置，部署舱用 `open: [起始秒, 结束秒]` |
| 制作 | `--out` 指定输出文件夹，默认 `output/剧本名/`。同名导出会替换其 video.mp4、audio.wav 和 subtitles.srt |

试镜可选 `--samples 1`，默认值为 `--samples 6`。完整示例见 [6 场 12 镜全员剧本](examples/reel.json)。

## 原声线和音乐

**本机配音**　`--tts` 优先用 macOS 系统普通话语音，Windows 和没有可用系统声音的 Mac 用离线 eSpeak NG。与 `--voices`、`--series` 三选一。不选时输出静音对白和示意口型。

**已有录音**　用 `--voices` 指向本地 WAV 目录，默认按全片镜头号读取 001.wav、002.wav 等。没有台词的镜头也占号，但无需录音。镜头可用 `voice` 指定其他 WAV 文件名。提供的镜头长度不足时会报错，删除 `duration` 可自动对齐。口型由 24 fps 音量包络驱动，字幕按标点和字数拆分。

```sh
./town render examples/reel.json --voices local/takes --bgm local/music.wav --width 1080
```

**原系列本地自动配音**　已有「制作工具」的电脑可在 `local/config.json` 中配置路径，然后运行以下命令。这里的 Python 是安装了本地 Fish 推理依赖的解释器。适配器调用既有的 `合成.py`、`Fish`、`selected_references` 和 `trim_silence`。不带这套工具的电脑可使用上面的 WAV 流程。

```json
{
  "python": "~/制作工具/.venv/bin/python",
  "tools": "~/制作工具",
  "library": "~/AI娘小故事",
  "bgm": "~/音乐/小镇.wav",
  "roles": {"user2": "Kimi"}
}
```

```sh
./town render examples/first.txt --series --width 1080
```

`--series` 对有对白的镜头按新录音计算长度，保留无对白镜头的指定时长。录音缓存在本地，按台词、参考音频和参考文本复用。角色库读取 `角色库/角色名/声线.wav` 和同名 TXT。背景音乐可省略，传入时自动循环、淡入淡出并在讲话时压低。`--bgm` 会覆盖本地配置。只使用已获授权的素材。

## 资产库与复用

- [角色](assets/cast/README.md) 包含 10 套人物配置、10 件 GLB 穿戴和 150 张表情口型贴图。原版身体、男主帽子、AI 娘的发型与服饰按 R6 关节装配，裙摆、耳朵和翅膀能随动作摆动。
- [场景](assets/sets/README.md) 用 10 个 GLB 建筑与陈设模块拼出 5 个片场。花草、字牌和灯光由布局生成。
- [道具](assets/props/index.json) 共 15 件，12 件可手持。`at` 是位置，手持时采用骨骼局部坐标，`rotation` 用 XYZ 角度，`scale` 为等比缩放。用 `present` 可以降低举物高度。
- 在 Blender 里导入 `assets/cast`、`assets/sets`、`assets/props` 的 GLB。按 +Z 向上、+Y 朝前编辑。保留节点名、原点和比例，导出不带父级的网格，格式选 glTF Binary，网格和贴图内嵌。新增模型还需在相应的 `index.json` 登记。用 `./town build` 检查。
- `.cache/scenes` 按场缓存画面，包含所用 GLB 的内容指纹。同名替换模型会更新用到它的镜头。早期版本的缓存键不同，首次拍摄需要重新生成画面。旧集若另有固定的帧清单，请按该集的复剪说明操作。

## 来源与文件边界

原引擎固定在 [709befb](https://github.com/CocajolaOffical/town-story-engine/tree/709befb)。Git 克隆通过子模块获取，命令安装只提取所需的素材、角色导入、布景、动作、运镜和调色代码。项目代码见 [MIT 许可](LICENSE)，第三方模型、字体等各自保留原许可，参见[上游说明](https://github.com/CocajolaOffical/town-story-engine#license)。本仓库不附带私人录音、系列声线模型、配乐或账号凭证。`local/`、`.cache/` 和 `output/` 默认不提交。
