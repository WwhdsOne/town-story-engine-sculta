# 扎啤小镇制作引擎 · Blender 版

安装、补齐环境和试拍请按 [town-studio](skills/town-studio/SKILL.md) 执行。已有仓库时在根目录运行当前平台的本地安装命令。首次安装、指定目录和只装环境的选项见技能文件。

| 平台 | 安装并试拍 | 预检剧本 |
| --- | --- | --- |
| macOS，Apple Silicon 或 Intel | `sh install-preview.sh --local` | `./town check examples/reel.json` |
| Windows x64，PowerShell | `powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\install.ps1 -Local` | `.\town.cmd check examples\reel.json` |

安装器检查 35 个 GLB，配置配音、字体和视频工具。Apple Silicon 和 Windows x64 优先复用 Blender 5.x，缺失时校验并安装官方 5.3.1。Intel Mac 须提供兼容的 Blender，可先只预检。

三维工作使用 Blender EEVEE，失败应停止并排查。默认逐场渲染，有余量时可用 `--jobs 2`。角色、场景和道具直接在 Blender 里编辑并导出 GLB，保留原始源文件。

检查最后打印的 `Preview ready` 路径，抽查画面、字幕和对白。交付时说明实际渲染设备，区分新渲染与缓存复用。

编写故事前先阅读 [README](README.md) 的剧本与配音约定，运行 `./town list` 或 `.\town.cmd list` 查看素材。脚本和音源放入 `local/`，成片输出到 `output/`。保留已有文件，重复出片选用新的 `--out` 目录。不得提交凭证、参考声线、私人录音或音乐。除非用户要求升级上游，保持 Git 子模块的锁定提交，不覆盖本地改动。

代码改动后在根目录运行测试。变更模型时先用当前平台的启动器运行 `build`，再渲染并检查受影响的镜头。

**macOS**

```sh
PATH="$PWD/.cache/studio/venv/bin:$PATH" python -m unittest discover -s tests -v
```

**Windows PowerShell**

```powershell
$env:PATH = "$PWD\.cache\studio\venv\Scripts;" + $env:PATH
.\.cache\studio\venv\Scripts\python.exe -X utf8 -m unittest discover -s tests -v
```
