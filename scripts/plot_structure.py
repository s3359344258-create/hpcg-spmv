# -*- coding: utf-8 -*-
"""Figure F10: system structure / data flow of the optimized HPCG solver.

Template section 2 requires a structure or data-flow diagram.  Shows the CG
outer loop, the 4-level MG V-cycle, the per-level kernel sequence with our
optimizations, and the slab-boundary snapshot coupling between blocks.

Usage: python plot_structure.py <out.png>
"""
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei"]
plt.rcParams["axes.unicode_minus"] = False

BLUE, GREEN, ORANGE, GRAY = "#2E75B6", "#2E9E6B", "#E8862E", "#9AA5B1"


def box(ax, x, y, w, h, text, color, fs=9):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02",
                                fc=color, ec="none", alpha=0.16))
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02",
                                fc="none", ec=color, lw=1.2))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs)


def arrow(ax, p, q, color="#444444", style="-|>", ls="-"):
    ax.add_patch(FancyArrowPatch(p, q, arrowstyle=style, mutation_scale=12,
                                 color=color, lw=1.1, linestyle=ls,
                                 shrinkA=2, shrinkB=2))


def main(out):
    fig, ax = plt.subplots(figsize=(9.2, 6.4), dpi=170)
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 10)
    ax.axis("off")

    box(ax, 0.3, 8.7, 3.4, 1.0, "CG 外循环\nx ← x + αp，残差 r ← b − Ax", GRAY)
    box(ax, 0.3, 7.2, 3.4, 1.0, "MG V-cycle（4 层网格）\n预条件子：解 Mz = r", BLUE)
    arrow(ax, (2.0, 8.7), (2.0, 8.2))
    arrow(ax, (2.0, 7.2), (2.0, 6.7))

    # per-level kernel sequence
    box(ax, 0.3, 5.7, 3.4, 0.9, "SYMGS 前平滑 ×2\nz 向 slab 并行 GS（块内顺序）", GREEN)
    box(ax, 0.3, 4.5, 3.4, 0.9, "SpMV：r = Ax\nstencil 验证快路径 + 显式 AVX2", ORANGE)
    box(ax, 0.3, 3.3, 3.4, 0.9, "限制 restriction\nr 粗化到下一层", GRAY)
    box(ax, 0.3, 1.6, 3.4, 0.9, "最粗层求解 → 延拓 prolong\n回到细层", GRAY)
    box(ax, 0.3, 0.4, 3.4, 0.9, "SYMGS 后平滑 ×2\n同 slab 并行结构", GREEN)
    for y0, y1 in [(5.7, 5.4), (4.5, 4.2), (3.3, 2.5), (1.6, 1.3)]:
        arrow(ax, (2.0, y0), (2.0, y1))
    ax.text(3.85, 2.9, "递归\n下一层", fontsize=8, color="#444444", va="center")

    # right column: data flow / coupling notes
    box(ax, 5.2, 7.2, 4.5, 1.0,
        "块间耦合：block-Jacobi\n每块只快照邻块 ±1 plane 边界带\n（HPCG_SNAPSHOT=bands，拷贝量 −55…86%）", GREEN, fs=8.5)
    box(ax, 5.2, 5.7, 4.5, 1.0,
        "SpMV 数据流：内部行只读 x 的 3×3×3 邻域\n+ 活对角值（TestCG 窗口兼容）\n矩阵值/索引数组流量 324 B/行 → 8 B/行", ORANGE, fs=8.5)
    box(ax, 5.2, 4.2, 4.5, 1.0,
        "setup 期一次性验证 27 点索引模式与非对角 −1\n验证失败自动退回连续布局通用路径\n（任意矩阵正确性保证）", BLUE, fs=8.5)
    box(ax, 5.2, 2.7, 4.5, 1.0,
        "测量口径：HPCG_MG_TIME 内核总时间/调用次数\n交错 A/B + min/median-of-N\n与轮数跳变解耦", GRAY, fs=8.5)
    box(ax, 5.2, 1.2, 4.5, 1.0,
        "带宽上下文：单通道 DDR5-5600\n实测 triad 33.0 GB/s（STREAM）\nSpMV 8 线程后 plateau = 带宽饱和", GRAY, fs=8.5)
    arrow(ax, (3.7, 6.15), (5.2, 7.5), color=GREEN, ls="--")
    arrow(ax, (3.7, 4.95), (5.2, 6.1), color=ORANGE, ls="--")
    arrow(ax, (3.7, 4.7), (5.2, 4.7), color=BLUE, ls="--")

    ax.text(0.3, 9.85, "HPCG 优化版系统结构与数据流（F10）", fontsize=12, fontweight="bold")
    fig.tight_layout()
    fig.savefig(out, dpi=170)
    print("saved", out)


if __name__ == "__main__":
    main(sys.argv[1])