# 微博热点话题数据爬取与多维度统计分析

---

## 📋 项目简介

自主选取微博热搜话题（文娱 / 生活 / 美食 / 文旅 / 科普类），编写爬虫采集公开微博数据，完成从数据获取、清洗、分析到可视化的完整数据分析流程。

**技术栈**：Python · Selenium · Pandas · Matplotlib · jieba · WordCloud

---

## ✨ 功能


| 模块            | 说明                                     |
| ------------- | -------------------------------------- |
| 🕷️ **微博爬虫**  | Selenium 真实浏览器模式（绕过反爬）+ 纯 API 模式（轻量备选） |
| 🧹 **数据清洗**   | 去重、HTML 标签清理、时间格式统一、缺失值填充、异常值过滤        |
| 📈 **时间趋势分析** | 日度发布量 / 转发量双轴图 + 24 小时时段活跃分布           |
| 📍 **地域分布分析** | 用户省份 / 城市分布饼图 + TOP10 发文地域柱状图          |
| 👥 **用户画像分析** | 性别比例饼图 + 粉丝层级（普通 / 中小 / 大V）分布          |
| ☁️ **文本分析**   | jieba 分词 + 高频关键词统计 + WordCloud 词云图     |
| 📊 **自动出图**   | 所有图表自动保存为高清 PNG（150 DPI），中文字体自适应       |


---

## 🚀 快速开始

### 1. 环境要求

- Python 3.10+
- Chrome 浏览器
- 微博账号（用于获取 Cookie）

### 2. 安装依赖

```bash
pip install -r requirements.txt
```

### 3. 配置

编辑 `config.py`：

```python
# 话题关键词（仅限文娱 / 生活 / 美食 / 文旅 / 科普类）
TOPIC_KEYWORD = "话题"

# 微博 SUB Cookie（登录 weibo.com → F12 → Application → Cookies → SUB）
COOKIE = "你的SUB_Cookie值"
```

> ⚠️ **Cookie 有时效性**，提交 / 演示前一天务必刷新。

### 4. 运行

```bash
# 第一步：爬取数据（Selenium 模式，打开可见浏览器窗口）
python main_crawler.py

# 或后台模式
python main_crawler.py --headless

# 第二步：分析 + 出图
python main_analysis.py
```

---

## 📁 项目结构

```
期末项目/
├── README.md
├── requirements.txt              # Python 依赖清单
├── config.py                     # 全局配置（话题、Cookie、爬取参数）
│
├── main_crawler.py               # 🕷️ 爬虫入口
├── main_analysis.py              # 📊 分析入口
├── report.md                     # 📝 分析报告模板
│
├── crawler/                      # 爬虫模块
│   ├── selenium_crawler.py       # Selenium 浏览器爬虫（主要）
│   ├── weibo_api.py              # 微博移动端 API 封装（备用）
│   ├── parser.py                 # 数据解析（JSON → 标准化 dict）
│   └── utils.py                  # 工具函数（UA 池、重试、日志）
│
├── analysis/                     # 统计分析模块
│   ├── time_analysis.py          # 任务一：时间趋势分析
│   ├── geo_analysis.py           # 任务二：地域分布分析
│   ├── volume_fans_analysis.py   # 任务三：发布量与粉丝层级
│   ├── user_profile.py           # 任务四：用户画像统计
│   └── text_analysis.py          # 任务五：文本分析（加分项）
│
├── visualization/                # 可视化
│   └── plotter.py                # 统一图表配置（字体、配色、导出）
│
├── data/                         # 数据目录（运行后生成）
│   ├── raw_weibo_data.csv        # 原始爬取数据
│   └── cleaned_weibo_data.csv    # 清洗后数据
│
└── output/charts/                # 统计图表（运行后生成）
    ├── 01_daily_trend.png        # 每日趋势图
    ├── 01_hourly_distribution.png# 时段分布图
    ├── 02_geo_pie.png            # 地域饼图
    ├── 02_geo_top10.png          # 地域 TOP10
    ├── 03_daily_volume.png       # 每日发布量
    ├── 03_fans_tier.png          # 粉丝层级饼图
    ├── 04_gender_ratio.png       # 性别比例
    ├── 04_top10_regions.png      # 地域发文 TOP10
    └── 05_wordcloud.png          # 词云图
```

---

## 📊 数据字段


| 分类  | 字段               | 说明            |
| --- | ---------------- | ------------- |
| 博文  | `post_id`        | 微博唯一 ID       |
| 博文  | `publish_time`   | 发布日期时间        |
| 博文  | `content`        | 博文正文（已去 HTML） |
| 博文  | `likes`          | 点赞数           |
| 博文  | `comments_count` | 评论数           |
| 博文  | `reposts`        | 转发数           |
| 博文  | `is_original`    | 是否原创          |
| 用户  | `username`       | 用户名           |
| 用户  | `gender`         | 性别            |
| 用户  | `location`       | 所在地域          |
| 用户  | `followers`      | 粉丝数           |
| 用户  | `following`      | 关注数           |


---

## 🛡️ 合规声明

- ✅ 仅爬取微博**公开可见**数据
- ✅ 遵守 `robots.txt` 规则
- ✅ 请求频率控制在合理范围（3-5 秒 / 次）
- ✅ 数据**仅用于课程学习**，不传播、不商用
- ✅ 禁止爬取政治、色情、暴力等敏感话题
- ✅ 不采集用户手机号、邮箱等隐私信息

---

## 📝 提交清单

根据课程大作业要求，提交内容包括：

1. ✅ 完整可运行的爬虫代码（带注释）
2. ✅ 爬取到的原始数据文件（`data/raw_weibo_data.csv`）
3. ✅ 数据分析处理代码 + 统计图表（`output/charts/` 目录，**9 张**，≥ 4 张要求）
4. ✅ 简短分析报告（`report.md`）

---

## 📄 License

本项目仅用于课程学习目的。

---

