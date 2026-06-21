"""
analysis.text_analysis.py — 任务五（加分项）：基础文本分析
=============================================================
对微博内容进行中文分词和文本特征提取。

分析内容：
  1. 高频关键词统计（TOP 30） → 终端列表输出
  2. 词云图生成 → PNG 图表

技术栈：
  - jieba：中文分词（精确模式）
  - wordcloud：词云渲染（自动查找中文字体文件）
  - 自定义停用词表：过滤无意义虚词、标点、URL 残留

输出图表：
  - output/charts/05_wordcloud.png

依赖：
  pip install jieba wordcloud
"""

import re
import os
from urllib.parse import unquote
from html import unescape
from collections import Counter

import pandas as pd

# 模块加载时检查可选依赖，避免爬虫跑完才报错
try:
    import jieba
    _JIEBA_AVAILABLE = True
except ImportError:
    _JIEBA_AVAILABLE = False
    print(
        "[文本分析] ⚠️ jieba 未安装，分词不可用。"
        "安装: pip install jieba --proxy http://127.0.0.1:7897"
    )

try:
    from wordcloud import WordCloud
    _WORDCLOUD_AVAILABLE = True
except ImportError:
    _WORDCLOUD_AVAILABLE = False
    print(
        "[文本分析] ⚠️ wordcloud 未安装，词云不可用。"
        "安装: pip install wordcloud --proxy http://127.0.0.1:7897"
    )

from visualization.plotter import save_fig, new_figure


# ================================================================
# 中文字体检测（WordCloud 需要字体文件路径）
# ================================================================

def _find_chinese_font_path() -> str | None:
    """
    在系统中查找可用的中文字体文件。

    matplotlib 可以按名称引用字体，但 WordCloud 需要实际文件路径，
    因此需要单独的字体查找逻辑。

    Returns:
        str | None: 字体文件路径，找不到返回 None
    """
    import matplotlib.font_manager as fm

    # 按优先级尝试常见中文字体
    candidates = [
        "SimHei", "Microsoft YaHei", "Noto Sans SC",
        "STXihei", "KaiTi",
    ]
    for name in candidates:
        try:
            path = fm.findfont(name, fallback_to_default=False)
            if path and os.path.exists(path):
                return path
        except Exception:
            continue

    # 兜底：遍历系统已注册字体
    for f in fm.fontManager.ttflist:
        if any(
            kw in f.name
            for kw in ["Hei", "YaHei", "CJK", "Song", "Kai", "Ming"]
        ):
            if os.path.exists(f.fname):
                return f.fname
    return None


_WORDCLOUD_FONT_PATH = _find_chinese_font_path()
if _WORDCLOUD_FONT_PATH:
    print(f"[文本分析] 词云字体: {_WORDCLOUD_FONT_PATH}")
else:
    print("[文本分析] ⚠️ 未找到中文字体文件，词云可能显示方块！")


# ================================================================
# 停用词表
# ================================================================

STOP_WORDS = set([
    # -- 标点 --
    "，", "。", "！", "？", "、", "；", "：",
    """, """, "'", "'", "（", "）",
    "【", "】", "《", "》", "…", "—", "～",
    "＃", "＠", "＆",
    # -- 高频虚词 --
    "的", "了", "在", "是", "我", "有", "和", "就",
    "不", "人", "都", "一", "一个", "上", "也", "很",
    "到", "说", "要", "去", "你", "会", "着",
    "没有", "看", "好", "自己", "这", "他", "她",
    "它", "们", "那", "些",
    "什么", "怎么", "如何", "为什么", "还是",
    "但", "被", "把", "从", "让", "给", "为",
    "对", "与", "或", "且", "并", "而", "及",
    "所以", "因为", "如果", "虽然",
    "可以", "可能", "应该", "已经", "正在", "将", "能",
    "会", "过", "没",
    "吗", "吧", "呢", "啊", "哦", "嗯", "哈", "嘛",
    "这个", "那个", "哪个", "这样", "那样", "一样",
    "只是", "就是", "真的", "的话", "不是", "还有",
    "可以", "觉得", "知道",
    "今天", "明天", "昨天", "现在", "以后", "以前",
    "时候", "时间",
    "大家", "我们", "他们", "你们",
    "我的", "你的", "他的", "她的",
    "一下", "一点", "一种",
    "这里", "那里", "哪里",
    "这么", "那么", "怎么", "什么",
    "为啥", "干嘛", "怎么着",
    "来", "去", "做", "想", "让", "用", "吃", "玩",
    # -- 微博平台噪音 --
    "微博", "转发", "视频", "网页", "链接",
    "全文", "展开", "收起", "查看",
    "网页链接", "分享", "图片", "评论", "点赞",
    "原图", "头条", "文章",
    # -- HTML / URL 残留 --
    "amp", "nbsp", "gt", "lt", "quot", "apos",
    "text", "http", "https",
    "com", "cn", "org", "www", "html", "source", "link",
    "relate", "comment", "repost", "like",
])


# ================================================================
# 中文分词
# ================================================================

def tokenize_text(texts: pd.Series) -> list[str]:
    """
    对博文内容列表进行中文分词，过滤停用词。

    处理流程：
    1. 去除 HTTP URL
    2. 解码 URL 百分号编码（%E6%B2%88 → 沈）
    3. 解码 HTML 实体（&amp; → &）
    4. 去除十六进制编码残留
    5. jieba 精确模式分词
    6. 过滤：单字、停用词、纯数字、短小写英文

    Args:
        texts: 博文内容 Series

    Returns:
        list[str]: 所有有效词语的扁平列表
    """
    if not _JIEBA_AVAILABLE:
        print("[文本分析] ❌ jieba 不可用，无法分词")
        return []

    all_words = []

    for text in texts:
        if not isinstance(text, str) or not text.strip():
            continue

        # 1. 去除 HTTP URL
        text = re.sub(r"https?://\S+", "", text)

        # 2. 解码 URL 编码（恢复被编码的中文）
        text = unquote(text, errors="ignore")

        # 3. 解码 HTML 实体
        text = unescape(text)

        # 4. 去除十六进制长串（URL 编码残留，≥8 位纯十六进制）
        text = re.sub(r"\b[a-fA-F0-9]{8,}\b", "", text)

        # 5. 保留中文、字母、数字，其余替换为空格
        text = re.sub(r"[^一-龥a-zA-Z0-9]", " ", text)

        # 6. 分词
        words = jieba.cut(text, cut_all=False)

        for word in words:
            word = word.strip().lower()
            # 过滤条件
            if len(word) < 2:               # 单字
                continue
            if word in STOP_WORDS:          # 停用词
                continue
            if word.isdigit():              # 纯数字
                continue
            # 短小写英文（保留全大写缩写如 AI/VR 和混合数字如 5G）
            if re.match(r"^[a-z]+$", word) and len(word) <= 2:
                continue
            all_words.append(word)

    return all_words


# ================================================================
# 关键词频率分析
# ================================================================

def analyze_keyword_frequency(
    texts: pd.Series, top_n: int = 30
) -> pd.DataFrame:
    """
    统计博文内容中的高频关键词。

    Args:
        texts: 博文内容 Series
        top_n: 返回前 N 个高频词

    Returns:
        pd.DataFrame: columns=['关键词', '出现次数']
    """
    if texts.empty:
        print("[文本分析] 无文本数据，跳过")
        return pd.DataFrame()

    print("  正在进行分词和关键词提取...")
    words = tokenize_text(texts)
    if not words:
        print("[文本分析] 分词结果为空，跳过")
        return pd.DataFrame()

    word_counts = Counter(words)
    top_words = word_counts.most_common(top_n)

    df = pd.DataFrame(top_words, columns=["关键词", "出现次数"])
    print(f"  总词汇量: {len(word_counts)} 个")
    print("  TOP10 关键词:")
    for i, (word, count) in enumerate(top_words[:10], 1):
        print(f"    {i:2d}. {word}: {count} 次")

    return df


# ================================================================
# 词云图
# ================================================================

def plot_wordcloud(
    texts: pd.Series,
    keyword_df: pd.DataFrame = None,
) -> str:
    """
    生成微博话题词云图。

    优先使用词频字典模式（更可控，避免 jieba 二次调用），
    仅在无 keyword_df 时回退到全文分词模式。

    Args:
        texts: 博文内容 Series
        keyword_df: 可选，analyze_keyword_frequency() 的输出

    Returns:
        str: 保存的图表文件路径
    """
    if not _WORDCLOUD_AVAILABLE:
        print("[文本分析] ❌ wordcloud 库不可用，跳过词云生成")
        return ""

    if texts.empty:
        print("[文本分析] 无文本数据，跳过词云")
        return ""

    print("  正在生成词云图...")
    if not _WORDCLOUD_FONT_PATH:
        print("  ⚠️ 未找到中文字体，词云中文可能显示为方块！")

    # WordCloud 公共参数
    wc_kwargs = dict(
        font_path=_WORDCLOUD_FONT_PATH,
        width=1200,
        height=800,
        background_color="white",
        max_words=200,
        colormap="viridis",
        min_font_size=10,
        max_font_size=150,
        relative_scaling=0.5,
        prefer_horizontal=0.9,
    )

    if keyword_df is not None and not keyword_df.empty:
        # 模式 1：词频字典（推荐）
        freq_dict = dict(
            zip(keyword_df["关键词"], keyword_df["出现次数"])
        )
        wc = WordCloud(**wc_kwargs).generate_from_frequencies(freq_dict)
    else:
        # 模式 2：全文分词
        if not _JIEBA_AVAILABLE:
            print("[文本分析] ❌ jieba 不可用，无法生成词云")
            return ""
        words = tokenize_text(texts)
        if not words:
            print("[文本分析] 分词结果为空，跳过词云")
            return ""
        text = " ".join(words)
        wc = WordCloud(**wc_kwargs).generate(text)

    fig, ax = new_figure(figsize=(12, 8))
    ax.imshow(wc, interpolation="bilinear")
    ax.axis("off")
    ax.set_title("微博话题词云图", fontweight="bold", pad=20, fontsize=16)

    return save_fig(fig, "05_wordcloud.png")


# ================================================================
# 主入口
# ================================================================

def run_text_analysis(df: pd.DataFrame):
    """
    执行任务五（加分项）：基础文本分析的完整流程。

    Args:
        df: 清洗后的微博数据
    """
    print(f"\n{'='*60}")
    print("📝 任务五（加分项）：基础文本分析")
    print(f"{'='*60}")

    if not _JIEBA_AVAILABLE:
        print(
            "[文本分析] ❌ jieba 未安装，跳过文本分析。"
            "安装: pip install jieba --proxy http://127.0.0.1:7897"
        )
        return
    if not _WORDCLOUD_AVAILABLE:
        print(
            "[文本分析] ⚠️ wordcloud 未安装，仅做关键词统计。"
            "安装: pip install wordcloud --proxy http://127.0.0.1:7897"
        )

    if "content" not in df.columns:
        print("[文本分析] 缺少 content 列，跳过")
        return

    # 过滤出有效文本
    texts = df["content"].dropna()
    texts = texts[texts != ""]
    texts = texts[texts != "（无内容）"]

    if texts.empty:
        print("[文本分析] 无有效文本内容，跳过")
        return

    print(f"  文本数量: {len(texts)} 条")

    # 关键词频率
    kw_df = analyze_keyword_frequency(texts, top_n=30)

    # 词云图
    plot_wordcloud(texts, kw_df)

    print()
