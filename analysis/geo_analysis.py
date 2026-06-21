"""
analysis.geo_analysis.py — 任务二：地域特点分析
=================================================
统计发布微博的用户省份 / 城市分布，分析话题的地域传播特征。

分析内容：
  1. 地域发文量统计 → 饼图（TOP N + 其他）
  2. TOP10 地域发文量 → 横向柱状图

输出图表：
  - output/charts/02_geo_pie.png
  - output/charts/02_geo_top10.png

Note:
  m.weibo.cn 搜索页通常不返回用户地理位置，
  此分析仅在数据中包含有效 location 字段时有产出。
"""

import pandas as pd

from visualization.plotter import (
    save_fig, new_figure, format_ax, COLORS, PIE_COLORS,
)


def analyze_geo_distribution(df: pd.DataFrame) -> pd.DataFrame:
    """
    按地域统计微博发布数量。

    "未知" 地域会被排到表格末尾。

    Args:
        df: 清洗后的微博数据

    Returns:
        pd.DataFrame: columns=['location', 'count']，按 count 降序
    """
    if df.empty:
        print("[地域分析] 数据为空，跳过")
        return pd.DataFrame()

    geo = df["location"].value_counts().reset_index()
    geo.columns = ["location", "count"]

    # "未知" 排到最后
    mask = geo["location"] == "未知"
    geo = pd.concat(
        [geo[~mask], geo[mask]], ignore_index=True
    )

    known = len(geo[geo["location"] != "未知"])
    print(f"  涵盖地域数: {known} 个")
    if len(geo) > 0 and known > 0:
        print(
            f"  最多发文地域: {geo['location'].iloc[0]}"
            f" ({geo['count'].iloc[0]} 条)"
        )
    return geo


def plot_geo_pie(geo: pd.DataFrame, top_n: int = 8) -> str:
    """
    绘制地域分布饼图（TOP N + "其他"）。

    Args:
        geo: analyze_geo_distribution() 返回的统计表
        top_n: 单独显示前 N 个地域，其余合并为"其他"

    Returns:
        str: 保存的图表文件路径
    """
    known = geo[geo["location"] != "未知"]
    if known.empty:
        print("[地域分析] 无有效地域数据，跳过饼图")
        return ""

    top = known.head(top_n).copy()
    other_count = (
        known.iloc[top_n:]["count"].sum() if len(known) > top_n else 0
    )

    labels = list(top["location"])
    values = list(top["count"])
    if other_count > 0:
        labels.append("其他")
        values.append(other_count)

    fig, ax = new_figure(figsize=(10, 8))
    colors = PIE_COLORS[: len(labels)]

    wedges, texts, autotexts = ax.pie(
        values, labels=labels, autopct="%1.1f%%",
        colors=colors, startangle=90, pctdistance=0.75,
    )
    for t in autotexts:
        t.set_fontsize(9)
    for t in texts:
        t.set_fontsize(10)

    ax.set_title("微博发布用户地域分布", fontweight="bold", pad=20)
    return save_fig(fig, "02_geo_pie.png")


def plot_geo_top10(geo: pd.DataFrame) -> str:
    """
    绘制 TOP10 地域发文量横向柱状图。

    Args:
        geo: analyze_geo_distribution() 返回的统计表

    Returns:
        str: 保存的图表文件路径
    """
    known = geo[geo["location"] != "未知"]
    if known.empty:
        print("[地域分析] 无有效地域数据，跳过柱状图")
        return ""

    top10 = known.head(10).copy()
    # 横向柱状图：升序排列（底部最小，顶部最大）
    top10 = top10.sort_values("count", ascending=True)

    fig, ax = new_figure(figsize=(10, 6))
    colors = [COLORS[i % len(COLORS)] for i in range(len(top10))]

    bars = ax.barh(
        top10["location"], top10["count"],
        color=colors, alpha=0.8, height=0.6,
    )

    # 柱右侧标注数值
    for bar in bars:
        w = bar.get_width()
        ax.text(
            w + max(top10["count"]) * 0.01,
            bar.get_y() + bar.get_height() / 2,
            str(int(w)), ha="left", va="center", fontsize=9,
        )

    ax.set_xlabel("博文数量（条）")
    ax.set_title("地域发文热度 TOP10", fontweight="bold", pad=15)
    format_ax(ax)
    return save_fig(fig, "02_geo_top10.png")


def run_geo_analysis(df: pd.DataFrame):
    """
    执行任务二：地域特点分析的完整流程。

    Args:
        df: 清洗后的微博数据
    """
    print(f"\n{'='*60}")
    print("📍 任务二：地域特点分析")
    print(f"{'='*60}")

    geo = analyze_geo_distribution(df)
    if not geo.empty:
        known = geo[geo["location"] != "未知"]
        print("  TOP5 发博地域:")
        for i, row in known.head(5).iterrows():
            print(f"    {i + 1}. {row['location']}: {row['count']} 条")

    plot_geo_pie(geo)
    plot_geo_top10(geo)
    print()
