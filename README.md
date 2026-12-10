# 英国在线零售：经营诊断、客户分层与策略验证

基于 UCI Online Retail II 真实交易数据（1,067,371 行）的三个递进分析：经营现状 → 客户结构 → 策略效果。用 Python 完成数据治理与统计检验，用 SQL 实现同口径取数，交付三个可离线打开的 HTML 报告。

> 数据来源：加州大学欧文分校机器学习仓库 Online Retail II，英国注册电商 2010–2011 年真实交易记录。[来源、引用与许可见此](docs/data_source.md)。

**在线报告（点击即在浏览器打开研报风页面）：**[项目主页](https://672qiu.github.io/retail-analytics-trilogy/) · [01 经营分析](https://672qiu.github.io/retail-analytics-trilogy/project1-dashboard.html) · [02 RFM 分层](https://672qiu.github.io/retail-analytics-trilogy/project2-rfm.html) · [03 A/B 实验](https://672qiu.github.io/retail-analytics-trilogy/project3-abtest.html) · [核心发现概览](#核心结果)

---

## 核心结果

| # | 问题 | 结果 | 依据 |
| - | ---- | ---- | ---- |
| 1 | 销售由哪些商品驱动 | 1,037 个商品（21.1%）贡献 80% 销售额 | 商品 ABC 累计曲线 |
| 2 | 取消订单规模如何 | 7,441 笔取消订单，账面 GBP 72.9 万（占毛额 3.5%）；其中大额项含等额冲销 | 取消订单归因 + 冲销核对 |
| 3 | 客户价值如何分布 | 5,861 位客户中，前 20% 贡献 77.2% 消费 | RFM 八层 + 帕累托曲线 |
| 4 | 分层是否有统计依据 | Pearson/ANOVA/Welch t 均显著（p<0.001） | η²=0.041，见统计检验表 |
| 5 | 推荐排序改动效果如何 | 模拟实验提升 1.74pp（p=0.0133） | 事后功效 69.7%，见局限 |

---

## 业务问题与方法

| 项目 | 问题 | 方法 |
| ---- | ---- | ---- |
| 01 经营分析 | 卖了多少、靠谁在卖、哪里漏损 | 月度聚合、SKU 帕累托、取消订单归因 |
| 02 客户分层 | 哪些客户值得重点维护 | R/F/M 中位数二分八分层、相关性检验、ANOVA、Welch t |
| 03 策略验证 | 推荐排序改动能否提升转化 | 分层随机模拟、两比例 z 检验、Cohen's h、功效分析、Cochran's Q |

三个项目使用同一份清洗后数据，口径一致。逐客户结果、实验明细和统计结果分别保存在 `data/processed/`（由脚本生成）。

---

## 数据治理

原始 1,067,371 行经清洗得到有效交易 1,037,130 行、取消订单 18,321 行。主要处理：

| 处理 | 数量 | 依据 |
| ---- | ---- | ---- |
| 取消订单（Invoice 以 C 开头）单独拆表 | 18,321 | 退款不并入销售额 |
| Price ≤ 0 剔除 | 6,207 | 赠品或调整项，无营收 |
| 非商品编码（POST/DOT/MANUAL 等）剔除 | 5,713 | 运费与手工调整非商品交易 |
| CustomerID 缺失行 | 234,451（22.6%） | 保留在交易级分析，客户级分析剔除 |

清洗逻辑在 `src/prepare_data.py`，逐步计数与规则记录在 `data/uci_clean_report.json`。派生数据不入库，由脚本重建。

---

## 数据口径与局限

- 有效销售额 = Quantity × Price，币种沿用原数据 GBP；取消订单按金额绝对值统计，账面金额占毛额 3.5%。取消金额 Top SKU 中存在等额正向销售（账面冲销），剔除后净流失更低，详见项目 1 报告的冲销核对。
- RFM 以 2011-12-09 为基准日，R/F/M 各按中位数二分；客户级分析剔除缺失 ID 行，与交易级口径不同。
- ANOVA 的 η²=0.041，分层仅解释约 4% 的消费差异。分层区分人群有效，但同层内部差异较大。
- 项目 3 是模拟实验：基于真实客户 RFM 分布生成，基线转化率与提升幅度为预设参数，并非线上观测。各层预设值见项目 3 报告的"实验设计"。
- 项目 3 事后功效 69.7%，低于 80% 标准；异质性检验 p=0.108 不支持按人群差异化投放。

---

## 复现步骤

```bash
pip install -r requirements.txt
python src/prepare_data.py          # 原始 xlsx -> 清洗 CSV（约 1 分钟）
python src/dashboard_analysis.py    # 项目 1 指标
python src/rfm_analysis.py          # 项目 2 分层与检验
python src/ab_analysis.py           # 项目 3 模拟与检验
python src/build_reports.py         # 生成三个 HTML 报告
python src/build_homepage.py        # 生成作品集主页
```

报告生成后位于 `outputs/`，浏览器直接打开即可，无需联网或本地服务器。分析脚本使用 Python 3.11 标准库实现统计分布，不依赖 scipy。

---

## 交付物

| 文件 | 说明 |
| ---- | ---- |
| 三个 HTML 报告 | `outputs/` 下，内联 SVG 图表，离线可读 |
| 作品集主页 | `outputs/portfolio-home.html`，含三个项目二维码 |
| 清洗留痕 | `data/uci_clean_report.json`，逐步计数与规则 |
| SQL 查询 | `sql/analysis.sql`，与 Python 口径一致的 6 条查询 |
| 数据来源说明 | `docs/data_source.md`，DOI、许可与引用 |
| 字段字典 | `docs/data_dictionary.md` |
| 分析报告 | `docs/analysis_report.md`，方法与结论 |
| 决策备忘录 | `docs/decision_memo.md`，一页纸建议 |

---

## 技术栈

Python 3.11 ｜ pandas ｜ openpyxl（读取 xlsx）｜ 标准库统计实现 ｜ SQLite/SQL ｜ 内联 SVG

---

## 联系方式

苏子乐 ｜ 2179838271@qq.com ｜ 19157419997 ｜ 广州
求职意向：数据分析实习生
