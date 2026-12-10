# 字段字典

## 原始数据字段

`data/raw/online_retail_II.xlsx`，两个年度 sheet，共 1,067,371 行，8 字段。

| 字段 | 类型 | 含义 |
| ---- | ---- | ---- |
| Invoice | 文本 | 发票号，6 位数字；取消订单以字母 C 开头 |
| StockCode | 文本 | 商品编码 |
| Description | 文本 | 商品描述，少量缺失 |
| Quantity | 整数 | 商品数量，取消订单为负 |
| InvoiceDate | 日期时间 | 下单时间 |
| Price | 浮点 | 单价，单位 GBP |
| CustomerID | 文本/浮点 | 客户编号，5 位数字；约 22% 缺失 |
| Country | 文本 | 客户所在国家 |

## 清洗后派生字段

`src/prepare_data.py` 输出的 `data/processed/uci_clean.csv`（有效交易）与 `uci_cancelled.csv`（取消订单），在原始 8 字段基础上新增：

| 字段 | 计算 | 说明 |
| ---- | ---- | ---- |
| Revenue | Quantity × Price | 行金额，GBP。有效交易为正，取消单为负 |

## 分析派生指标

| 指标 | 定义 |
| ---- | ---- |
| GMV | 有效交易的 Revenue 求和 |
| 客单价 AOV | GMV ÷ 有效订单数（Invoice 去重） |
| R（Recency） | 基准日 2011-12-09 距客户最近一次购买的天数 |
| F（Frequency） | 客户购买次数，按 Invoice 去重 |
| M（Monetary） | 客户累计有效消费额 |
| η² | ANOVA 组间平方和 / 总平方和，表示分层解释的方差比例 |
| Cohen's h | 2·arcsin(√p₁) − 2·arcsin(√p₀)，两比例的标准化效应量 |
| 统计功效 | 在给定效应量与样本量下检出真实效应的概率 |

字段与口径的确定过程见 `data/uci_clean_report.json`；SQL 版本的同口径查询见 `sql/analysis.sql`。
