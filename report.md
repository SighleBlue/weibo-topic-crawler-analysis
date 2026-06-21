# 微博热点话题数据爬取与多维度统计分析 — 分析报告

> **课程**：Python 编程基础 — 期末项目
> **日期**：2026 年 6 月
>
> ⚠️ **合规声明**：本项目仅爬取微博公开可见数据，遵守 robots.txt 规则，请求频率控制在合理范围（3~5 秒/次），数据仅用于课程学习，不传播、不商用。

---

## 一、话题概述

- **选取话题**：`{TOPIC_KEYWORD}`
- **数据总量**：{POST_COUNT} 条微博
- **时间跨度**：{DATE_RANGE}
- **数据来源**：m.weibo.cn 公开搜索 API

> 话题选择理由：{TOPIC_REASON}（文娱/生活/美食/文旅/科普类，符合合规要求）

---

## 二、时间传播规律

### 2.1 日度趋势分析

![每日趋势](output/charts/01_daily_trend.png)

**发现**：

1. 话题从 {START_DATE} 开始出现讨论，{PEAK_DATE} 达到热度高峰
2. 每日博文发布量与转发量呈现 {CORRELATION} 关系
3. 传播周期分为三个阶段：
   - **爆发期**（{BURST_PHASE}）：话题首次出现后快速扩散
   - **高峰期**（{PEAK_PHASE}）：讨论量达到最大值
   - **衰退期**（{DECLINE_PHASE}）：热度逐渐回落

### 2.2 时段活跃度分析

![时段分布](output/charts/01_hourly_distribution.png)

**发现**：

1. 用户活跃高峰集中在 {PEAK_HOURS} 时段
2. 凌晨 {LOW_HOURS} 时段发布量最低
3. 符合 {TARGET_AUDIENCE} 群体的日常作息规律

---

## 三、地域分布特征

![地域饼图](output/charts/02_geo_pie.png)
![地域TOP10](output/charts/02_geo_top10.png)

**发现**：

1. 发文用户覆盖 {REGION_COUNT} 个省/市
2. TOP3 发文地域：{TOP3_REGIONS}
3. 地域分布特征可能与以下因素有关：
   - 话题的地域关联性
   - 微博用户的地域分布基数
   - 当地网络普及率

---

## 四、用户画像特征

### 4.1 性别比例

![性别比例](output/charts/04_gender_ratio.png)

- 男性用户：{MALE_PCT}%
- 女性用户：{FEMALE_PCT}%
- 未知性别：{UNKNOWN_GENDER_PCT}%

**分析**：{GENDER_ANALYSIS}

### 4.2 粉丝层级分布

![粉丝层级](output/charts/03_fans_tier.png)

| 层级 | 人数 | 占比 |
|------|------|------|
| 普通用户 (0-1k 粉丝) | {NORMAL_COUNT} | {NORMAL_PCT}% |
| 中小博主 (1k-1w 粉丝) | {MID_COUNT} | {MID_PCT}% |
| 大V (1w+ 粉丝) | {BIGV_COUNT} | {BIGV_PCT}% |

**分析**：{FANS_TIER_ANALYSIS}

### 4.3 地域发文热度 TOP10

![地域TOP10](output/charts/04_top10_regions.png)

发文最多的三个省市依次为：{TOP3_BY_POST}

**分析**：地域发文热度与微博用户总体地域分布 {CONSISTENCY} 一致，其中 {NOTABLE_REGION} 表现突出，可能与 {REASON} 有关。

---

## 五、文本分析（加分项）

![词云图](output/charts/05_wordcloud.png)

### 高频关键词 TOP15

| 排名 | 关键词 | 出现次数 |
|------|--------|---------|
| 1 | {KW1} | {C1} |
| 2 | {KW2} | {C2} |
| 3 | {KW3} | {C3} |
| 4 | {KW4} | {C4} |
| 5 | {KW5} | {C5} |
| 6 | {KW6} | {C6} |
| 7 | {KW7} | {C7} |
| 8 | {KW8} | {C8} |
| 9 | {KW9} | {C9} |
| 10 | {KW10} | {C10} |
| 11 | {KW11} | {C11} |
| 12 | {KW12} | {C12} |
| 13 | {KW13} | {C13} |
| 14 | {KW14} | {C14} |
| 15 | {KW15} | {C15} |

**分析**：{TEXT_ANALYSIS}

---

## 六、总结

基于以上多维度统计分析，该微博话题的传播规律可归纳为：

1. **时间维度**：话题传播呈现典型的「爆发 → 高峰 → 衰退」生命周期，用户活跃时段集中在 {PEAK_HOURS_SUMMARY}。

2. **空间维度**：讨论用户主要分布在 {MAIN_REGIONS}，地域集中度 {GEO_CONCENTRATION}。

3. **用户维度**：话题参与者以 {DOMINANT_GENDER} 为主，{DOMINANT_TIER} 是传播的主力人群。{FANS_TIER_SUMMARY}

4. **内容维度**：讨论焦点集中在 {KEY_TOPICS} 等方面，反映了用户对该话题的核心关注点。

---

> **附录**：所有统计图表位于 `output/charts/` 目录，原始数据位于 `data/` 目录。
>
> **运行说明**：
> 1. 在 `config.py` 中配置话题关键词和微博 Cookie
> 2. 运行 `python main_crawler.py` 爬取数据
> 3. 运行 `python main_analysis.py` 生成分析图表
