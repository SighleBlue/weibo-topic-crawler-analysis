"""
analysis.time_analysis.py — 任务一：时间趋势分析
==================================================
分析微博话题的时间传播规律：

1. 日度趋势：按自然日统计每日博文发布量与总转发量
   → 双 Y 轴趋势图（柱状 + 折线）

2. 时段分布：按 24 小时统计各时段发布频次
   → 柱状图（活跃/非活跃时段配色）

输出图表：
  - output/charts/01_daily_trend.png
  - output/charts/01_hourly_distribution.png
"""

import numpy as np
import pandas as pd

from visualization.plotter import (
    save_fig, new_figure, format_ax, show_values_on_bars, COLORS,
)


def analyze_daily_trend(df: pd.DataFrame) -> pd.DataFrame:
    """
    按自然日聚合统计每日博文发布量和互动数据。

    Args:
        df: 清洗后的微博数据（需含 publish_time 列）

    Returns:
        pd.DataFrame: 每日统计表
          columns = ['date', 'post_count', 'total_reposts',
                      'total_likes', 'total_comments']
    """
    if df.empty or "publish_time" not in df.columns:
        print("[时间分析] 数据为空或缺少 publish_time 列，跳过")
        return pd.DataFrame()

    work = df.copy()
    work["date"] = work["publish_time"].dt.date

    daily = (
        work.groupby("date")
        .agg(
            post_count=("post_id", "count"),
            total_reposts=("reposts", "sum"),
            total_likes=("likes", "sum"),
            total_comments=("comments_count", "sum"),
        )
        .reset_index()
    )
    daily["date"] = pd.to_datetime(daily["date"])
    daily = daily.sort_values("date")
    return daily


def plot_daily_trend(daily: pd.DataFrame) -> str:
    """
    绘制每日博文量与转发量的双 Y 轴组合图。

    - 左 Y 轴（柱状图）：每日博文发布量
    - 右 Y 轴（折线图）：每日总转发量

    Args:
        daily: analyze_daily_trend() 返回的统计表

    Returns:
        str: 保存的图表文件路径
    """
    if daily.empty:
        print("[时间分析] 无日度统计数据，跳过绘图")
        return ""

    fig, ax1 = new_figure(figsize=(12, 6))

    dates = daily["date"]
    x = range(len(dates))
    date_labels = [d.strftime("%m-%d") for d in dates]

    # 左轴：博文量柱状图
    ax1.bar(
        x, daily["post_count"],
        color=COLORS[0], alpha=0.7,
        label="每日博文发布量", width=0.6,
    )
    ax1.set_ylabel("博文发布量（条）", color=COLORS[0])
    ax1.tick_params(axis="y", labelcolor=COLORS[0])

    # 右轴：转发量折线
    ax2 = ax1.twinx()
    ax2.plot(
        x, daily["total_reposts"],
        color=COLORS[3], marker="o", linewidth=2, markersize=5,
        label="每日总转发量",
    )
    ax2.set_ylabel("总转发量", color=COLORS[3])
    ax2.tick_params(axis="y", labelcolor=COLORS[3])

    # X 轴标签（自动稀疏以避免重叠）
    step = max(1, len(dates) // 10 or 1)
    ax1.set_xticks(range(0, len(dates), step))
    ax1.set_xticklabels([
        date_labels[i] for i in range(0, len(dates), step)
    ])

    ax1.set_xlabel("日期")
    ax1.set_title(
        f"话题每日博文发布量与转发量趋势"
        f"（{dates.iloc[0].strftime('%Y-%m-%d')}"
        f" ~ {dates.iloc[-1].strftime('%Y-%m-%d')}）",
        fontweight="bold", pad=15,
    )

    # 合并双轴图例
    h1, l1 = ax1.get_legend_handles_labels()
    h2, l2 = ax2.get_legend_handles_labels()
    ax1.legend(h1 + h2, l1 + l2, loc="upper left")
    ax1.grid(axis="y", alpha=0.3, linestyle="--")

    return save_fig(fig, "01_daily_trend.png")


def analyze_hourly_distribution(df: pd.DataFrame) -> pd.DataFrame:
    """
    按小时（0-23）统计博文发布频次。

    Args:
        df: 清洗后的微博数据

    Returns:
        pd.DataFrame: columns=['hour', 'count']，保证 0-23 小时完整
    """
    if df.empty or "publish_time" not in df.columns:
        print("[时间分析] 数据为空或缺少 publish_time 列，跳过")
        return pd.DataFrame()

    work = df.copy()
    work["hour"] = work["publish_time"].dt.hour

    hourly = (
        work.groupby("hour")
        .agg(count=("post_id", "count"))
        .reset_index()
    )

    # 补齐 0-23 小时（爬取窗口外的小时填 0）
    full = pd.DataFrame({"hour": range(24)})
    hourly = full.merge(hourly, on="hour", how="left").fillna(0)
    hourly["count"] = hourly["count"].astype(int)
    return hourly


def plot_hourly_distribution(hourly: pd.DataFrame) -> str:
    """
    绘制 24 小时博文发布频次柱状图。

    活跃时段（高于中位数）用红色突出显示，
    非活跃时段用蓝色。

    Args:
        hourly: analyze_hourly_distribution() 返回的统计表

    Returns:
        str: 保存的图表文件路径
    """
    if hourly.empty:
        print("[时间分析] 无时段统计数据，跳过绘图")
        return ""

    fig, ax = new_figure(figsize=(12, 6))

    hours = hourly["hour"].values
    counts = hourly["count"].values

    # 双色：高于中位数 → 红色（活跃），低于 → 蓝色
    median = np.median(counts)
    bar_colors = [
        COLORS[3] if c >= median else COLORS[0] for c in counts
    ]

    ax.bar(
        hours, counts,
        color=bar_colors, alpha=0.8, width=0.7, edgecolor="white",
    )
    ax.set_xlabel("小时（24小时制）")
    ax.set_ylabel("博文发布数量（条）")
    ax.set_title("各时段博文发布频次分布", fontweight="bold", pad=15)
    ax.set_xticks(range(0, 24, 2))
    ax.set_xticklabels([f"{h:02d}:00" for h in range(0, 24, 2)])

    format_ax(ax)
    show_values_on_bars(ax, fmt="{}", fontsize=7)

    return save_fig(fig, "01_hourly_distribution.png")


def run_time_analysis(df: pd.DataFrame):
    """
    执行任务一：时间趋势分析的完整流程。

    Args:
        df: 清洗后的微博数据
    """
    print(f"\n{'='*60}")
    print("📈 任务一：时间趋势分析")
    print(f"{'='*60}")

    # 日度趋势
    daily = analyze_daily_trend(df)
    if not daily.empty:
        print(
            f"  数据跨度: {daily['date'].iloc[0]}"
            f" ~ {daily['date'].iloc[-1]}"
        )
        print(f"  天数: {len(daily)} 天")
        print(f"  日均发布: {daily['post_count'].mean():.1f} 条")
        plot_daily_trend(daily)

    # 时段分布
    hourly = analyze_hourly_distribution(df)
    if not hourly.empty:
        peak = hourly.loc[hourly["count"].idxmax()]
        print(
            f"  最活跃时段: {int(peak['hour'])}:00"
            f" ({int(peak['count'])} 条)"
        )
        plot_hourly_distribution(hourly)

    print()
