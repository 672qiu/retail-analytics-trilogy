# -*- coding: utf-8 -*-
"""
项目3：模拟 A/B 测试分析（纯标准库，无需 numpy/scipy）
业务场景：新版首页推荐算法 vs 旧版，对「下单转化率」的影响
数据说明：基于 UCI Online Retail II 真实客户 RFM 分布模拟生成，报告明确标注"模拟数据"
输出：ab_data.csv（实验明细）、ab_stats.json（统计结果）
"""
import csv, json, math, random

from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
RFM_STATS = str(ROOT / "data" / "processed" / "rfm_stats.json")
OUT_CSV = str(ROOT / "data" / "processed" / "ab_data.csv")
OUT_JSON = str(ROOT / "data" / "processed" / "ab_stats.json")

random.seed(20261210)  # 固定种子，可复现

# ---------- 统计基础函数 ----------
def norm_cdf(x):
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))

Z_975 = 1.959963985   # 标准正态 97.5% 分位
Z_80 = 0.841621234    # power=0.8 对应分位

def chi2_sf(x, k):
    """卡方分布上尾概率，Wilson-Hilferty 近似（k>=3 时较准）"""
    if x <= 0: return 1.0
    t = (x / k) ** (1.0 / 3.0)
    z = (t - (1 - 2.0 / (9 * k))) / math.sqrt(2.0 / (9 * k))
    return 1.0 - norm_cdf(z)

def cohens_h(p1, p2):
    return 2 * math.asin(math.sqrt(p1)) - 2 * math.asin(math.sqrt(p2))

def two_prop_ztest(x_c, n_c, x_t, n_t):
    """两比例 z 检验（合并方差），返回 z、双尾 p、两组比例、差值、95%CI、Cohen's h"""
    p_c, p_t = x_c / n_c, x_t / n_t
    diff = p_t - p_c
    p_pool = (x_c + x_t) / (n_c + n_t)
    se_pool = math.sqrt(p_pool * (1 - p_pool) * (1 / n_c + 1 / n_t))
    z = diff / se_pool if se_pool > 0 else 0.0
    pval = 2 * (1 - norm_cdf(abs(z)))
    se_unpool = math.sqrt(p_c * (1 - p_c) / n_c + p_t * (1 - p_t) / n_t)
    ci = (diff - Z_975 * se_unpool, diff + Z_975 * se_unpool)
    return dict(z=z, p=pval, p_c=p_c, p_t=p_t, diff=diff, ci_low=ci[0], ci_high=ci[1],
                h=cohens_h(p_t, p_c), rel_lift=diff / p_c if p_c > 0 else 0)

def power_two_prop(h, n_per_group):
    """给定效应量h和每组样本量，双侧α=0.05的统计功效（正态近似）"""
    shift = abs(h) * math.sqrt(n_per_group / 2.0)
    return norm_cdf(shift - Z_975) + norm_cdf(-shift - Z_975)

def required_n(h, power=0.8):
    """达到指定功效所需每组样本量"""
    return math.ceil(2.0 * (Z_975 + Z_80) ** 2 / (h * h)) if h != 0 else None

def mde(n_per_group, power=0.8):
    """给定样本量与功效可检测的最小效应量 Cohen's h"""
    return (Z_975 + Z_80) / math.sqrt(n_per_group / 2.0)

# ---------- 1. 读取项目2的真实分层占比 ----------
rfm = json.load(open(RFM_STATS, encoding="utf-8"))
seg_share = {s["segment"]: s["count_pct"] / 100.0 for s in rfm["segments"]}

# ---------- 2. 实验设计参数 ----------
# 每层：基线转化率(对照) / 真实提升(实验) —— 体现"新版推荐对高价值用户更有效"的业务假设
DESIGN = {
    "重要价值客户": (0.220, 0.040),
    "重要保持客户": (0.160, 0.030),
    "重要发展客户": (0.150, 0.030),
    "重要挽留客户": (0.100, 0.010),
    "一般价值客户": (0.120, 0.020),
    "一般发展客户": (0.080, 0.010),
    "一般保持客户": (0.070, 0.005),
    "一般挽留客户": (0.040, 0.002),
}
N_TOTAL = 10000  # 分层随机化，每组 5000

# ---------- 3. 生成模拟实验数据（分层随机化） ----------
records, uid = [], 0
layer_meta = {}
for seg, share in seg_share.items():
    n_layer = round(N_TOTAL * share)
    p_c, lift = DESIGN[seg]
    p_t = p_c + lift
    # 层内 1:1 随机分组
    n_half = n_layer // 2
    assign = ["control"] * n_half + ["treatment"] * (n_layer - n_half)
    random.shuffle(assign)
    x_c = x_t = 0
    for g in assign:
        uid += 1
        p = p_c if g == "control" else p_t
        converted = 1 if random.random() < p else 0
        if g == "control": x_c += converted
        else: x_t += converted
        records.append(dict(
            user_id=f"U{uid:05d}", segment=seg, group=g,
            converted=converted, assumed_rate=p,
        ))
    layer_meta[seg] = dict(n_c=n_half, n_t=n_layer - n_half, x_c=x_c, x_t=x_t,
                           p_c_assumed=p_c, p_t_assumed=p_t)

with open(OUT_CSV, "w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f)
    w.writerow(["用户ID", "RFM分层", "实验分组", "是否转化", "模拟设定转化率", "数据说明"])
    for r in records:
        w.writerow([r["user_id"], r["segment"], "对照组" if r["group"] == "control" else "实验组",
                    r["converted"], round(r["assumed_rate"], 4), "模拟数据（基于UCI真实客户RFM分布）"])

# ---------- 4. 整体检验 ----------
x_c = sum(r["converted"] for r in records if r["group"] == "control")
n_c = sum(1 for r in records if r["group"] == "control")
x_t = sum(r["converted"] for r in records if r["group"] == "treatment")
n_t = sum(1 for r in records if r["group"] == "treatment")
overall = two_prop_ztest(x_c, n_c, x_t, n_t)
n_per = (n_c + n_t) / 2
overall["power"] = power_two_prop(overall["h"], n_per)
overall["required_n_per_group"] = required_n(overall["h"])
overall["mde_h"] = mde(n_per)
overall["ci95_pct"] = (overall["ci_low"] * 100, overall["ci_high"] * 100)

# MDE 换算成转化率绝对差（从对照比例出发）
target_h = overall["mde_h"]
base_ang = 2 * math.asin(math.sqrt(overall["p_c"]))
p_mde = math.sin((base_ang + target_h) / 2) ** 2
overall["mde_pp"] = (p_mde - overall["p_c"]) * 100

# ---------- 5. 分层异质性分析 ----------
per_layer = []
for seg, m in layer_meta.items():
    res = two_prop_ztest(m["x_c"], m["n_c"], m["x_t"], m["n_t"])
    res["segment"] = seg
    res["n_c"], res["n_t"] = m["n_c"], m["n_t"]
    res["x_c"], res["x_t"] = m["x_c"], m["x_t"]
    res["lift_pp"] = res["diff"] * 100
    res["ci_pp"] = (res["ci_low"] * 100, res["ci_high"] * 100)
    per_layer.append(res)
per_layer.sort(key=lambda r: -r["lift_pp"])

# Cochran's Q 异质性检验（用各组 diff 的方差倒数加权）
w = [1.0 / (r["ci_high"] - r["ci_low"]) ** 2 * (1.959963985 * 2) ** 2 for r in per_layer]  # =1/var
w = [1.0 / max(((r["ci_high"] - r["ci_low"]) / (2 * Z_975)) ** 2, 1e-12) for r in per_layer]
weighted_mean = sum(w[i] * per_layer[i]["diff"] for i in range(len(per_layer))) / sum(w)
Q = sum(w[i] * (per_layer[i]["diff"] - weighted_mean) ** 2 for i in range(len(per_layer)))
df_q = len(per_layer) - 1
het = dict(Q=Q, df=df_q, p=chi2_sf(Q, df_q))

# ---------- 6. 输出 ----------
stats = dict(
    meta=dict(
        experiment="新版首页推荐算法对下单转化率的影响",
        data_note="模拟数据：基于 UCI Online Retail II 真实客户 RFM 分布生成，非真实线上实验",
        seed=20261210, n_total=N_TOTAL, n_control=n_c, n_treatment=n_t,
        alpha=0.05, design=DESIGN,
    ),
    overall=overall,
    per_layer=per_layer,
    heterogeneity=het,
)
with open(OUT_JSON, "w", encoding="utf-8") as f:
    json.dump(stats, f, ensure_ascii=False, indent=2, default=float)

# ---------- 7. 控制台摘要 ----------
print("=== A/B 实验统计结果（模拟数据）===")
print(f"样本: 对照 {n_c} / 实验 {n_t}，转化 对照 {x_c} / 实验 {x_t}")
print(f"转化率: 对照 {overall['p_c']*100:.2f}% vs 实验 {overall['p_t']*100:.2f}%")
print(f"绝对提升 {overall['diff']*100:.2f}pp，相对提升 {overall['rel_lift']*100:.1f}%")
print(f"z = {overall['z']:.3f}, p = {overall['p']:.6f}")
print(f"95%CI: [{overall['ci_low']*100:.2f}pp, {overall['ci_high']*100:.2f}pp]")
print(f"Cohen's h = {overall['h']:.4f}, 事后功效 = {overall['power']*100:.1f}%")
print(f"所需样本/组 = {overall['required_n_per_group']}（实际 {n_per:.0f}），MDE = {overall['mde_pp']:.2f}pp")
print(f"\n分层异质性: Q({df_q}) = {Q:.2f}, p = {het['p']:.4f}")
print("\n分层效果（按提升排序）:")
for r in per_layer:
    sig = "✓显著" if r["p"] < 0.05 else "—不显著"
    print(f"  {r['segment']:6s}: {r['p_c']*100:5.1f}%→{r['p_t']*100:5.1f}% 提升{r['lift_pp']:5.2f}pp [{r['ci_pp'][0]:5.2f},{r['ci_pp'][1]:5.2f}] p={r['p']:.4f} {sig}")
