"""
visualization.plotter.py — 统一可视化工具
===========================================
为所有分析模块提供一致的图表配置和导出能力。

功能：
  - 自动检测并配置中文字体（SimHei / Microsoft YaHei / Noto Sans CJK）
  - 统一的颜色方案（柔和学术风）
  - 统一的图表导出（高 DPI PNG → output/charts/）
  - 辅助函数：创建图表、格式化坐标轴、柱状图数值标注

使用方式：
    from visualization.plotter import save_fig, new_figure, COLORS
"""

import os
import matplotlib
import matplotlib.pyplot as plt

# ================================================================
# 中文字体自动检测
# ================================================================

# 按优先级尝试常见中文字体，确保图表中文正常显示
_CHINESE_FONTS = [
    "SimHei",              # 黑体（Windows 自带）
    "Microsoft YaHei",     # 微软雅黑
    "Noto Sans CJK SC",    # Noto 简体中文
    "WenQuanYi Micro Hei", # 文泉驿微米黑（Linux）
    "STHeiti",             # 华文黑体（macOS）
    "PingFang SC",         # 苹方（macOS）
]

_font_found = False
for _font in _CHINESE_FONTS:
    try:
        matplotlib.font_manager.findfont(
            _font, fallback_to_default=False
        )
        plt.rcParams["font.sans-serif"] = [_font, "DejaVu Sans"]
        _font_found = True
        print(f"[plotter] 使用中文字体: {_font}")
        break
    except Exception:
        continue

if not _font_found:
    print("[plotter] ⚠️ 未找到预设中文字体，图表中文可能显示为方块")

# 解决负号 "-" 显示为方块的问题
plt.rcParams["axes.unicode_minus"] = False

# ================================================================
# 全局样式
# ================================================================

plt.rcParams.update({
    "figure.dpi": 150,
    "savefig.dpi": 150,
    "savefig.bbox": "tight",
    "figure.figsize": (10, 6),
    "axes.titlesize": 14,
    "axes.labelsize": 12,
    "legend.fontsize": 10,
    "xtick.labelsize": 9,
    "ytick.labelsize": 9,
})

# ================================================================
# 配色方案
# ================================================================

# 主配色（学术报告风格，柔和低饱和）
COLORS = [
    "#4C72B0",  # 蓝
    "#DD8452",  # 橙
    "#55A868",  # 绿
    "#C44E52",  # 红
    "#8172B3",  # 紫
    "#937860",  # 棕
    "#DA8BC3",  # 粉
    "#8C8C8C",  # 灰
    "#CCB974",  # 金
    "#64B5CD",  # 浅蓝
]

# 饼图配色（更鲜艳，区分度高）
PIE_COLORS = [
    "#FF6B6B", "#4ECDC4", "#45B7D1", "#96CEB4",
    "#FFEAA7", "#DDA0DD", "#98D8C8", "#F7DC6F",
]

# ================================================================
# 输出路径
# ================================================================

try:
    import sys
    sys.path.insert(
        0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    )
    from config import CHARTS_DIR
except ImportError:
    CHARTS_DIR = os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        "output", "charts",
    )
os.makedirs(CHARTS_DIR, exist_ok=True)

# ================================================================
# 公共 API
# ================================================================

def save_fig(fig: plt.Figure, filename: str, dpi: int = 150) -> str:
    """
    保存图表到 output/charts/ 目录并释放内存。

    Args:
        fig: matplotlib Figure 对象
        filename: 输出文件名（如 "01_daily_trend.png"）
        dpi: 输出分辨率

    Returns:
        str: 保存的完整文件路径
    """
    filepath = os.path.join(CHARTS_DIR, filename)
    fig.savefig(
        filepath, dpi=dpi, bbox_inches="tight", facecolor="white"
    )
    print(f"  📊 图表已保存: {filepath}")
    plt.close(fig)
    return filepath


def new_figure(figsize=(10, 6)) -> tuple[plt.Figure, plt.Axes]:
    """
    创建新的图表和坐标轴（统一入口，便于全局调整）。

    Args:
        figsize: 图表尺寸（宽, 高），单位英寸

    Returns:
        tuple[Figure, Axes]: (matplotlib 图对象, 坐标轴对象)
    """
    fig, ax = plt.subplots(figsize=figsize)
    return fig, ax


def format_ax(
    ax: plt.Axes,
    title: str = "",
    xlabel: str = "",
    ylabel: str = "",
):
    """
    统一格式化坐标轴（去除顶部和右侧脊线，添加淡色网格）。

    Args:
        ax: matplotlib Axes 对象
        title: 图表标题
        xlabel: X 轴标签
        ylabel: Y 轴标签
    """
    if title:
        ax.set_title(title, fontweight="bold", pad=15)
    if xlabel:
        ax.set_xlabel(xlabel)
    if ylabel:
        ax.set_ylabel(ylabel)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.grid(axis="y", alpha=0.3, linestyle="--")


def show_values_on_bars(
    ax: plt.Axes, fmt: str = "{}", fontsize: int = 8
):
    """
    在柱状图的每根柱子顶部显示数值标签。

    Args:
        ax: matplotlib Axes 对象
        fmt: 数值格式化字符串（如 "{:.1f}"）
        fontsize: 标签字号
    """
    for bar in ax.patches:
        height = bar.get_height()
        if height > 0:
            ax.text(
                bar.get_x() + bar.get_width() / 2.0,
                height + max(ax.get_ylim()) * 0.01,
                fmt.format(
                    int(height) if height == int(height)
                    else f"{height:.1f}"
                ),
                ha="center",
                va="bottom",
                fontsize=fontsize,
            )
