# 数据来源与许可

## 数据集

本项目三个分析共用一份数据：UCI Machine Learning Repository 的 **Online Retail II**。数据是一家在英国注册的在线零售公司的真实交易记录，商品以礼品为主，包含大量批发客户，时间跨度为 2009-12-01 至 2011-12-09。

| 项目 | 内容 |
| --- | --- |
| 数据集名称 | Online Retail II |
| 发布机构 | UCI Machine Learning Repository（加州大学欧文分校） |
| DOI | 10.24432/C5CG6D |
| 官方页面 | https://doi.org/10.24432/C5CG6D |
| 时间跨度 | 2009-12-01 至 2011-12-09 |
| 原始规模 | 1,067,371 行 × 8 字段（两个年度 sheet） |
| 许可 | CC BY 4.0 |

## 引用

Chen, D. (2012). *Online Retail II* [Dataset]. UCI Machine Learning Repository. https://doi.org/10.24432/C5CG6D

## 许可边界

CC BY 4.0 允许复制、分发、修改及商业使用，条件是署名原作者并注明许可协议。本项目在 README、报告页脚与本文件中均给出数据集名称、DOI 与引用格式，满足署名要求。数据本身按 CC BY 4.0 提供，本项目的分析代码另行采用 MIT 许可（见 LICENSE）。

## 原始文件

原始文件 `data/raw/online_retail_II.xlsx` 未经修改，直接取自 UCI 官方下载链接。可从 DOI 页面下载核对。仓库保留原始文件，使清洗与分析可以在克隆后直接复现。

## 字段字典

| 字段 | 含义 |
| --- | --- |
| Invoice | 发票号。取消订单以字母 C 开头 |
| StockCode | 商品编码 |
| Description | 商品描述 |
| Quantity | 数量。取消订单为负 |
| InvoiceDate | 下单时间 |
| Price | 单价（GBP） |
| CustomerID | 客户编号。部分记录缺失 |
| Country | 客户所在国家 |

## 清洗后的派生文件

`src/prepare_data.py` 从原始文件生成 `data/processed/` 下的明细文件，具体清洗规则与逐步计数见 `data/uci_clean_report.json`。派生文件不入库，由脚本重建。派生表新增字段：

| 字段 | 含义 |
| --- | --- |
| Revenue | Quantity × Price，单位 GBP |

三个分析项目使用的清洗后口径：有效交易 1,037,130 行，取消订单 18,321 行，有效销售额 GBP 20,121,792，订单 39,565 笔，有客户编号的客户 5,861 位。
