"""
微博爬虫与数据分析 — 全局配置文件
====================================
使用前请完成以下步骤：

1. 在浏览器中登录 weibo.com
2. 按 F12 → Application → Cookies → weibo.com → 复制 SUB 字段的值
3. 将复制的值粘贴到下方 COOKIE 变量中
4. 根据需要修改 TOPIC_KEYWORD（话题关键词）

注意：Cookie 有时效性
"""

import os

# ============================================================
# 微博认证配置
# ============================================================

# 话题关键词（仅限文娱、生活、美食、文旅、科普类话题）
TOPIC_KEYWORD = "你的话题"

# 浏览器 Cookie 中的 SUB 字段（登录微博后从浏览器开发者工具获取）
COOKIE = "YOUR_SUB_COOKIE_HERE"

# ============================================================
# 爬取策略配置
# ============================================================

# 目标爬取微博数量（搜索 API 上限通常为 50-200，Selenium 模式可爬更多）
TARGET_COUNT = 300

# 请求间隔范围（秒），在该范围内随机取值以模拟人类浏览行为
MIN_DELAY = 3.0
MAX_DELAY = 5.0

# 单次请求最大重试次数（仅 API 模式）
MAX_RETRIES = 3

# 重试等待基础时间（秒），实际等待 = base × 2^attempt（指数退避）
RETRY_BASE_WAIT = 5

# 增量保存间隔：每爬取多少条数据自动写入一次 CSV（防止中断丢数据）
SAVE_INTERVAL = 20

# 每页返回数据量（由 API 决定，通常为 10-20 条）
PAGE_SIZE = 10

# ============================================================
# HTTP 请求伪装
# ============================================================

# User-Agent 池，每次请求随机选取以降低被识别概率
USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",

    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",

    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",

    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:126.0) "
    "Gecko/20100101 Firefox/126.0",

    "Mozilla/5.0 (iPhone; CPU iPhone OS 17_5 like Mac OS X) "
    "AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.5 Mobile/15E148 "
    "Safari/604.1",
]

# ============================================================
# 文件路径（自动推导，一般无需修改）
# ============================================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
RAW_DATA_FILE = os.path.join(DATA_DIR, "raw_weibo_data.csv")
CLEANED_DATA_FILE = os.path.join(DATA_DIR, "cleaned_weibo_data.csv")
OUTPUT_DIR = os.path.join(BASE_DIR, "output")
CHARTS_DIR = os.path.join(OUTPUT_DIR, "charts")

# 确保关键目录存在
os.makedirs(DATA_DIR, exist_ok=True)
os.makedirs(CHARTS_DIR, exist_ok=True)

# ============================================================
# 合规声明（运行时打印）
# ============================================================

COMPLIANCE_NOTICE = """
⚠️  合规提醒：
  - 仅爬取微博公开可见数据
  - 遵守 robots.txt 规则
  - 请求频率控制在合理范围（3-5 秒/次）
  - 数据仅用于课程学习，不传播、不商用
  - 禁止选择政治、色情、暴力等敏感话题
"""
