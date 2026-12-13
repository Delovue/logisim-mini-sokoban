# 箱巷 | 8x8 单箱游戏，RARS 从地址 0 汇编。每条指令一拍。
# 只使用 addi / add / lw / sw / beq / bne。
# 坐标是相对字节偏移 (row * 8 + col) * 4，因而上下相差 32。
# s0 玩家，s1 箱子，s2 目标，s3/s4 十位/个位，s5 撤销有效。
# s6..s9 保存上一次成功移动之前的 玩家/箱子/十位/个位。
# s10..s11 保留移动前要清理的两格。a0..a5 是颜色编号。
.text
.globl main
main:
    addi a0, zero, 1           # 墙
    addi a1, zero, 2           # 目标
    addi a2, zero, 3           # 箱子
    addi a3, zero, 4           # 玩家
    addi a4, zero, 5           # 玩家站在目标上
    addi a5, zero, 6           # 箱子在目标上
    addi a6, zero, 1
    addi a7, zero, 9
restart:
    sw   zero, 1040(zero)      # READY = 0
    sw   zero, 1036(zero)      # WIN = 0
    sw   zero, 1028(zero)
    sw   zero, 1032(zero)
    addi s3, zero, 0
    addi s4, zero, 0
    addi s5, zero, 0
    addi t0, zero, 0
    addi t1, zero, 256
load_level:
    lw   t2, 1536(t0)          # 各格初值来自关卡 ROM
    sw   t2, 1280(t0)          # 显存写色号
    sw   zero, 0(t0)           # RAM 中仅保留静态墙
    beq  t2, a0, set_wall
    beq  t2, a1, set_goal
    beq  t2, a2, set_box
    beq  t2, a3, set_player
    beq  zero, zero, next_tile
set_wall:
    sw   a0, 0(t0)
    beq  zero, zero, next_tile
set_goal:
    addi s2, t0, 0
    beq  zero, zero, next_tile
set_box:
    addi s1, t0, 0
    beq  zero, zero, next_tile
set_player:
    addi s0, t0, 0
next_tile:
    addi t0, t0, 4
    bne  t0, t1, load_level
    sw   zero, 1024(zero)      # 清除加载期间的输入
    sw   a6, 1040(zero)        # READY = 1

poll:
    lw   t0, 1024(zero)
    beq  t0, zero, poll
    sw   zero, 1024(zero)      # 确认消费，长按不会连走
    addi t1, zero, 32
    beq  t0, t1, restart
    addi s10, s0, 0
    addi s11, s1, 0
    addi t1, zero, 16
    beq  t0, t1, undo
    beq  s1, s2, poll          # 已通关，仍允许撤销或重开
    addi t1, zero, -32
    beq  t0, a6, try_move
    addi t1, zero, 32
    addi t2, zero, 2
    beq  t0, t2, try_move
    addi t1, zero, -4
    addi t2, zero, 4
    beq  t0, t2, try_move
    addi t1, zero, 4
    addi t2, zero, 8
    bne  t0, t2, poll          # 忽略多键组合

try_move:
    add t2, s0, t1             # 候选玩家位置
    lw  t3, 0(t2)
    bne t3, zero, poll
    addi t4, s1, 0
    bne t2, s1, commit
    add t4, s1, t1             # 碰到箱子，检查箱子后一格
    lw  t3, 0(t4)
    bne t3, zero, poll
commit:
    addi s6, s0, 0
    addi s7, s1, 0
    addi s8, s3, 0
    addi s9, s4, 0
    addi s5, zero, 1
    addi s0, t2, 0
    addi s1, t4, 0
    bne  s4, a7, inc_units
    beq  s3, a7, redraw        # 超过 99 仍可玩，显示饱和
    addi s3, s3, 1
    addi s4, zero, 0
    beq  zero, zero, redraw
inc_units:
    addi s4, s4, 1
    beq  zero, zero, redraw
undo:
    beq  s5, zero, poll
    addi s0, s6, 0
    addi s1, s7, 0
    addi s3, s8, 0
    addi s4, s9, 0
    addi s5, zero, 0
redraw:
    sw   zero, 1280(s10)       # 先擦除，再按目标、箱、人的顺序重画
    sw   zero, 1280(s11)
    sw   a1, 1280(s2)
    sw   a2, 1280(s1)
    sw   zero, 1036(zero)
    bne  s1, s2, draw_player
    sw   a5, 1280(s1)
    sw   a6, 1036(zero)
draw_player:
    sw   a3, 1280(s0)
    bne  s0, s2, publish
    sw   a4, 1280(s0)
publish:
    sw   s3, 1028(zero)
    sw   s4, 1032(zero)
    beq  zero, zero, poll
