# -*- coding: utf-8 -*-
"""
RFM 用户分层分析 - 项目2（纯标准库实现，无需 numpy/pandas/scipy）
数据源: portfolio/data/uci_clean.csv —— UCI Online Retail II
        DOI 10.24432/C5CG6D · CC BY 4.0 · 真实电商交易数据
口径: 仅含有 CustomerID 的交易（22.8% 缺失 ID 无法归因到人，客户级分析必须剔除）；
      取消订单已在数据清洗层拆出，不计入消费金额。无利润字段，改用件数/客单价刻画价值。
输出: rfm_result.csv（逐客户分层结果）、rfm_stats.json（聚合统计与检验结果）
"""
import csv, json, math
from collections import defaultdict
from datetime import datetime

from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
DATA = str(ROOT / "data" / "processed" / "uci_clean.csv")
OUT_CSV = str(ROOT / "data" / "processed" / "rfm_result.csv")
OUT_JSON = str(ROOT / "data" / "processed" / "rfm_stats.json")

# ---------- 统计函数（Numerical Recipes incomplete beta） ----------
def betacf(a, b, x):
    MAXIT, EPS, FPMIN = 300, 3e-10, 1e-300
    qab, qap, qam = a + b, a + 1.0, a - 1.0
    c, d = 1.0, 1.0 - qab * x / qap
    if abs(d) < FPMIN: d = FPMIN
    d = 1.0 / d
    h = d
    for m in range(1, MAXIT + 1):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 + aa * d
        if abs(d) < FPMIN: d = FPMIN
        c = 1.0 + aa / c
        if abs(c) < FPMIN: c = FPMIN
        d = 1.0 / d
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 + aa * d
        if abs(d) < FPMIN: d = FPMIN
        c = 1.0 + aa / c
        if abs(c) < FPMIN: c = FPMIN
        d = 1.0 / d
        de = d * c
        h *= de
        if abs(de - 1.0) < EPS: break
    return h

def betai(a, b, x):
    if x <= 0.0: return 0.0
    if x >= 1.0: return 1.0
    bt = math.exp(math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b)
                  + a * math.log(x) + b * math.log(1.0 - x))
    if x < (a + 1.0) / (a + b + 2.0):
        return bt * betacf(a, b, x) / a
    return 1.0 - bt * betacf(b, a, 1.0 - x) / b

def t_sf_two(t, df):
    if df <= 0: return 1.0
    return betai(df / 2.0, 0.5, df / (df + t * t))

def f_sf(f, df1, df2):
    if f <= 0: return 1.0
    return betai(df2 / 2.0, df1 / 2.0, df2 / (df2 + df1 * f))

def pearsonr(x, y):
    n = len(x)
    mx, my = sum(x) / n, sum(y) / n
    sxx = sum((v - mx) ** 2 for v in x)
    syy = sum((v - my) ** 2 for v in y)
    r = sum((x[i] - mx) * (y[i] - my) for i in range(n)) / math.sqrt(sxx * syy)
    t = r * math.sqrt((n - 2) / (1 - r * r)) if abs(r) < 1 else float('inf')
    return r, t_sf_two(t, n - 2)

def welch_ttest(a, b):
    na, nb = len(a), len(b)
    ma, mb = sum(a) / na, sum(b) / nb
    va = sum((v - ma) ** 2 for v in a) / (na - 1)
    vb = sum((v - mb) ** 2 for v in b) / (nb - 1)
    se2 = va / na + vb / nb
    t = (ma - mb) / math.sqrt(se2)
    df = se2 ** 2 / ((va / na) ** 2 / (na - 1) + (vb / nb) ** 2 / (nb - 1))
    pool = math.sqrt(((na - 1) * va + (nb - 1) * vb) / (na + nb - 2))
    return dict(t=t, df=df, p=t_sf_two(t, df), mean_a=ma, mean_b=mb, cohens_d=(ma - mb) / pool)

def anova_oneway(groups):
    groups = [g for g in groups if len(g) >= 2]
    k = len(groups)
    N = sum(len(g) for g in groups)
    grand = sum(sum(g) for g in groups) / N
    ssb = sum(len(g) * (sum(g) / len(g) - grand) ** 2 for g in groups)
    ssw = sum(sum((v - sum(g) / len(g)) ** 2 for v in g) for g in groups)
    sst = ssb + ssw
    dfb, dfw = k - 1, N - k
    F = (ssb / dfb) / (ssw / dfw)
    return dict(F=F, df_between=dfb, df_within=dfw, p=f_sf(F, dfb, dfw), eta_squared=ssb / sst)

def median(vals):
    s = sorted(vals)
    n = len(s)
    return s[n // 2] if n % 2 else (s[n // 2 - 1] + s[n // 2]) / 2.0

# ---------- 1. 读取 UCI 干净数据并按客户聚合 ----------
cust = defaultdict(lambda: dict(orders=set(), revenue=0.0, qty=0, last=None,
                                first=None, country=defaultdict(float)))
max_date = None
rows_used = 0
with open(DATA, encoding='utf-8-sig', newline='') as f:
    for row in csv.DictReader(f):
        cid = (row['CustomerID'] or '').strip()
        if not cid:            # 缺失客户 ID 无法归因，客户级分析剔除
            continue
        d = datetime.strptime(row['InvoiceDate'][:10], '%Y-%m-%d').date()
        c = cust[cid]
        c['orders'].add(row['Invoice'])
        rev = float(row['Revenue'])
        c['revenue'] += rev
        c['qty'] += int(row['Quantity'])
        c['country'][row['Country']] += rev
        if c['last'] is None or d > c['last']: c['last'] = d
        if c['first'] is None or d < c['first']: c['first'] = d
        if max_date is None or d > max_date: max_date = d
        rows_used += 1

# ---------- 2. 计算 R / F / M ----------
records = []
for cid, c in cust.items():
    records.append(dict(
        customer_id=cid, first=c['first'],
        R=(max_date - c['last']).days,
        F=len(c['orders']),
        M=c['revenue'],
        qty=c['qty'],
        avg_order_value=c['revenue'] / len(c['orders']),
        country=max(c['country'], key=c['country'].get),
    ))

# ---------- 3. 中位数二分法分层 ----------
medR, medF, medM = median([r['R'] for r in records]), median([r['F'] for r in records]), median([r['M'] for r in records])
NAMES = {
    '111': '重要价值客户', '101': '重要发展客户', '011': '重要保持客户', '001': '重要挽留客户',
    '110': '一般价值客户', '100': '一般发展客户', '010': '一般保持客户', '000': '一般挽留客户',
}
for r in records:
    code = ('1' if r['R'] <= medR else '0') + ('1' if r['F'] >= medF else '0') + ('1' if r['M'] >= medM else '0')
    r['code'] = code
    r['segment'] = NAMES[code]

# ---------- 4. 写出逐客户结果 ----------
with open(OUT_CSV, 'w', encoding='utf-8-sig', newline='') as f:
    w = csv.writer(f)
    w.writerow(['客户ID', 'R_最近购买天数', 'F_购买次数', 'M_消费金额_英镑', '平均客单价', '总件数', '主要国家', '分层代码', '客户分层'])
    for r in sorted(records, key=lambda x: -x['M']):
        w.writerow([r['customer_id'], r['R'], r['F'], round(r['M'], 2), round(r['avg_order_value'], 2),
                    r['qty'], r['country'], r['code'], r['segment']])

# ---------- 5. 分层汇总 ----------
total_M = sum(r['M'] for r in records)
by_seg = defaultdict(list)
for r in records: by_seg[r['segment']].append(r)
seg_summary = []
for name in NAMES.values():
    g = by_seg[name]
    if not g: continue
    segM = sum(r['M'] for r in g)
    seg_summary.append(dict(
        segment=name, code=g[0]['code'], count=len(g),
        count_pct=round(len(g) / len(records) * 100, 1),
        total_M=round(segM, 2),
        revenue_pct=round(segM / total_M * 100, 1),
        avg_M=round(segM / len(g), 2),
        avg_F=round(sum(r['F'] for r in g) / len(g), 2),
        avg_R=round(sum(r['R'] for r in g) / len(g), 1),
        avg_qty=round(sum(r['qty'] for r in g) / len(g), 1),
        repeat_rate=round(sum(1 for r in g if r['F'] >= 2) / len(g) * 100, 1),
    ))
seg_summary.sort(key=lambda x: -x['total_M'])

# ---------- 6. 统计检验 ----------
rs, fs, ms = [r['R'] for r in records], [r['F'] for r in records], [r['M'] for r in records]
corr_RF, corr_RM, corr_FM = pearsonr(rs, fs), pearsonr(rs, ms), pearsonr(fs, ms)
anova = anova_oneway([[r['M'] for r in by_seg[n]] for n in NAMES.values() if by_seg[n]])
high = [r['F'] for r in records if r['code'][0] == '1']
low = [r['F'] for r in records if r['code'][0] == '0']
ttest = welch_ttest(high, low)

sorted_M = sorted(ms, reverse=True)
top20_n = int(len(records) * 0.2)
top20_share = round(sum(sorted_M[:top20_n]) / total_M * 100, 1)

stats = dict(
    meta=dict(
        source='UCI Online Retail II', doi='10.24432/C5CG6D', license='CC BY 4.0',
        customers=len(records), rows=rows_used,
        max_date=str(max_date), min_date=str(min(r['first'] for r in records)),
        medR=medR, medF=medF, medM=round(medM, 2),
        note='R/F/M 用中位数二分；R<=中位数=近期活跃，F/M>=中位数=高频/高额；缺失客户ID行已剔除',
    ),
    overview=dict(total_M=round(total_M, 2),
                  avg_M=round(total_M / len(records), 2),
                  avg_F=round(sum(fs) / len(records), 2),
                  avg_R=round(sum(rs) / len(records), 1),
                  avg_qty=round(sum(r['qty'] for r in records) / len(records), 1),
                  top20_share=top20_share),
    segments=seg_summary,
    tests=dict(
        pearson_R_F=dict(r=round(corr_RF[0], 4), p=corr_RF[1]),
        pearson_R_M=dict(r=round(corr_RM[0], 4), p=corr_RM[1]),
        pearson_F_M=dict(r=round(corr_FM[0], 4), p=corr_FM[1]),
        anova_M_by_segment={k: (float(f"{v:.4g}") if isinstance(v, float) else v) for k, v in anova.items()},
        welch_F_active_vs_inactive={k: (float(f"{v:.4g}") if isinstance(v, float) else v) for k, v in ttest.items()},
    ),
)
with open(OUT_JSON, 'w', encoding='utf-8') as f:
    json.dump(stats, f, ensure_ascii=False, indent=2)

# ---------- 7. 控制台摘要 ----------
print("=== RFM 分层完成（UCI 真实交易数据）===")
print(f"客户数 {len(records)} | 基准日 {max_date} | 中位数 R={medR} F={medF} M=£{medM:.2f}")
print(f"总消费 £{total_M:,.0f} | 前20%客户贡献 {top20_share}%")
print("\n分层汇总:")
for s in seg_summary:
    print(f"  {s['segment']:6s} {s['count']:4d}人({s['count_pct']:5.1f}%) 消费£{s['total_M']:>11,.0f}({s['revenue_pct']:5.1f}%) 人均£{s['avg_M']:>8,.0f} 复购率{s['repeat_rate']:5.1f}%")
print("\n统计检验:")
print(f"  Pearson R-F: r={corr_RF[0]:.3f} p={corr_RF[1]:.4g}")
print(f"  Pearson R-M: r={corr_RM[0]:.3f} p={corr_RM[1]:.4g}")
print(f"  Pearson F-M: r={corr_FM[0]:.3f} p={corr_FM[1]:.4g}")
print(f"  ANOVA(各层M差异): F={anova['F']:.2f} df=({anova['df_between']},{anova['df_within']}) p={anova['p']:.4g} eta²={anova['eta_squared']:.3f}")
print(f"  Welch t(活跃 vs 沉默复购次数): t={ttest['t']:.2f} df={ttest['df']:.1f} p={ttest['p']:.4g} Cohen's d={ttest['cohens_d']:.3f}")
