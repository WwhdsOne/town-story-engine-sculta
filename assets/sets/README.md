# 场景模块

每个 `.glb` 文件是一件可摆放的实物。Blender 读取 [index.json](index.json) 中的灯光预设和摆放清单。改动模型和摆放位置只需编辑一份源文件。地面、远景、花木、招牌、墙上的图案和照明则由布景脚本生成。

- Blender EEVEE 使用 [studio/blender_scene/locations.py](../../studio/blender_scene/locations.py) 组装场景。

| 布局 | 主要模块 | 灯光 |
| --- | --- | --- |
| `lane` 街巷 | `shop` 商店、`postbox` 爱心邮筒、`lamp` 路灯 | `park` |
| `vows` 婚礼 | `arch` 白色镀金拱门 | `park` |
| `cafe` 书房 | `stacks` 书柜、`panel` 护墙板、`fireplace` 壁炉 | `school_hall` |
| `lab` 实验室 | `server` 机架、`bulkhead` 舱壁 | `school_hall` |
| `council` 会议厅 | `blackboard` 黑板、`stacks` 书柜、`panel` 护墙板 | `school_hall` |

## 改出一条新街道

复制 `index.json` 的 `lane` 条目，换成新场景 ID，并在条目中加上 `"layout": "lane"`。同样的方法适用于其他四种布局。每组摆放记录按顺序填模型名、X、Y，再按需补 Z、绕 Z 轴的角度、等比缩放和商店配色。例子中给薄荷绿商店配了一只稍微转向镜头的邮筒。

```json
[
  ["shop", 6.72, -7.22, 0, 0, 1, "mint"],
  ["postbox", 3.54, -5.06, 0, 12, 1],
  ["lamp", 2.03, -10.35]
]
```

商店配色有 `rose`、`mint`、`sky`、`honey`。Z 轴向上，舞台地面为 0，正面朝 +Y。演员高约 5.7，默认机位从 +Y 向原点拍摄。预设的角色活动范围为 X 在 ±7 内、Y 大于 −4。把大型布景放在这一区域后方，可避免遮挡演员。

挂在建筑外的装饰和花坛由布局绘制。移动拱门、壁炉、黑板等主景时，请在对应的布景脚本中调整花环、茶杯、板书等装饰的位置。

用 Blender 编辑模型，保留节点名称和原点，导出到对应的 GLB。回到项目根目录运行 `./town build` 和 `./town check examples/reel.json`。
