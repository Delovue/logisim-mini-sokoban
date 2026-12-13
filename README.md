# 箱巷 · 迷你推箱子

在 Logisim 里玩一局 8×8 推箱子。六个按键负责移动、撤销和重开，64 颗 RGB LED 显示棋盘，两位数码管记录步数。游戏规则由一个单周期 RISC-V 小核执行。

**当前版本为团队起步版**，含一张可玩的单箱地图。多关卡、双箱和选关留给后续迭代。详见[设计方案与分工](docs/design.md)。

![第一关就绪时的 Logisim 面板](docs/play.png)

## 第一次运行

1. 用课程提供的 `logisim-ita-cn-20200118.exe` 打开 [hardware/mini-sokoban.circ](hardware/mini-sokoban.circ)，进入 `Play`。程序和地图已内嵌，无需导入 HEX 或安装额外元件库。
2. 在仿真菜单把时钟频率调到 1 kHz 左右或更高，开启连续时钟（`Ctrl + K`）。等棋盘加载完、绿色 **READY** 灯亮起。
3. 选手形工具，点击右侧的上、下、左、右。绿色是玩家，橙色是箱子，粉色是目标。每按一次走一格。撞墙、箱子被挡住均不计步。
4. 把箱子推到目标上，格子变蓝，**CLEAR** 灯亮。此时可撤销最后一步或重开。重开后等 **READY** 重新亮起。

<details>
<summary>七步演示路线与通关画面</summary>

上 → 右 → 右 → 下 → 右 → 上 → 上。步数应为 `07`。点“撤销”后回到 `06`，再向上可重新通关。

![通关时的 Logisim 面板](docs/clear.png)

</details>

## 从哪里改

| 任务 | 入口 |
| --- | --- |
| 改电路、面板或外设 | [主电路](hardware/mini-sokoban.circ) 中的 `Play`、`Display`、`Console` 和 `Keys` |
| 改移动、推箱、撤销和胜利逻辑 | [software/game.asm](software/game.asm) → [game.hex](software/game.hex) → `RV32 / GAME` |
| 设计一张新地图 | [levels/01.txt](levels/01.txt) → [01.hex](levels/01.hex) → `Console / LEVEL` |
| 约定接口、拆分开发任务 | [设计方案](docs/design.md) · [联调与测试](docs/testing.md) |

## 检查与构建

在仓库根目录使用 Python 3.9 或更新版本，只需标准库。写回前先保存并关闭 Logisim 中的电路，完成后重新打开。

```powershell
# 只检查地图、最短解、已有 HEX 和电路内嵌 ROM 的一致性
python tools/build.py

# 只改了地图时，复用已有 game.hex 并更新电路
python tools/build.py --write

# 改过汇编时，提供本机的课程版 RARS 路径，需已安装 Java
python tools/build.py --rars "D:\tools\rars_f0c874c.jar" --write
```

最后一条命令中的路径是示例。去掉 `--write` 可只核对汇编结果。详细的手工验收步骤和实际电路回归测试见[联调与测试](docs/testing.md)。
