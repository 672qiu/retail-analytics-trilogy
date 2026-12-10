-- ============================================================
-- 三个项目的 SQL 版本（数据源：UCI Online Retail II 清洗后 uci_clean.csv）
-- 方言：PostgreSQL / MySQL 8+ 通用（窗口函数），个别语法差异已在行内注明
-- 导入：data/processed/uci_clean.csv -> 表 retail_clean；
--       data/processed/uci_cancelled.csv -> 表 retail_cancelled。字段如下：
--   Invoice, StockCode, Description, Quantity, InvoiceDate, Price, CustomerID, Country, Revenue
-- ============================================================

-- ---------- Q1 核心经营指标：GMV / 订单数 / 客单价 ----------
SELECT
    ROUND(SUM(Revenue), 2)                    AS gmv_gbp,
    COUNT(DISTINCT Invoice)                   AS orders,
    ROUND(SUM(Revenue) / COUNT(DISTINCT Invoice), 2) AS aov_gbp,
    COUNT(DISTINCT CustomerID)                AS customers,
    COUNT(DISTINCT StockCode)                 AS skus
FROM retail_clean;
-- 预期：GMV≈£20.12M / 订单 39,565 / 客单价 £508.58 / 客户 5,861 / SKU 4,905

-- ---------- Q2 月度销售趋势（找旺季） ----------
SELECT
    TO_CHAR(InvoiceDate, 'YYYY-MM') AS month,   -- MySQL 用 DATE_FORMAT(InvoiceDate,'%Y-%m')
    ROUND(SUM(Revenue), 2)          AS revenue,
    COUNT(DISTINCT Invoice)         AS orders
FROM retail_clean
GROUP BY TO_CHAR(InvoiceDate, 'YYYY-MM')
ORDER BY month;
-- 峰值月应为 2011-11，£1,457,746

-- ---------- Q3 商品 ABC 帕累托：多少 SKU 贡献 80% 销售额 ----------
WITH sku_sales AS (
    SELECT StockCode, SUM(Revenue) AS rev
    FROM retail_clean
    GROUP BY StockCode
), ranked AS (
    SELECT
        StockCode, rev,
        ROW_NUMBER() OVER (ORDER BY rev DESC) AS rn,
        SUM(rev) OVER () AS total_rev
    FROM sku_sales
), cum AS (
    SELECT *, SUM(rev) OVER (ORDER BY rn) / total_rev AS cum_share
    FROM ranked
)
SELECT
    COUNT(*) FILTER (WHERE cum_share <= 0.8) + 1 AS sku_for_80pct,  -- MySQL 用 SUM(CASE WHEN ... THEN 1 ELSE 0 END)
    ROUND((COUNT(*) FILTER (WHERE cum_share <= 0.8) + 1) * 100.0 /
          (SELECT COUNT(*) FROM sku_sales), 1) AS sku_share_pct
FROM cum;
-- 预期：约 1,037 个 SKU（21.1%）贡献 80%

-- ---------- Q4 取消订单流失金额（按国家） ----------
-- 说明：取消单在原表 uci_cancelled.csv 中，Invoice 以 C 开头、Revenue 为负
SELECT
    Country,
    COUNT(DISTINCT Invoice)          AS cancel_orders,
    ROUND(SUM(ABS(Revenue)), 2)      AS cancel_amount
FROM retail_cancelled
GROUP BY Country
ORDER BY cancel_amount DESC
LIMIT 8;
-- 预期：英国占取消金额约 88.3%

-- ---------- Q5 RFM 分层（中位数二分，客户级） ----------
WITH customer AS (
    SELECT
        CustomerID,
        (DATE '2011-12-09' - MAX(InvoiceDate)::date) AS R,  -- MySQL 用 DATEDIFF('2011-12-09', MAX(InvoiceDate))
        COUNT(DISTINCT Invoice)                       AS F,
        SUM(Revenue)                                  AS M
    FROM retail_clean
    WHERE CustomerID IS NOT NULL AND CustomerID <> ''
    GROUP BY CustomerID
), med AS (
    SELECT
        PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY R) AS medR,
        PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY F) AS medF,
        PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY M) AS medM
    FROM customer
), tagged AS (
    SELECT
        c.*,
        CASE WHEN R <= medR THEN 1 ELSE 0 END AS r_hi,
        CASE WHEN F >= medF THEN 1 ELSE 0 END AS f_hi,
        CASE WHEN M >= medM THEN 1 ELSE 0 END AS m_hi
    FROM customer c CROSS JOIN med
)
SELECT
    r_hi || f_hi || m_hi AS code,
    COUNT(*)             AS customers,
    ROUND(SUM(M), 2)     AS revenue,
    ROUND(SUM(M) * 100.0 / (SELECT SUM(M) FROM customer), 1) AS revenue_pct
FROM tagged
GROUP BY r_hi || f_hi || m_hi
ORDER BY revenue DESC;
-- 预期：前 20% 客户贡献 77.2%；重要价值客户约 1,897 人

-- ---------- Q6 帕累托二八：前 20% 客户贡献多少 ----------
WITH customer AS (
    SELECT CustomerID, SUM(Revenue) AS M
    FROM retail_clean
    WHERE CustomerID IS NOT NULL AND CustomerID <> ''
    GROUP BY CustomerID
), ranked AS (
    SELECT M, ROW_NUMBER() OVER (ORDER BY M DESC) AS rn, COUNT(*) OVER () AS n
    FROM customer
)
SELECT ROUND(SUM(M) FILTER (WHERE rn <= n * 0.2) * 100.0 / SUM(M), 1) AS top20_share_pct
FROM ranked;
-- 预期：77.2%
