---
name: town-studio
description: 安装、检查或修复扎啤小镇的 Blender 工作流，为 Windows x64 和 Apple Silicon Mac 配置依赖，验证 Blender EEVEE 有声试拍，并将用户的 TXT 剧本或 JSON 分镜渲染为带字幕的竖屏动画。
---

# 扎啤小镇制作引擎 · Blender 工作流

[公开仓库](https://github.com/WwhdsOne/town-story-engine-blender) · [剧本和素材说明](https://github.com/WwhdsOne/town-story-engine-blender#readme) · [B 站主页](https://space.bilibili.com/85778548)

## 一句话安装 · One-sentence install

> 请从 https://github.com/WwhdsOne/town-story-engine-blender 安装扎啤小镇制作引擎，为这台 Windows 或 Mac 装齐依赖，用 Blender EEVEE 试拍并验证带普通话配音和中文字幕的样片，然后给我看 MP4。

> Install Town Story Engine from https://github.com/WwhdsOne/town-story-engine-blender with all dependencies on this Windows PC or Mac, render and verify a sample with Mandarin dialogue and Chinese subtitles in Blender EEVEE, then show me the MP4.

## 安装和补齐依赖

先确认用户要求与当前平台。仅询问用法时直接说明，仅要求检查时先只读检查。自动安装支持 Apple Silicon Mac 和 Windows x64。Intel Mac 需要自行提供兼容的 Blender 5.x，缺少时可以先预检。其他平台请说明当前支持范围。

首次联网安装默认使用用户主目录下的 `Town-Blender`。用对应平台的命令即可，无需预装编译器、Git 或 Python。已有工程、指定目录或只装环境时，按下方本地入口执行。不要把项目安装到 Agent 的技能目录。

**macOS 终端**

```sh
curl -fsSL --retry 3 https://raw.githubusercontent.com/WwhdsOne/town-story-engine-blender/main/install-preview.sh | /bin/sh
```

**Windows PowerShell**

```powershell
Invoke-RestMethod https://raw.githubusercontent.com/WwhdsOne/town-story-engine-blender/main/install.ps1 | Invoke-Expression
```

**已有仓库或下载好的安装脚本**

| 操作 | macOS | Windows PowerShell |
| --- | --- | --- |
| 在仓库根目录安装并试拍 | `sh install-preview.sh --local` | `powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\install.ps1 -Local` |
| 指定目录时替换本地参数 | `--target "/路径/项目"` | `-Target "D:\项目\小镇"` |
| 安装并预检，跳过渲染 | 追加 `--check-only` | 追加 `-CheckOnly` |

安装器把 uv、Python 3.12、FFmpeg、配音依赖和 Noto Sans SC 字体放在项目的 `.cache/studio/` 下。它会准备锁定版本的原引擎角色、动作、镜头和调色文件，校验下载的工具包、字体及上游素材归档。已有 Git 克隆会核对子模块。遇到不兼容的旧目录或子模块改动，保留用户文件，改用新目录安装。下载失败可重试，不跳过摘要校验。

**Blender**　Apple Silicon 和 Windows x64 优先复用已安装的 Blender 5.x。可在安装或渲染前将 `BLENDER` 设为可执行文件的完整路径，macOS 指向应用包中的 `Contents/MacOS/Blender`，Windows 指向 `blender.exe`。如无兼容版本，安装器会从 Blender 官方下载 5.3.1，核对 SHA-256 后放入项目的 `.cache/studio/blender/`。若这一步失败，报告原因并排查。

**升级旧项目**　已有目录会沿用本地源码。Git 克隆先确认分支和本地改动，在干净的主分支上执行 `git pull --ff-only`，再按表中第一行安装。若本地克隆与远程已无共同历史，或使用归档安装的旧项目，请用最新版安装脚本指定新的空目录，再迁移自己的剧本和素材。保留原有本地改动。

## 自动验收与交付

默认安装先检查编码器和中文字幕字形，预检 `examples/quick.json`，再运行 `render examples/quick.json --tts --width 360`。安装器会核对 GLB 模型、检查字幕与 WAV、逐帧解码 MP4，并确认有可听的音轨。样片为 360×640、24 fps，每次试拍另存至 `output/quick-*/`。

等待安装器成功退出并打印 `Preview ready`。抽看对白处的角色、口型和字幕，试听配音，向用户交付实际生成的 `video.mp4` 路径和预览。若只执行了安装预检，明确说明尚未出片。失败时定位出错的下载、依赖、脚本或镜头，修复后复测。

## Blender 与模型

使用 Blender EEVEE 拍摄。缺少兼容版本或拍摄失败时先排查。默认逐场拍摄，内存充足可用 `--jobs 2`。试拍以实际日志里的 `Blender EEVEE` 和设备名为准。标为“复用”的场景读取了缓存，更改输出目录不会强制重拍。

试镜时，从[角色表](../../assets/cast/README.md)查找九位 AI 娘的 ID，用 Blender 5.x 单独打开对应的 `assets/cast/<id>.blend`。每份工程都已打包贴图，按空格可播放 7.5 秒转身动画。

剧本拍摄时，引擎按角色索引、GLB 穿戴和造型代码重新装配人物。修改独立试镜工程不会自动更新剧本中的角色。要调整拍摄用的 GLB，请用 Blender 编辑 `assets/` 下的模型，保留节点名和原点，贴图内嵌。GLM 学姐的狐耳与狐尾由 `studio/glm.py` 生成。修改后运行 `./town build` 核对资产并试拍受影响的场景。需要 Windows 命令时使用 `.\town.cmd`。

## 制作自己的故事

在项目根目录运行启动器，无需激活虚拟环境。先用 `list` 查看角色、场景、动作和道具。将用户的 UTF-8 剧本保存在 `local/`，按需用 `plan` 将 TXT 对白展开成可编辑的 JSON 分镜。保留已有剧本和成片，选择未使用的输出路径。

**macOS**

```sh
./town list
./town plan examples/first.txt --out local/cuts.json
./town check local/cuts.json
./town render local/cuts.json --tts --width 720 --out output/first-take
```

**Windows PowerShell**

```powershell
.\town.cmd list
.\town.cmd plan examples\first.txt --out local\cuts.json
.\town.cmd check local\cuts.json
.\town.cmd render local\cuts.json --tts --width 720 --out output\first-take
```

也可直接渲染 TXT 或 JSON。成片目录包含 `video.mp4`、`audio.wav` 和 `subtitles.srt`。选择一种配音方式。

- `--tts` 在本机生成普通话对白，优先用 macOS 系统语音，缺少可用语音时自动使用离线 eSpeak NG。
- `--voices local/takes` 读取已授权的本地录音。默认按全片镜头号查找 `001.wav`、`002.wav` 等。无对白镜头也占号，无需提供 WAV。可先用 `check 剧本路径 --voices local/takes` 检查时长。
- `--series` 使用用户已配置的 `local/config.json` 和私人声线工具。公开安装包不含私人录音和该工具。

不指定配音时输出静音对白和示意口型。需要音乐时，可额外用 `--bgm` 指向已获授权的本地音频。保留用户的剧本、凭证、个人录音、参考声线与音乐，不要把这些材料提交到公开仓库。
