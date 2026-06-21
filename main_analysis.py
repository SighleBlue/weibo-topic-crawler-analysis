"""
main_analysis.py — 数据分析入口
================================
读取清洗后的微博数据，依次执行五项统计分析任务并生成图表。

分析任务：
  任务一：时间趋势分析     → 日度趋势图 + 24小时分布图
  任务二：地域特点分析     → 地域饼图 + TOP10 柱状图
  任务三：发布量与粉丝层级  → 每日发布量图 + 粉丝层级饼图
  任务四：用户画像分析     → 性别饼图 + 地域发文 TOP10
  任务五：基础文本分析     → 词云图 + 高频关键词（加分项）

运行方式：
    python main_analysis.py

前置条件：
    先运行 main_crawler.py 生成 cleaned_weibo_data.csv
"""

import sys
import os
import glob

# 确保项目根目录在 import 路径中
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import pandas as pd

from config import CLEANED_DATA_FILE, CHARTS_DIR

from analysis.time_analysis import run_time_analysis
from analysis.geo_analysis import run_geo_analysis
from analysis.volume_fans_analysis import run_volume_fans_analysis
from analysis.user_profile import run_user_profile_analysis
from analysis.text_analysis import run_text_analysis


# ================================================================
# 数据加载
# ================================================================

def load_data() -> pd.DataFrame:
    """
    加载清洗后的微博数据并准备时间列。

    Returns:
        pd.DataFrame: 清洗数据，publish_time 已转为 datetime 类型
    """
    if not os.path.exists(CLEANED_DATA_FILE):
        print(f"❌ 错误：数据文件不存在: {CLEANED_DATA_FILE}")
        print("   请先运行 main_crawler.py 爬取数据！")
        return pd.DataFrame()

    df = pd.read_csv(CLEANED_DATA_FILE, encoding="utf-8-sig")

    if "publish_time" in df.columns:
        df["publish_time"] = pd.to_datetime(
            df["publish_time"], errors="coerce"
        )

    print(f"\n✅ 数据加载成功: {len(df)} 条记录")
    print(f"   字段: {', '.join(df.columns)}")
    return df


# ================================================================
# 终端输出辅助
# ================================================================

def _print_header():
    """打印分析程序头部横幅。"""
    print(f"\n{'='*60}")
    print("📊 微博话题数据多维度统计分析")
    print("   Python 编程基础 — 期末项目")
    print(f"{'='*60}")


def _print_data_overview(df: pd.DataFrame):
    """
    打印数据概览摘要。

    Args:
        df: 已加载的清洗数据
    """
    print("\n📋 数据概览:")
    print(f"   记录数: {len(df)}")

    if "publish_time" in df.columns:
        valid_times = df["publish_time"].dropna()
        if len(valid_times) > 0:
            print(
                f"   时间范围: {valid_times.min()} ~ {valid_times.max()}"
            )

    if "is_original" in df.columns:
        original_count = (df["is_original"] == "是").sum()
        pct = original_count / len(df) * 100 if len(df) > 0 else 0
        print(f"   原创微博: {original_count} 条 ({pct:.1f}%)")


def _print_generated_charts(existing_before: set):
    """
    对比运行前后的图表文件，列出本次新生成的图表。

    Args:
        existing_before: 运行前 output/charts/ 中已有 PNG 的路径集合
    """
    existing_after = set(
        glob.glob(os.path.join(CHARTS_DIR, "*.png"))
    )
    new_charts = existing_after - existing_before
    chart_count = len(new_charts)

    if chart_count > 0:
        print("\n📊 新生成的图表:")
        for chart in sorted(new_charts):
            print(f"   📈 {os.path.basename(chart)}")
    else:
        print("\n📊 图表已更新（覆盖已有文件）")
        print(f"   已有图表: {len(existing_after)} 张")

    total = chart_count if chart_count > 0 else len(existing_after)
    print(f"\n{'='*60}")
    print(f"🎉 全部统计分析完成！")
    print(f"   共生成 {total} 张统计图表")
    print(f"   图表目录: {CHARTS_DIR}")
    print(f"{'='*60}\n")


# ================================================================
# 主入口
# ================================================================

def main():
    """分析主流程：加载数据 → 依次执行五项分析 → 输出图表。"""
    _print_header()

    # 加载数据
    df = load_data()
    if df.empty:
        sys.exit(1)

    _print_data_overview(df)

    # 记录运行前已有的图表（用于区分新旧）
    existing_charts_before = set(
        glob.glob(os.path.join(CHARTS_DIR, "*.png"))
    )

    # 依次执行五项分析任务
    run_time_analysis(df)          # 任务一
    run_geo_analysis(df)           # 任务二
    run_volume_fans_analysis(df)   # 任务三
    run_user_profile_analysis(df)  # 任务四
    run_text_analysis(df)          # 任务五（加分）

    # 输出本次生成的图表列表
    _print_generated_charts(existing_charts_before)


if __name__ == "__main__":
    main()
