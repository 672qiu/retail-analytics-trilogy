# -*- coding: utf-8 -*-
"""
项目1：真实电商经营分析（UCI Online Retail II）
三个洞察：① 25个月销售趋势 ② 商品ABC帕累托 ③ 取消订单金额流失
输出 dashboard_stats.json 供 build 生成 HTML
"""
import csv, json
from collections import defaultdict
from datetime import datetime

from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
CLEAN = str(ROOT / "data" / "processed" / "uci_clean.csv")
CANCEL = str(ROOT / "data" / "processed" / "uci_cancelled.csv")
REPORT = str(ROOT / "data" / "uci_clean_report.json")
OUT = str(ROOT / "data" / "processed" / "dashboard_stats.json")

monthly = defaultdict(lambda: dict(revenue=0.0, qty=0, orders=set(), cid=set()))
sku = defaultdict(lambda: dict(revenue=0.0, qty=0, desc=""))
country = defaultdict(lambda: dict(revenue=0.0, orders=set()))
total_rev = 0.0
all_orders = set()
all_cid = set()
row_count = 0

with open(CLEAN, encoding="utf-8-sig", newline="") as f:
    for r in csv.DictReader(f):
        m = r["InvoiceDate"][:7]
        rev = float(r["Revenue"]); qty = int(r["Quantity"])
        monthly[m]["revenue"] += rev; monthly[m]["qty"] += qty
        monthly[m]["orders"].add(r["Invoice"])
        if r["CustomerID"]: monthly[m]["cid"].add(r["CustomerID"])
        s = sku[r["StockCode"]]
        s["revenue"] += rev; s["qty"] += qty
        if not s["desc"] and r["Description"]: s["desc"] = r["Description"]
        country[r["Country"]]["revenue"] += rev
        country[r["Country"]]["orders"].add(r["Invoice"])
        total_rev += rev
        all_orders.add(r["Invoice"])
        if r["CustomerID"]: all_cid.add(r["CustomerID"])
        row_count += 1

# 月度序列
months = []
for m in sorted(monthly):
    d = monthly[m]
    months.append(dict(month=m, revenue=round(d["revenue"], 2), qty=d["qty"],
                       orders=len(d["orders"]), customers=len(d["cid"]),
                       aov=round(d["revenue"] / len(d["orders"]), 2) if d["orders"] else 0))
# 峰值月
peak = max(months, key=lambda x: x["revenue"])

# ABC：SKU 按销售额降序，累计贡献
skus = sorted([dict(code=k, **v) for k, v in sku.items()], key=lambda x: -x["revenue"])
cum = 0.0
abc80_n = abc50_n = None
for i, s in enumerate(skus):
    cum += s["revenue"]
    if abc50_n is None and cum / total_rev >= 0.5: abc50_n = i + 1
    if abc80_n is None and cum / total_rev >= 0.8: abc80_n = i + 1
    s["cum_pct"] = round(cum / total_rev * 100, 2)
abc = dict(
    total_sku=len(skus),
    sku_for_50pct=abc50_n, sku_for_50pct_share=round(abc50_n / len(skus) * 100, 1),
    sku_for_80pct=abc80_n, sku_for_80pct_share=round(abc80_n / len(skus) * 100, 1),
    top10=[dict(code=s["code"], desc=s["desc"][:40], revenue=round(s["revenue"], 2),
                share=round(s["revenue"] / total_rev * 100, 2)) for s in skus[:10]],
    curve=[dict(rank_pct=round((i + 1) / len(skus) * 100, 2), cum_pct=s["cum_pct"])
           for i, s in enumerate(skus)],
)

# 取消订单
cancel_rows = 0
cancel_by_country = defaultdict(float)
cancel_by_sku = defaultdict(lambda: dict(amount=0.0, qty=0, desc=""))
cancel_by_month = defaultdict(float)
cancel_invoices = set()
cancel_amount = 0.0
with open(CANCEL, encoding="utf-8-sig", newline="") as f:
    for r in csv.DictReader(f):
        amt = abs(float(r["Revenue"]))
        cancel_rows += 1
        cancel_amount += amt
        cancel_invoices.add(r["Invoice"])
        cancel_by_country[r["Country"]] += amt
        cancel_by_month[r["InvoiceDate"][:7]] += amt
        s = cancel_by_sku[r["StockCode"]]
        s["amount"] += amt; s["qty"] += abs(int(r["Quantity"]))
        if not s["desc"] and r["Description"]: s["desc"] = r["Description"]

cancel = dict(
    rows=cancel_rows, invoices=len(cancel_invoices), amount=round(cancel_amount, 2),
    share_of_gross=round(cancel_amount / (total_rev + cancel_amount) * 100, 2),
    avg_per_invoice=round(cancel_amount / len(cancel_invoices), 2),
    by_country=[dict(country=k, amount=round(v, 2), share=round(v / cancel_amount * 100, 1))
                for k, v in sorted(cancel_by_country.items(), key=lambda x: -x[1])[:8]],
    by_sku=[dict(code=k, desc=v["desc"][:40], amount=round(v["amount"], 2),
                 qty=v["qty"], share=round(v["amount"] / cancel_amount * 100, 1))
            for k, v in sorted(cancel_by_sku.items(), key=lambda x: -x[1]["amount"])[:8]],
    by_month=[dict(month=m, amount=round(v, 2)) for m, v in sorted(cancel_by_month.items())],
    top1_country_share=round(max(cancel_by_country.values()) / cancel_amount * 100, 1),
)

# 异常冲销核对：取消金额中若某 SKU 存在等额正向销售，属于账面冲销而非真实流失。
# 对取消金额 Top SKU 逐一比对正向销售额，标记冲销比例 >=80% 的项目。
offset_items = []
pos_by_sku = {code: v["revenue"] for code, v in sku.items()}
for s in cancel["by_sku"]:
    pos_rev = pos_by_sku.get(s["code"], 0.0)
    ratio = min(pos_rev, s["amount"]) / s["amount"] if s["amount"] > 0 else 0
    if ratio >= 0.8:
        offset_items.append(dict(code=s["code"], desc=s["desc"], cancel_amount=s["amount"],
                                 positive_revenue=round(pos_rev, 2), offset_ratio=round(ratio * 100, 1)))
cancel["offset_items"] = offset_items
cancel["offset_amount_top"] = round(sum(x["cancel_amount"] for x in offset_items), 2)
cancel["net_loss_estimate"] = round(cancel_amount - sum(x["cancel_amount"] for x in offset_items), 2)

# 国家分布（有效销售）
ctry = sorted([dict(country=k, revenue=round(v["revenue"], 2),
                    orders=len(v["orders"]),
                    share=round(v["revenue"] / total_rev * 100, 1))
               for k, v in country.items()], key=lambda x: -x["revenue"])

clean_report = json.load(open(REPORT, encoding="utf-8"))
out = dict(
    meta=dict(source="UCI Online Retail II", doi="10.24432/C5CG6D", license="CC BY 4.0",
              period=[months[0]["month"], months[-1]["month"]], months=len(months),
              clean_rows=row_count, note="币种为原数据英镑£；有效交易=剔除取消单/服务项/价格≤0后"),
    overview=dict(total_revenue=round(total_rev, 2), orders=len(all_orders),
                  customers=len(all_cid), countries=len(ctry), skus=len(skus),
                  aov=round(total_rev / len(all_orders), 2),
                  avg_monthly=round(total_rev / len(months), 2),
                  peak_month=peak["month"], peak_revenue=peak["revenue"]),
    monthly=months, abc=abc, cancel=cancel, country=ctry[:8],
    cleaning=clean_report["cleaning"], after_clean=clean_report["after_clean"],
)
with open(OUT, "w", encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False, indent=2, default=float)

print("=== 项目1 指标计算完成 ===")
print(f"有效销售额 £{total_rev:,.0f} | 订单 {len(all_orders):,} | 客户 {len(all_cid):,} | SKU {len(skus):,} | 客单价 £{total_rev/len(all_orders):,.2f}")
print(f"峰值月 {peak['month']} £{peak['revenue']:,.0f}")
print(f"ABC: 前 {abc50_n} SKU({abc['sku_for_50pct_share']}%) 贡献50% | 前 {abc80_n} SKU({abc['sku_for_80pct_share']}%) 贡献80%")
print(f"取消: {cancel['rows']:,}行 / {cancel['invoices']:,}单 / £{cancel['amount']:,.0f} | 英国占 {cancel['top1_country_share']}%")
print(f"国家Top: {[(c['country'],c['share']) for c in ctry[:5]]}")
