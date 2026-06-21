"""
analysis.user_profile.py — 任务四：用户画像统计
================================================
分析参与话题讨论的用户构成特征。

分析内容：
  1. 用户性别比例 → 饼图
  2. 地域发文热度 TOP10 → 横向柱状图

输出图表：
  - output/charts/04_gender_ratio.png
  - output/charts/04_top10_regions.png
"""

import pandas as pd

from visualization.plotter import (
    save_fig, new_figure, format_ax, COLORS, PIE_COLORS,
)


def analyze_gender_ratio(df: pd.DataFrame) -> pd.DataFrame:
    """
    统计参与话题讨论的用户性别比例。

    按 username 去重（同一用户发布多条只计一次），
    仅统计已知性别的用户。

    Args:
        df: 清洗后的微博数据

    Returns:
        pd.DataFrame: columns=['性别', '人数']
    """
    if df.empty:
        print("[用户画像] 数据为空，跳过")
        return pd.DataFrame()

    users = (
        df.drop_duplicates(subset=["username"])
        [["username", "gender"]]
        .copy()
    )

    known = users[users["gender"] != "未知"]
    unknown = users[users["gender"] == "未知"]

    gender_counts = (
        known["gender"].value_counts()
        .reset_index()
    )
    gender_counts.columns = ["性别", "人数"]

    print(f"  去重后用户总数: {len(users)}")
    print(f"  已知性别用户: {len(known)} 人")
    print(f"  未知性别用户: {len(unknown)} 人")
    for _, row in gender_counts.iterrows():
        pct = row["人数"] / len(users) * 100 if len(users) > 0 else 0
        print(f"  {row['性别']}: {row['人数']} 人 ({pct:.1f}%)")

    return gender_counts


def plot_gender_ratio(gender_counts: pd.DataFrame) -> str:
    """
    绘制用户性别比例饼图。

    "男" 用蓝色，"女" 用橙色，便于直观区分。

    Args:
        gender_counts: analyze_gender_ratio() 返回的统计表

    Returns:
        str: 保存的图表文件路径
    """
    if gender_counts.empty or gender_counts["人数"].sum() == 0:
        print("[用户画像] 无性别数据，跳过绘图")
        return ""

    fig, ax = new_figure(figsize=(7, 6))

    labels = list(gender_counts["性别"])
    values = list(gender_counts["人数"])

    # 男=蓝, 女=橙
    gender_colors = ["#4C72B0", "#DD8452"]
    if len(labels) >= 2 and "男" in labels[0]:
        colors = gender_colors
    else:
        colors = [gender_colors[1], gender_colors[0]]

    wedges, texts, autotexts = ax.pie(
        values, labels=labels, autopct="%1.1f%%",
        colors=colors, startangle=90, pctdistance=0.65,
    )
    for t in autotexts:
        t.set_fontsize(11)
    for t in texts:
        t.set_fontsize(11)

    ax.set_title("发文用户性别比例", fontweight="bold", pad=20)
    return save_fig(fig, "04_gender_ratio.png")


def analyze_top10_regions(df: pd.DataFrame) -> pd.DataFrame:
    """
    统计地域发文热度 TOP10（按发文数量排序）。

    Args:
        df: 清洗后的微博数据

    Returns:
        pd.DataFrame: columns=['地域', '发博数量']（TOP10）
    """
    if df.empty:
        print("[用户画像] 数据为空，跳过 TOP10 统计")
        return pd.DataFrame()

    region = (
        df[df["location"] != "未知"]["location"]
        .value_counts()
        .head(10)
        .reset_index()
    )
    region.columns = ["地域", "发博数量"]
    return region


def plot_top10_regions(region: pd.DataFrame) -> str:
    """
    绘制地域发文热度 TOP10 横向柱状图。

    Args:
        region: analyze_top10_regions() 返回的统计表

    Returns:
        str: 保存的图表文件路径
    """
    if region.empty:
        print("[用户画像] 无地域数据，跳过 TOP10 绘图")
        return ""

    region = region.sort_values("发博数量", ascending=True)

    fig, ax = new_figure(figsize=(10, 6))
    colors = [COLORS[i % len(COLORS)] for i in range(len(region))]

    bars = ax.barh(
        region["地域"], region["发博数量"],
        color=colors, alpha=0.8, height=0.6,
    )

    max_val = region["发博数量"].max()
    for bar in bars:
        w = bar.get_width()
        ax.text(
            w + max_val * 0.01,
            bar.get_y() + bar.get_height() / 2,
            str(int(w)), ha="left", va="center", fontsize=9,
        )

    ax.set_xlabel("博文数量（条）")
    ax.set_title("地域发文热度 TOP10", fontweight="bold", pad=15)
    format_ax(ax)
    return save_fig(fig, "04_top10_regions.png")


def run_user_profile_analysis(df: pd.DataFrame):
    """
    执行任务四：用户画像分析的完整流程。

    Args:
        df: 清洗后的微博数据
    """
    print(f"\n{'='*60}")
    print("👤 任务四：用户画像统计")
    print(f"{'='*60}")

    gender = analyze_gender_ratio(df)
    plot_gender_ratio(gender)

    top10 = analyze_top10_regions(df)
    plot_top10_regions(top10)

    print()
