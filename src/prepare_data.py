# -*- coding: utf-8 -*-
"""UCI Online Retail II 数据清洗。

读取 data/raw/online_retail_II.xlsx（两个年度 sheet，共 1,067,371 行），
输出 data/processed/ 下的有效交易与取消订单明细，并生成清洗留痕报告。

运行：python src/prepare_data.py
"""
import csv, json
from collections import Counter
from datetime import datetime
from pathlib import Path
import openpyxl

ROOT = Path(__file__).resolve().parents[1]
SRC_XLSX = ROOT / "data" / "raw" / "online_retail_II.xlsx"
OUT_DIR = ROOT / "data" / "processed"
OUT_CLEAN = OUT_DIR / "uci_clean.csv"
OUT_CANCEL = OUT_DIR / "uci_cancelled.csv"
OUT_REPORT = ROOT / "data" / "uci_clean_report.json"

NON_PRODUCT = {"POST", "DOT", "M", "MANUAL", "AMAZONFEE", "S",
               "BANK CHARGES", "PADS", "CRUK", "C2", "D", "B"}


def is_non_product(code):
    return str(code).strip().upper() in NON_PRODUCT


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    wb = openpyxl.load_workbook(SRC_XLSX, read_only=True, data_only=True)
    counts = Counter()
    clean_rows, cancel_rows = [], []
    min_dt = max_dt = None

    for ws in wb.worksheets:
        counts["sheet_rows_total"] += max(ws.max_row - 1, 0)
        header = None
        for row in ws.iter_rows(values_only=True):
            if header is None:
                header = row
                continue
            counts["raw_rows"] += 1
            inv, code, desc, qty, dt, price, cid, country = row[:8]

            if inv is None or dt is None or price is None or qty is None:
                counts["drop_missing_core"] += 1
                continue
            try:
                price = float(price)
                qty = int(qty)
            except (ValueError, TypeError):
                counts["drop_bad_type"] += 1
                continue
            if price <= 0:
                counts["drop_price_nonpositive"] += 1
                continue
            if is_non_product(code):
                counts["drop_nonproduct"] += 1
                continue

            inv_s = str(inv).strip()
            dt_s = dt.strftime("%Y-%m-%d %H:%M") if isinstance(dt, datetime) else str(dt)
            country = country or "Unknown"
            desc = desc or ""
            cid_s = "" if cid is None or str(cid).strip() == "" else (
                str(int(cid)) if isinstance(cid, float) else str(cid).strip())
            revenue = round(qty * price, 2)
            rec = (inv_s, str(code).strip(), desc, qty, dt_s, price, cid_s, country, revenue)

            if inv_s.upper().startswith("C"):
                cancel_rows.append(rec)
                counts["cancel_rows"] += 1
                continue
            if qty <= 0:
                counts["drop_qty_nonpositive"] += 1
                continue

            clean_rows.append(rec)
            counts["clean_rows"] += 1
            if cid_s == "":
                counts["clean_missing_customer"] += 1
            else:
                counts["clean_with_customer"] += 1
            if min_dt is None or dt_s < min_dt:
                min_dt = dt_s
            if max_dt is None or dt_s > max_dt:
                max_dt = dt_s

    header_cols = ["Invoice", "StockCode", "Description", "Quantity",
                   "InvoiceDate", "Price", "CustomerID", "Country", "Revenue"]
    with open(OUT_CLEAN, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(header_cols)
        w.writerows(clean_rows)
    with open(OUT_CANCEL, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(header_cols)
        w.writerows(cancel_rows)

    total_revenue = round(sum(r[8] for r in clean_rows), 2)
    cancel_amount = round(abs(sum(r[8] for r in cancel_rows)), 2)
    orders = len(set(r[0] for r in clean_rows))
    customers = len(set(r[6] for r in clean_rows if r[6]))
    countries = len(set(r[7] for r in clean_rows))

    report = {
        "source": {
            "name": "UCI Online Retail II",
            "doi": "10.24432/C5CG6D",
            "license": "CC BY 4.0",
            "citation": "Chen, D. (2012). Online Retail II [Dataset]. UCI Machine Learning Repository.",
            "url": "https://doi.org/10.24432/C5CG6D",
            "original_file": "data/raw/online_retail_II.xlsx",
            "sheets": ["Year 2009-2010", "Year 2010-2011"],
            "period": [min_dt, max_dt],
        },
        "cleaning": {
            "raw_rows": counts["raw_rows"],
            "sheet_rows_total": counts["sheet_rows_total"],
            "drop_price_nonpositive": counts["drop_price_nonpositive"],
            "drop_nonproduct": counts["drop_nonproduct"],
            "drop_bad_type": counts["drop_bad_type"],
            "drop_missing_core": counts["drop_missing_core"],
            "cancel_rows_split_out": counts["cancel_rows"],
            "drop_qty_nonpositive": counts["drop_qty_nonpositive"],
            "clean_rows": counts["clean_rows"],
            "clean_missing_customer": counts["clean_missing_customer"],
            "clean_with_customer": counts["clean_with_customer"],
            "rules": [
                "Invoice 以 C 开头的记录为取消订单，从有效交易中拆出，单独分析，不做负金额冲抵",
                "Quantity <= 0 的非取消记录剔除（非 C 开头的退货或调整，业务含义无法确认）",
                "Price <= 0 剔除（赠品或调整项，无营收贡献）",
                "非商品 StockCode（POST/DOT/MANUAL/AMAZONFEE/BANK CHARGES 等服务项）剔除",
                "CustomerID 缺失行保留在交易级分析，RFM 客户级分析剔除（无法归因到具体客户）",
                "Revenue = Quantity x Price，币种沿用原数据英镑（GBP）",
            ],
        },
        "after_clean": {
            "clean_rows": counts["clean_rows"],
            "unique_orders": orders,
            "unique_customers_with_id": customers,
            "countries": countries,
            "total_revenue_gbp": total_revenue,
            "cancel_rows": counts["cancel_rows"],
            "cancel_amount_gbp": cancel_amount,
            "cancel_share_of_gross_pct": round(cancel_amount / (total_revenue + cancel_amount) * 100, 2),
        },
    }
    with open(OUT_REPORT, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)

    print(f"原始行 {counts['raw_rows']:,} -> 有效交易 {counts['clean_rows']:,} + 取消单 {counts['cancel_rows']:,}")
    print(f"期间 {min_dt} ~ {max_dt} | 订单 {orders:,} | 客户 {customers:,} | 国家 {countries}")
    print(f"有效销售额 GBP {total_revenue:,.2f} | 取消金额 GBP {cancel_amount:,.2f}")


if __name__ == "__main__":
    main()
