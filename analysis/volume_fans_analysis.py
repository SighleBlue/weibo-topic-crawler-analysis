"""
analysis.volume_fans_analysis.py — 任务三：发布量与粉丝层级
==============================================================
分析话题的发布活跃度和传播层级结构。

分析内容：
  1. 每日微博发布数量统计 → 柱状 + 折线趋势图
  2. 用户粉丝量级分层统计 → 饼图

粉丝层级划分：
  - 普通用户：0 ~ 1,000 粉丝
  - 中小博主：1,000 ~ 10,000 粉丝
  - 大 V：    10,000+ 粉丝

输出图表：
  - output/charts/03_daily_volume.png
  - output/charts/03_fans_tier.png
"""

import pandas as pd

from visualization.plotter import (
    save_fig, new_figure, format_ax, COLORS, PIE_COLORS,
)


# 粉丝层级分界点
FANS_BINS = [0, 1_000, 10_000, float("inf")]
FANS_LABELS = ["0-1k（普通用户）", "1k-1w（中小博主）", "1w+（大V）"]


def analyze_daily_volume(df: pd.DataFrame) -> pd.DataFrame:
    """
    按自然日统计微博发布量。

    Args:
        df: 清洗后的微博数据

    Returns:
        pd.DataFrame: columns=['date', 'count']
    """
    if df.empty or "publish_time" not in df.columns:
        print("[发布量分析] 数据为空，跳过")
        return pd.DataFrame()

    work = df.copy()
    work["date"] = work["publish_time"].dt.date

    daily = (
        work.groupby("date")
        .agg(count=("post_id", "count"))
        .reset_index()
    )
    daily["date"] = pd.to_datetime(daily["date"])
    daily = daily.sort_values("date")

    print(f"  统计天数: {len(daily)} 天")
    print(f"  日均发布: {daily['count'].mean():.1f} 条")
    if not daily.empty:
        peak = daily.loc[daily["count"].idxmax()]
        print(
            f"  单日最高: {int(peak['count'])} 条"
            f" ({peak['date'].strftime('%Y-%m-%d')})"
        )
    return daily


def plot_daily_volume(daily: pd.DataFrame) -> str:
    """
    绘制每日发布量变化图（柱状图 + 折线 + 均值参考线）。

    Args:
        daily: analyze_daily_volume() 返回的统计表

    Returns:
        str: 保存的图表文件路径
    """
    if daily.empty:
        print("[发布量分析] 无日度数据，跳过绘图")
        return ""

    fig, ax = new_figure(figsize=(12, 6))

    dates = daily["date"]
    x = range(len(dates))
    date_labels = [d.strftime("%m-%d") for d in dates]

    # 柱状图
    ax.bar(
        x, daily["count"],
        color=COLORS[0], alpha=0.6,
        label="每日发布量", width=0.6,
    )
    # 折线趋势
    ax.plot(
        x, daily["count"],
        color=COLORS[3], marker="o", linewidth=2, markersize=5,
        label="趋势线",
    )
    # 日均值参考线
    mean_val = daily["count"].mean()
    ax.axhline(
        y=mean_val, color=COLORS[2], linestyle="--",
        linewidth=1, alpha=0.7,
        label=f"日均值 ({mean_val:.1f} 条)",
    )

    step = max(1, len(dates) // 10 or 1)
    ax.set_xticks(range(0, len(dates), step))
    ax.set_xticklabels([
        date_labels[i] for i in range(0, len(dates), step)
    ])

    ax.set_xlabel("日期")
    ax.set_ylabel("博文发布数量（条）")
    ax.set_title("每日微博发布数量变化趋势", fontweight="bold", pad=15)
    ax.legend(loc="upper right")
    format_ax(ax)

    return save_fig(fig, "03_daily_volume.png")


def analyze_fans_tier(df: pd.DataFrame) -> pd.DataFrame:
    """
    按粉丝量级对发文用户进行分层统计。

    因为同一用户可能发布多条微博，先按 username 去重再统计。

    Args:
        df: 清洗后的微博数据

    Returns:
        pd.DataFrame: columns=['粉丝层级', '用户数']
    """
    if df.empty:
        print("[粉丝层级] 数据为空，跳过")
        return pd.DataFrame()

    users = (
        df.drop_duplicates(subset=["username"])
        [["username", "followers"]]
        .copy()
    )
    users["fans_tier"] = pd.cut(
        users["followers"],
        bins=FANS_BINS,
        labels=FANS_LABELS,
        right=True,
    )

    tier = users["fans_tier"].value_counts().reset_index()
    tier.columns = ["粉丝层级", "用户数"]
    tier = tier.sort_values("粉丝层级")

    total = len(users)
    print(f"  去重后用户数: {total}")
    for _, row in tier.iterrows():
        pct = row["用户数"] / total * 100 if total > 0 else 0
        print(
            f"  {row['粉丝层级']}: {row['用户数']} 人 ({pct:.1f}%)"
        )
    return tier


def plot_fans_tier(tier: pd.DataFrame) -> str:
    """
    绘制粉丝层级分布饼图。

    Args:
        tier: analyze_fans_tier() 返回的统计表

    Returns:
        str: 保存的图表文件路径
    """
    if tier.empty or tier["用户数"].sum() == 0:
        print(
            "[粉丝层级] 无有效层级统计（所有用户粉丝数为 0），跳过饼图"
        )
        return ""

    fig, ax = new_figure(figsize=(8, 6))

    labels = list(tier["粉丝层级"])
    values = list(tier["用户数"])
    colors = PIE_COLORS[: len(labels)]

    wedges, texts, autotexts = ax.pie(
        values, labels=labels, autopct="%1.1f%%",
        colors=colors, startangle=90, pctdistance=0.6,
    )
    for t in autotexts:
        t.set_fontsize(10)
    for t in texts:
        t.set_fontsize(10)

    ax.set_title("发文用户粉丝层级分布", fontweight="bold", pad=20)
    return save_fig(fig, "03_fans_tier.png")


def run_volume_fans_analysis(df: pd.DataFrame):
    """
    执行任务三：发布量与粉丝层级分析的完整流程。

    Args:
        df: 清洗后的微博数据
    """
    print(f"\n{'='*60}")
    print("📊 任务三：发布量 & 粉丝层级统计")
    print(f"{'='*60}")

    daily = analyze_daily_volume(df)
    plot_daily_volume(daily)

    tier = analyze_fans_tier(df)
    plot_fans_tier(tier)

    print()
