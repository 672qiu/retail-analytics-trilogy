# -*- coding: utf-8 -*-
"""生成三个自包含 HTML 分析报告（内联 SVG，零 CDN）。

读取 data/processed/ 下的统计结果，输出到 outputs/。
运行：python src/build_reports.py
"""
import json, math, csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
P = ROOT / "data" / "processed"
OUT = ROOT / "outputs"
OUT.mkdir(exist_ok=True)

CSS = """
:root{
  --paper:#FFFFFF; --ink:#161616; --muted:#333333; --faint:#555555;
  --line:#9FB3D4; --hair:#C9D6E8; --heavy:#1A305A;
  --blue:#264785; --blue-mid:#4A73A8; --blue-soft:#8FAFD4; --blue-faint:#DDE8F5;
  --accent:#B00000; --accent-soft:#FBEDED; --accent-line:#D48C8C;
  --good:#1A5C3B; --good-soft:#DCEDE3;
  --fs-hero:26px; --fs-num:22px; --fs-h2:18px; --fs-body:14px; --fs-min:12px;
  --font-display:"Times New Roman",Georgia,"Songti SC",serif;
  --font-body:"PingFang SC","Microsoft YaHei","Helvetica Neue",Arial,sans-serif;
}
*{box-sizing:border-box;margin:0;padding:0}
body{font-family:var(--font-body);font-size:var(--fs-body);line-height:1.6;color:var(--ink);background:var(--paper)}
.serif{font-family:var(--font-display)}
.wrap{max-width:1080px;margin:0 auto;padding:26px 34px 44px}
.masthead{border-top:3px solid var(--heavy);border-bottom:1px solid var(--heavy);
  padding:10px 0 9px;margin-bottom:22px;display:flex;justify-content:space-between;align-items:baseline;gap:16px;flex-wrap:wrap}
.masthead .brand{font-size:var(--fs-min);font-weight:700;color:var(--heavy)}
.masthead .issue{font-size:var(--fs-min);color:var(--muted);margin-top:3px}
.masthead .folio{font-family:var(--font-display);font-size:var(--fs-min);color:var(--heavy);font-weight:700}
.cover{margin-bottom:22px}
.kicker{font-size:var(--fs-min);font-weight:700;color:var(--accent);margin-bottom:9px}
.cover h1{font-family:var(--font-display);font-size:var(--fs-hero);line-height:1.38;font-weight:700;margin-bottom:12px}
.deck{font-size:var(--fs-body);color:var(--muted);max-width:900px;line-height:1.85}
.tags{margin-top:15px;display:flex;gap:8px;flex-wrap:wrap}
.tag{font-size:var(--fs-min);color:var(--muted);border:1px solid var(--line);padding:4px 11px;background:#fff}
.tag.solid{background:var(--heavy);color:#fff;border-color:var(--heavy)}
.tag.mock{background:var(--accent-soft);color:var(--accent);border-color:var(--accent-line)}
.statbar{display:grid;grid-template-columns:repeat(4,1fr);border-top:2px solid var(--heavy);
  border-bottom:2px solid var(--heavy);border-left:1px solid var(--line);margin:18px 0 30px;background:#EDF2FA}
.stat{padding:14px 18px;border-right:1px solid var(--line)}
.stat:last-child{border-right:none}
.stat .v{font-family:var(--font-display);font-size:var(--fs-num);font-weight:700;line-height:1.2;color:var(--heavy)}
.stat .v.pos{color:var(--good)} .stat .v.neg{color:var(--accent)}
.stat .k{font-size:var(--fs-body);font-weight:700;margin-top:5px}
.stat .sub{font-size:var(--fs-min);color:var(--muted);margin-top:3px}
section{margin-bottom:28px}
.sec-head{display:flex;align-items:baseline;gap:12px;border-bottom:2px solid var(--heavy);padding-bottom:9px;margin-bottom:16px}
.sec-no{font-family:var(--font-display);font-size:var(--fs-h2);color:var(--heavy);font-weight:700}
.sec-title{font-size:var(--fs-h2);font-weight:700;line-height:1.35}
.sec-sub{font-size:var(--fs-min);color:var(--muted);margin-left:auto;text-align:right}
.panel{border-top:1px solid var(--line);padding:15px 0 18px;margin-bottom:14px}
.panel h4{font-size:var(--fs-body);font-weight:700;color:var(--heavy);margin-bottom:6px;line-height:1.5}
.panel .cap{font-size:var(--fs-min);color:var(--muted);margin-bottom:12px;line-height:1.7}
.grid2{display:grid;grid-template-columns:1.35fr 1fr;gap:30px}
.grid2e{display:grid;grid-template-columns:1fr 1fr;gap:30px}
svg.chart{width:100%;height:auto;display:block;overflow:visible}
.ax{font-size:var(--fs-min);fill:var(--muted)} .ax.t{font-size:var(--fs-min);fill:var(--ink);font-weight:700}
.lbl{font-size:var(--fs-min);fill:var(--ink)} .val{font-size:var(--fs-min);fill:var(--muted)}
.note{font-size:var(--fs-min);fill:var(--muted)}
.hot{font-size:var(--fs-min);fill:var(--accent);font-weight:700}
.bignum{font-family:var(--font-display);font-size:var(--fs-num);font-weight:700;fill:var(--heavy)}
.gridline{stroke:var(--hair)} .zeroline{stroke:var(--accent);stroke-width:1.2;stroke-dasharray:4 3}
.insight{border-left:3px solid var(--heavy);background:#E8EFF9;padding:13px 17px;margin-top:15px;font-size:var(--fs-body);line-height:1.8}
.insight b{color:var(--heavy)}
.insight.cool{border-left-color:var(--blue);background:var(--blue-faint)}
.insight.cool b{color:var(--blue)}
table{width:100%;border-collapse:collapse;font-size:var(--fs-body);border:1px solid var(--line)}
th{text-align:left;padding:10px 13px;background:var(--heavy);color:#FFFFFF;font-weight:700;font-size:var(--fs-min);
   white-space:nowrap;border-right:1px solid rgba(255,255,255,.26)}
th:last-child{border-right:none}
td{padding:10px 13px;border-bottom:1px solid var(--line);border-right:1px solid var(--hair);line-height:1.6}
td:last-child{border-right:none}
tbody tr:nth-child(even){background:#EDF2FA}
tbody tr:last-child td{border-bottom:2px solid var(--heavy)}
td.r,th.r{text-align:right;font-variant-numeric:tabular-nums}
.neg{color:var(--accent);font-weight:700}.pos{color:var(--good);font-weight:700}
.dot{display:inline-block;width:7px;height:7px;border-radius:50%;margin-right:7px;vertical-align:middle}
.foot{border-top:2px solid var(--heavy);margin-top:30px;padding-top:13px;font-size:var(--fs-min);color:var(--muted);line-height:1.9}
.foot b{color:var(--ink)}
.seg-grid{display:grid;grid-template-columns:repeat(2,1fr);gap:6px 30px}
.seg{border-top:1px solid var(--line);border-bottom:1px solid var(--line);padding:13px 0}
.seg .nm{font-size:var(--fs-body);font-weight:700}
.seg .row{display:flex;justify-content:space-between;font-size:var(--fs-min);color:var(--muted);margin-top:4px}
.seg .kv{display:flex;gap:18px;border-top:1px solid var(--hair);padding-top:9px;margin-top:9px}
.seg .kv div{display:flex;flex-direction:column}
.seg .kv b{font-family:var(--font-display);font-size:var(--fs-h2);color:var(--heavy)}
.seg .kv small{font-size:var(--fs-min);color:var(--muted)}
.seg .act{font-size:var(--fs-min);color:var(--muted);margin-top:8px;line-height:1.7}
.seg .act b{color:var(--heavy)}
@media(max-width:860px){.statbar,.seg-grid{grid-template-columns:repeat(2,1fr)}.grid2,.grid2e{grid-template-columns:1fr}}
"""


def masthead(no, total, label):
    return f"""<div class="masthead">
  <div><div class="brand">数据分析作品集 · DATA ANALYSIS PORTFOLIO</div><div class="issue">{label}</div></div>
  <div class="folio">作品 {no:02d} / {total:02d}</div>
</div>"""


def statbar(items):
    cells = ""
    for v, k, sub, tone in items:
        cls = f" {tone}" if tone else ""
        cells += f'<div class="stat"><div class="v{cls}">{v}</div><div class="k">{k}</div><div class="sub">{sub}</div></div>'
    return f'<div class="statbar">{cells}</div>'


def sec(no, title, sub=""):
    s = f'<div class="sec-sub">{sub}</div>' if sub else ""
    return f'<section><div class="sec-head"><span class="sec-no">{no:02d} /</span><span class="sec-title">{title}</span>{s}</div>'


def foot(lines):
    return '<div class="foot">' + "<br>".join(lines) + '</div>'


def money(v):
    return f"£{v:,.0f}"


def wrap(title, body):
    return ("<!DOCTYPE html>\n<html lang=\"zh-CN\"><head><meta charset=\"UTF-8\">"
            '<meta name="viewport" content="width=device-width,initial-scale=1">'
            f"<title>{title}</title><style>" + CSS + "</style></head><body><div class=\"wrap\">"
            + body + "</div></body></html>")


# ==================== 项目 1：电商经营分析 ====================
def project1():
    s = json.load(open(P / "dashboard_stats.json", encoding="utf-8"))
    O, C, A, M = s["overview"], s["cancel"], s["abc"], s["meta"]
    months = s["monthly"]

    maxrev = max(m["revenue"] for m in months)
    ml = ['<svg class="chart" viewBox="0 0 620 240" role="img" aria-label="25个月销售额趋势">']
    for pct in (0, .5, 1.0):
        y = 190 - 150 * pct
        ml.append(f'<line class="gridline" x1="58" y1="{y:.0f}" x2="558" y2="{y:.0f}"/>')
        ml.append(f'<text class="note" x="50" y="{y+4:.0f}" text-anchor="end">{pct*maxrev/1e6:.1f}M</text>')
    pts = " ".join(f"{58+500*i/(len(months)-1):.1f},{190-150*m['revenue']/maxrev:.1f}"
                   for i, m in enumerate(months))
    ml.append(f'<polyline points="{pts}" fill="none" stroke="#264785" stroke-width="2.4"/>')
    pi = max(range(len(months)), key=lambda i: months[i]["revenue"])
    px = 58 + 500 * pi / (len(months) - 1)
    py = 190 - 150 * months[pi]["revenue"] / maxrev
    ml.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="5" fill="#B00000"/>')
    ml.append(f'<text class="hot" x="{px-9:.1f}" y="{py-9:.1f}" text-anchor="end">{months[pi]["month"]} {money(months[pi]["revenue"])}</text>')
    for i, m in enumerate(months):
        if m["month"].endswith("-06") or m["month"].endswith("-12"):
            x = 58 + 500 * i / (len(months) - 1)
            ml.append(f'<text class="note" x="{x:.0f}" y="210" text-anchor="middle">{m["month"]}</text>')
    ml.append('<text class="note" x="308" y="232" text-anchor="middle">横轴：月份　纵轴：有效销售额（GBP）</text></svg>')
    trend = "".join(ml)

    ac = ['<svg class="chart" viewBox="0 0 620 260" role="img" aria-label="商品ABC累计贡献曲线">']
    for pct in (0, 50, 100):
        y = 210 - 170 * pct / 100
        ac.append(f'<line class="gridline" x1="58" y1="{y:.0f}" x2="558" y2="{y:.0f}"/>')
        ac.append(f'<text class="note" x="50" y="{y+4:.0f}" text-anchor="end">{pct}%</text>')
    for pct in (0, 25, 50, 75, 100):
        x = 58 + 500 * pct / 100
        ac.append(f'<text class="note" x="{x:.0f}" y="228" text-anchor="middle">{pct}%</text>')
    curve = " ".join(f"{58+500*p['rank_pct']/100:.1f},{210-170*p['cum_pct']/100:.1f}" for p in A["curve"])
    ac.append('<polyline points="58,210 558,40" fill="none" stroke="#D6DCE5" stroke-dasharray="4 4"/>')
    ac.append(f'<polyline points="{curve}" fill="none" stroke="#264785" stroke-width="2.4"/>')
    x80 = 58 + 500 * A["sku_for_80pct_share"] / 100
    y80 = 210 - 170 * .8
    ac.append(f'<line class="zeroline" x1="{x80:.0f}" y1="{y80:.0f}" x2="{x80:.0f}" y2="210"/>')
    ac.append(f'<circle cx="{x80:.0f}" cy="{y80:.0f}" r="5" fill="#B00000"/>')
    ac.append(f'<text class="hot" x="{x80-8:.0f}" y="{y80-8:.0f}" text-anchor="end">{A["sku_for_80pct_share"]}% SKU 贡献 80%</text>')
    ac.append('<text class="note" x="308" y="250" text-anchor="middle">横轴：SKU 累计占比（按销售额降序）　纵轴：销售额累计占比</text></svg>')
    abcsvg = "".join(ac)

    top_c = C["by_country"][0]
    cb = ['<svg class="chart" viewBox="0 0 620 230" role="img" aria-label="取消订单国家分布">']
    for i, c in enumerate(C["by_country"]):
        y = 18 + i * 27
        w = 360 * c["share"] / top_c["share"]
        nm = c["country"]
        cb.append(f'<text class="lbl" x="112" y="{y+13}" text-anchor="end">{nm}</text>')
        cb.append(f'<rect x="120" y="{y}" width="{w:.1f}" height="15" fill="{"#B00000" if i==0 else "#4A73A8"}"/>')
        cb.append(f'<text class="{"hot" if i==0 else "val"}" x="{120+w+6:.0f}" y="{y+13}">{c["share"]}%</text>')
    cb.append(f'<text class="note" x="308" y="226" text-anchor="middle">按取消金额占比降序 · 合计 {len(C["by_country"])} 个主要国家</text></svg>')
    csvg = "".join(cb)

    top10 = "".join(
        f'<tr><td>{i+1}. {s["desc"] if s["desc"] else s["code"]}</td>'
        f'<td class="r">{money(s["revenue"])}</td><td class="r">{s["share"]}%</td></tr>'
        for i, s in enumerate(A["top10"]))
    ctop = "".join(
        f'<tr><td>{s["code"]} {s["desc"]}</td><td class="r">{money(s["amount"])}</td>'
        f'<td class="r">{s["qty"]:,}</td><td class="r">{s["share"]}%</td></tr>'
        for s in C["by_sku"][:6])
    offset_rows = "".join(
        f'<tr><td>{x["code"]} {x["desc"]}</td><td class="r">{money(x["cancel_amount"])}</td>'
        f'<td class="r">{money(x["positive_revenue"])}</td><td class="r">{x["offset_ratio"]}%</td></tr>'
        for x in C["offset_items"])

    body = masthead(1, 3, "真实交易数据 · UCI Online Retail II · 2009—2011") + f"""
<div class="cover">
  <div class="kicker">经营分析 · 增长质量</div>
  <h1>25 个月销售额 {money(O["total_revenue"])}，<br>八成来自 {A["sku_for_80pct_share"]}% 的商品</h1>
  <p class="deck">数据为英国一家注册电商 2009-12 至 2011-12 的真实交易记录，清洗后有效交易 {M["clean_rows"]:,} 行、{O["orders"]:,} 笔订单。销售额在 {O["peak_month"]} 达到 {money(O["peak_revenue"])} 的峰值，商品销售高度集中：{A["sku_for_80pct"]:,} 个商品（占 {A["sku_for_80pct_share"]}%）贡献了 80% 销售额。另有 {C["invoices"]:,} 笔取消订单，涉及金额 {money(C["amount"])}。</p>
  <div class="tags"><span class="tag solid">真实交易数据 · DOI 可查</span><span class="tag">{M["clean_rows"]:,} 条明细</span><span class="tag">{O["countries"]} 个国家</span><span class="tag">CC BY 4.0</span></div>
</div>
{statbar([
  (money(O["total_revenue"]),"有效销售额","剔除取消单与服务项",""),
  (money(O["aov"]),"客单价","GMV ÷ 订单量",""),
  (f"{A['sku_for_80pct_share']}%","SKU 贡献 80% GMV",f"{A['sku_for_80pct']:,} / {A['total_sku']:,} 个商品",""),
  (money(C["amount"]),"取消订单金额",f"占毛额 {C['share_of_gross']}%","neg"),
])}
{sec(1,"销售集中在少数月份","25 个月销售趋势")}
<div class="panel">
  <h4>{O["peak_month"]} 单月 {money(O["peak_revenue"])}，为月均水平的 {O["peak_revenue"]/O["avg_monthly"]:.1f} 倍</h4>
  <div class="cap">有效销售额按月汇总；纵轴自 0 起。</div>
  {trend}
  <div class="insight">峰值集中在每年 11 月，与礼品类商品的节日备货一致。9—10 月是库存与营销准备的窗口；淡季获客成本应受控，预算转向复购运营。</div>
</div>
</section>
{sec(2,"商品端同现二八分布","商品 ABC 分析")}
<div class="grid2">
  <div class="panel">
    <h4>{A["sku_for_80pct_share"]}% 的商品贡献 80% 销售额</h4>
    <div class="cap">蓝线为实际累计曲线，灰虚线为均匀分布参照。</div>
    {abcsvg}
  </div>
  <div class="panel">
    <h4>销售额 Top 10 商品</h4>
    <div class="cap">按单品累计销售额排序 · 单位 GBP</div>
    <table><thead><tr><th>商品</th><th class="r">销售额</th><th class="r">占比</th></tr></thead><tbody>
      {top10}
    </tbody></table>
  </div>
</div>
<div class="insight cool">前 {A["sku_for_50pct_share"]}% 的 SKU（{A["sku_for_50pct"]:,} 个）贡献一半营收，应列为重点保供对象，优先保障库存与曝光。长尾商品适合清仓或捆绑处理，不值得平均投入运营资源。</div>
</section>
{sec(3,"取消订单的账面金额与冲销核对","取消订单诊断")}
<div class="panel">
  <h4>{C["rows"]:,} 行取消记录、{C["invoices"]:,} 笔订单，账面金额 {money(C["amount"])}</h4>
  <div class="cap">Invoice 以 C 开头的记录为取消单；金额按绝对值统计，占毛额 {C["share_of_gross"]}%。</div>
  {csvg}
  <div class="insight">账面取消金额中 <b>{C["top1_country_share"]}%</b> 来自英国本土。平均每笔取消订单金额 {money(C["avg_per_invoice"])}，高于整体客单价，取消以大额订单为主。下文对大额取消做等额冲销核对，账面金额不等于真实流失。</div>
</div>
<div class="panel" style="overflow-x:auto">
  <h4>取消金额最集中的商品</h4>
  <div class="cap">取消金额 Top 6 · 件数按绝对值统计</div>
  <table><thead><tr><th>商品</th><th class="r">取消金额</th><th class="r">取消件数</th><th class="r">占取消额</th></tr></thead><tbody>
    {ctop}
  </tbody></table>
</div>
<div class="panel" style="overflow-x:auto">
  <h4>大额取消中的等额冲销</h4>
  <div class="cap">取消金额排名靠前的商品中，若存在金额接近的正向销售记录，属于账面冲销（如订单录入更正），不计作真实营收流失。</div>
  <table><thead><tr><th>商品</th><th class="r">取消金额</th><th class="r">对应正向销售额</th><th class="r">冲销比例</th></tr></thead><tbody>
    {offset_rows}
  </tbody></table>
  <div class="insight cool">取消金额 Top {len(C["offset_items"])} 的 SKU 均有等额正向销售记录，合计 {money(C["offset_amount_top"])}，占账面取消额 {C["offset_amount_top"]/C["amount"]*100:.1f}%，属账面冲销而非真实流失。账面金额扣除这部分后约 {money(C["net_loss_estimate"])}；该值仅剔除头部冲销项，是净流失的上界估计。交易数据不含取消原因字段，真实流失需业务系统核实。</div>
</div>
</section>
""" + foot([
    "数据源：UCI Machine Learning Repository — Online Retail II（Chen, D., 2012），DOI 10.24432/C5CG6D，许可 CC BY 4.0；原始为英国注册电商 2009-12 至 2011-12 的真实交易记录。",
    "口径：有效交易 = 剔除取消订单（Invoice 以 C 开头）、价格≤0、非商品服务项后的 {:,} 行；Revenue = Quantity × Price，币种沿用原数据英镑（GBP）。清洗留痕见 data/uci_clean_report.json。".format(M["clean_rows"]),
    "计算：src/dashboard_analysis.py；报告生成：src/build_reports.py。全部可由仓库原始数据复现。",
])
    return wrap("电商经营分析 · 数据分析作品 01", body)


# ==================== 项目 2：RFM ====================
def project2():
    s = json.load(open(P / "rfm_stats.json", encoding="utf-8"))
    M, O, T, SEGS = s["meta"], s["overview"], s["tests"], s["segments"]
    LADDER = ["#16294D", "#264785", "#4A73A8", "#6D90BC", "#94AED0", "#BACBE1", "#D6E1EF", "#E9F0F8"]
    order = ["重要价值客户", "重要保持客户", "重要挽留客户", "重要发展客户",
             "一般价值客户", "一般挽留客户", "一般保持客户", "一般发展客户"]
    colmap = {n: LADDER[i] for i, n in enumerate(order)}
    strat = {
        "重要价值客户": "VIP 权益 + 新品优先体验，防流失", "重要保持客户": "召回券 + 个性化推荐，激活复购",
        "重要挽留客户": "大额唤醒礼包 + 流失原因调研", "重要发展客户": "推荐高客单品，提升购买频次",
        "一般价值客户": "交叉销售 + 会员升级引导", "一般挽留客户": "低成本触达，控制营销投入",
        "一般保持客户": "低频触达即可", "一般发展客户": "新客培育 + 首单复购激励",
    }
    rows = list(csv.DictReader(open(P / "rfm_result.csv", encoding="utf-8-sig")))

    by_name = {x["segment"]: x for x in SEGS}
    top2 = sorted(SEGS, key=lambda x: -x["revenue_pct"])[:2]
    top2_cnt = sum(x["count_pct"] for x in top2)
    top2_rev = sum(x["revenue_pct"] for x in top2)

    W, top, bh, gap = 620, 44, 14, 30
    bar_parts = [f'<svg class="chart" viewBox="0 0 {W} 400" role="img" aria-label="各分层客户数与消费贡献">']
    for pct in (0, 10, 20, 30, 40, 50, 60, 80):
        x = 118 + 400 * pct / 80
        bar_parts.append(f'<line class="gridline" x1="{x:.0f}" y1="30" x2="{x:.0f}" y2="352"/>')
        bar_parts.append(f'<text class="note" x="{x:.0f}" y="22" text-anchor="middle">{pct}%</text>')
    for i, seg in enumerate(sorted(SEGS, key=lambda x: -x["revenue_pct"])):
        y = top + i * (bh + gap); c = colmap[seg["segment"]]
        n = seg["segment"]
        bar_parts.append(f'<text class="lbl" x="110" y="{y+11}" text-anchor="end">{n}</text>')
        wc = 400 * seg["count_pct"] / 80; wr = 400 * seg["revenue_pct"] / 80
        bar_parts.append(f'<rect x="118" y="{y}" width="{wc:.1f}" height="7" fill="{c}" opacity=".45"/>')
        bar_parts.append(f'<text class="val" x="{118+wc+5:.0f}" y="{y+7}">{seg["count_pct"]}%</text>')
        bar_parts.append(f'<rect x="118" y="{y+9}" width="{wr:.1f}" height="7" fill="{c}"/>')
        bar_parts.append(f'<text class="lbl" x="{118+wr+5:.0f}" y="{y+17}" font-weight="700">{seg["revenue_pct"]}%</text>')
    bar_parts.append('<text class="note" x="118" y="382">浅色 = 客户数占比　实色 = 消费金额占比</text></svg>')
    barsvg = "".join(bar_parts)

    sc = ['<svg class="chart" viewBox="0 0 620 360" role="img" aria-label="客户RF分布散点">']
    rmax = max(int(float(r["R_最近购买天数"])) for r in rows)
    fmax = max(int(r["F_购买次数"]) for r in rows)
    raxis = math.ceil(rmax / 100) * 100
    faxis = min(math.ceil(fmax / 10) * 10, 100)
    for k in range(7):
        x = 58 + 500 * k / 6
        sc.append(f'<line class="gridline" x1="{x:.0f}" y1="24" x2="{x:.0f}" y2="302"/>')
        sc.append(f'<text class="note" x="{x:.0f}" y="318" text-anchor="middle">{k*raxis/6:.0f}</text>')
    for k in range(6):
        y = 302 - 278 * k / 5
        sc.append(f'<line class="gridline" x1="58" y1="{y:.0f}" x2="558" y2="{y:.0f}"/>')
        sc.append(f'<text class="note" x="50" y="{y+4:.0f}" text-anchor="end">{k*faxis/5:.0f}</text>')
    xm = 58 + 500 * M["medR"] / raxis; ym = 302 - 278 * M["medF"] / faxis
    sc.append(f'<line class="zeroline" x1="{xm:.0f}" y1="24" x2="{xm:.0f}" y2="302"/>')
    sc.append(f'<line class="zeroline" x1="58" y1="{ym:.0f}" x2="558" y2="{ym:.0f}"/>')
    sc.append(f'<text class="note" x="{xm+4:.0f}" y="36">R 中位数 {M["medR"]} 天</text>')
    for r in rows:
        x = 58 + 500 * min(float(r["R_最近购买天数"]), raxis) / raxis
        y = 302 - 278 * min(int(r["F_购买次数"]), faxis) / faxis
        sc.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="2.0" fill="{colmap[r["客户分层"]]}" opacity=".6"/>')
    sc.append(f'<text class="note" x="308" y="346" text-anchor="middle">横轴 R · 距最近购买天数（越靠左越活跃）　纵轴 F · 购买次数（上限 {faxis:.0f}）</text></svg>')
    scsvg = "".join(sc)

    vals = sorted([float(r["M_消费金额_英镑"]) for r in rows], reverse=True); total = sum(vals)
    pts = []
    for i, v in enumerate(vals):
        cum = sum(vals[:i+1]); x = 58 + 500 * (i+1) / len(vals); y = 302 - 278 * cum / total
        pts.append(f"{x:.1f},{y:.1f}")
    x20 = 58 + 500 * .2; y20 = 302 - 278 * sum(vals[:int(len(vals)*.2)]) / total
    pareto = f'''<svg class="chart" viewBox="0 0 620 350" role="img" aria-label="帕累托累计贡献曲线">
    <line class="gridline" x1="58" y1="302" x2="558" y2="302"/><line class="gridline" x1="58" y1="163" x2="558" y2="163"/><line class="gridline" x1="58" y1="24" x2="558" y2="24"/>
    <text class="note" x="50" y="306" text-anchor="end">0</text><text class="note" x="50" y="167" text-anchor="end">50%</text><text class="note" x="50" y="28" text-anchor="end">100%</text>
    <polyline points="58,302 558,24" fill="none" stroke="#D6DCE5" stroke-dasharray="4 4"/>
    <polyline points="{" ".join(pts)}" fill="none" stroke="#264785" stroke-width="2.4"/>
    <line class="zeroline" x1="{x20:.0f}" y1="{y20:.0f}" x2="{x20:.0f}" y2="302"/><circle cx="{x20:.0f}" cy="{y20:.0f}" r="5" fill="#B00000"/>
    <text class="hot" x="{x20+8:.0f}" y="{y20-8:.0f}">前 20% 客户贡献 {O["top20_share"]}%</text>
    <text class="note" x="308" y="338" text-anchor="middle">横轴：客户累计占比（按消费降序）　纵轴：消费累计占比</text></svg>'''

    segcards = ""
    for n in order:
        seg = next(x for x in SEGS if x["segment"] == n)
        segcards += f'''<div class="seg" style="border-top-color:{colmap[n]}">
          <div class="nm"><span class="dot" style="background:{colmap[n]}"></span>{n}</div>
          <div class="row"><span>{seg["count"]:,} 人 · 占 {seg["count_pct"]}%</span><span>贡献 {seg["revenue_pct"]}%</span></div>
          <div class="kv"><div><b>£{seg["avg_M"]:,.0f}</b><small>人均消费</small></div><div><b>{seg["avg_F"]}</b><small>平均频次</small></div>
          <div><b>{seg["avg_R"]:.0f}</b><small>平均 R 天</small></div><div><b>{seg["avg_qty"]}</b><small>人均件数</small></div></div>
          <div class="act">运营方向　{strat[n]}</div></div>'''

    tbl = "".join(f'''<tr><td><span class="dot" style="background:{colmap[s["segment"]]}"></span>{s["segment"]}</td>
      <td>{s["count"]:,}</td><td class="r">{s["count_pct"]}%</td><td class="r">£{s["total_M"]:,.0f}</td>
      <td class="r">{s["revenue_pct"]}%</td><td class="r">£{s["avg_M"]:,.0f}</td><td class="r">{s["avg_F"]}</td>
      <td class="r">{s["repeat_rate"]}%</td><td class="r">{s["avg_qty"]}</td></tr>'''
      for s in sorted(SEGS, key=lambda x: -x["revenue_pct"]))

    pfmt = lambda p: f"{p:.2e}" if p < .001 else f"{p:.4f}"
    eta = T["anova_M_by_segment"]["eta_squared"]
    body = masthead(2, 3, "真实交易数据 · RFM 用户分层与复购行为 · {:,} 位客户".format(M["customers"])) + f"""
<div class="cover">
  <div class="kicker">用户分层 · 统计验证</div>
  <h1>前 20% 的客户，<br>贡献了 {O["top20_share"]}% 的消费</h1>
  <p class="deck">对 {M["customers"]:,} 位有身份标识的客户按 R（最近购买）、F（购买频次）、M（消费金额）分成八类。{top2[0]["segment"]}与{top2[1]["segment"]}两类只占 {top2_cnt:.1f}% 的人数，贡献 {top2_rev:.1f}% 的销售额。Pearson 相关、单因素 ANOVA 与 Welch t 检验在 α=0.05 水平均显著。</p>
  <div class="tags"><span class="tag solid">真实交易数据 · DOI 可查</span><span class="tag">{M["customers"]:,} 位客户</span><span class="tag">中位数二分法</span><span class="tag">ANOVA + Welch t 检验</span></div>
</div>
{statbar([(f"{M['customers']:,}","分析客户数","有 CustomerID 的真实客户",""),
  (money(O["total_M"]),"总消费金额","缺失ID行已剔除",""),
  (f"{O['top20_share']}%","前20%客户贡献","消费集中度","pos"),
  (f"η²={eta:.3f}","分层解释力","ANOVA p&lt;0.001","")])}
<div class="insight">原始数据中 234,451 行（22.6%）缺失客户 ID，客户级分析将其剔除；取消订单在清洗层单独拆出，不计入消费金额。上述口径直接影响后续所有客户级指标。</div>
{sec(1,"R / F / M 的定义","分层口径")}
<div class="panel"><div class="grid2e" style="gap:30px">
  <div><h4>R · 最近购买</h4><div class="cap">距基准日 {M["max_date"]} 的天数，越小越活跃。中位数 {M["medR"]} 天，≤中位数记为高。</div>
  <h4>F · 购买频次</h4><div class="cap">按 Invoice 去重的购买次数，不是明细行数。中位数 {M["medF"]} 次。</div></div>
  <div><h4>M · 消费金额</h4><div class="cap">客户累计有效消费额（GBP）。中位数 £{M["medM"]:,.2f}。</div>
  <h4>分层规则</h4><div class="cap">三个维度各按中位数切高/低，组合成 2×2×2 = 8 类。三位代码依次是 R/F/M，1=高、0=低。</div></div>
</div></div>
</section>
{sec(2,f"{top2_cnt:.1f}% 的客户贡献 {top2_rev:.1f}% 的消费","分层价值分布")}
<div class="panel">
  <h4>「{top2[0]["segment"]} + {top2[1]["segment"]}」人数不到四成，消费占比接近八成</h4>
  <div class="cap">每个分层的客户数占比与消费金额占比对照。</div>
  {barsvg}
  <div class="insight">「{top2[0]["segment"]}」{top2[0]["count"]:,} 人贡献 <b>{top2[0]["revenue_pct"]}%</b> 消费，应优先维护；「一般挽留客户」{by_name.get("一般挽留客户",{}).get("count",0):,} 人（{by_name.get("一般挽留客户",{}).get("count_pct",0)}%）仅贡献 {by_name.get("一般挽留客户",{}).get("revenue_pct",0)}%，适合低成本触达。</div>
</div>
</section>
{sec(3,"客户价值与活跃度、频次显著相关","分布与二八效应")}
<div class="grid2e">
  <div class="panel"><h4>活跃客户集中在图表左侧：R 越小，购买越频繁</h4><div class="cap">{M["customers"]:,} 位客户在 R–F 平面的分布，颜色为八大分层。</div>{scsvg}</div>
  <div class="panel"><h4>前 20% 客户拿走 {O["top20_share"]}% GMV</h4><div class="cap">蓝线为实际累计曲线，灰虚线为均匀分布参照。</div>{pareto}</div>
</div>
</section>
{sec(4,"三类统计检验均显著","统计验证")}
<div class="panel">
  <h4>各分层的消费金额差异显著（F={T["anova_M_by_segment"]["F"]}，p&lt;0.001）</h4>
  <div class="cap">检验统计量由 Python 标准库从头实现（含正态与 F 分布），见 src/rfm_analysis.py。</div>
  <table><thead><tr><th>检验</th><th>统计量</th><th>p 值</th><th>结论</th></tr></thead><tbody>
  <tr><td>Pearson · R 与 F</td><td>r = {T["pearson_R_F"]["r"]}</td><td>{pfmt(T["pearson_R_F"]["p"])}</td><td>越近期购买，频次越高</td></tr>
  <tr><td>Pearson · R 与 M</td><td>r = {T["pearson_R_M"]["r"]}</td><td>{pfmt(T["pearson_R_M"]["p"])}</td><td>越近期购买，消费越高</td></tr>
  <tr><td>Pearson · F 与 M</td><td>r = {T["pearson_F_M"]["r"]}</td><td>{pfmt(T["pearson_F_M"]["p"])}</td><td>频次与金额正相关</td></tr>
  <tr><td>单因素 ANOVA</td><td>F({T["anova_M_by_segment"]["df_between"]},{T["anova_M_by_segment"]["df_within"]}) = {T["anova_M_by_segment"]["F"]}</td><td>{pfmt(T["anova_M_by_segment"]["p"])}</td><td>η²={eta:.3f}，解释 {eta*100:.1f}% 差异</td></tr>
  <tr><td>Welch t · 活跃 vs 沉默</td><td>t = {T["welch_F_active_vs_inactive"]["t"]}</td><td>{pfmt(T["welch_F_active_vs_inactive"]["p"])}</td><td>Cohen's d={T["welch_F_active_vs_inactive"]["cohens_d"]}</td></tr>
  </tbody></table>
  <div class="insight cool">η²={eta:.3f} 表示分层解释了 {eta*100:.1f}% 的消费差异。p&lt;0.001 说明分层确实区分了人群；分层间人均消费的差距（£{by_name[order[0]]["avg_M"]:,.0f} 对 £{by_name["一般挽留客户"]["avg_M"]:,.0f}）体现其业务价值。样本量扩大到 {M["customers"]:,} 后，同层内部差异被更充分观测到，因此 η² 低于小样本时的常见水平。</div>
</div>
</section>
{sec(5,"八类客户的运营策略","画像与策略")}
<div class="seg-grid">{segcards}</div>
</section>
{sec(6,"分层明细汇总","逐客户结果表配套")}
<div class="panel" style="overflow-x:auto"><table><thead><tr><th>分层</th><th>人数</th><th class="r">人数占比</th><th class="r">消费金额</th>
<th class="r">金额占比</th><th class="r">人均消费</th><th class="r">平均频次</th><th class="r">复购率</th><th class="r">人均件数</th></tr></thead>
<tbody>{tbl}</tbody></table></div>
</section>
""" + foot([
    "数据源：UCI Machine Learning Repository — Online Retail II（Chen, D., 2012），DOI 10.24432/C5CG6D，CC BY 4.0；{:,} 位有 CustomerID 的真实客户。".format(M["customers"]),
    "口径：R 基准日 {}；F 按 Invoice 去重；M 为累计有效消费额（GBP）；R/F/M 均用中位数二分；缺失客户 ID 与取消订单已剔除。".format(M["max_date"]),
    "计算：src/rfm_analysis.py；报告生成：src/build_reports.py；逐客户结果见 data/processed/rfm_result.csv。",
])
    return wrap("RFM 用户分层分析 · 数据分析作品 02", body)


# ==================== 项目 3：A/B 测试 ====================
def project3():
    s = json.load(open(P / "ab_stats.json", encoding="utf-8"))
    M, O, H, L = s["meta"], s["overall"], s["heterogeneity"], s["per_layer"]
    LADDER = ["#16294D", "#264785", "#4A73A8", "#6D90BC", "#94AED0", "#BACBE1", "#D6E1EF", "#E9F0F8"]
    colmap = {r["segment"]: LADDER[i % 8] for i, r in enumerate(L)}
    pfmt = lambda p: f"{p:.2e}" if p < .001 else f"{p:.4f}"

    pc, pt = O["p_c"]*100, O["p_t"]*100
    diff, rel = O["diff"]*100, O["rel_lift"]*100
    ci_lo, ci_hi = O["ci95_pct"]
    power = O["power"]*100
    req = O["required_n_per_group"]
    n_per = M["n_total"] // 2

    conv = f'''<svg class="chart" viewBox="0 0 620 250" role="img" aria-label="转化率对比">
      <line class="gridline" x1="60" y1="196" x2="600" y2="196"/><line class="gridline" x1="60" y1="138" x2="600" y2="138"/>
      <line class="gridline" x1="60" y1="80" x2="600" y2="80"/>
      <text class="note" x="52" y="200" text-anchor="end">{pc-5:.0f}%</text><text class="note" x="52" y="142" text-anchor="end">{pc:.0f}%</text><text class="note" x="52" y="84" text-anchor="end">{pc+5:.0f}%</text>
      <rect x="140" y="{196-75*pc/(pc+5):.0f}" width="130" height="{75*pc/(pc+5):.0f}" fill="#9BB3E6"/><rect x="370" y="{196-75*pt/(pc+5):.0f}" width="130" height="{75*pt/(pc+5):.0f}" fill="#264785"/>
      <text class="bignum" x="205" y="{196-75*pc/(pc+5)-7:.0f}" text-anchor="middle">{pc:.2f}%</text>
      <text class="bignum" x="435" y="{196-75*pt/(pc+5)-7:.0f}" text-anchor="middle" fill="#264785">{pt:.2f}%</text>
      <text class="lbl" x="205" y="218" text-anchor="middle">对照组 · 旧版</text><text class="lbl" x="435" y="218" text-anchor="middle">实验组 · 新版</text>
      <text class="hot" x="320" y="34" text-anchor="middle">↑ +{diff:.2f}pp（相对 +{rel:.1f}%）</text>
    </svg>'''

    all_ci = [r["ci_pp"] for r in L]
    gmin = math.floor(min(v[0] for v in all_ci) / 2) * 2
    gmax = math.ceil(max(v[1] for v in all_ci) / 2) * 2
    gmin = min(gmin, -2); gmax = max(gmax, 4)
    fx = lambda v: 118 + 390 * (v - gmin) / (gmax - gmin)
    fp = ['<svg class="chart" viewBox="0 0 620 420" role="img" aria-label="分层效果森林图">']
    tick_step = 4 if (gmax - gmin) >= 16 else 2
    for v in range(gmin, gmax + 1, tick_step):
        x = fx(v)
        fp.append(f'<line class="{"zeroline" if v==0 else "gridline"}" x1="{x:.0f}" y1="28" x2="{x:.0f}" y2="360"/>')
        fp.append(f'<text class="note" x="{x:.0f}" y="20" text-anchor="middle">{v:+d}pp</text>')
    for i, r in enumerate(L):
        y = 44 + i * 39; c = colmap[r["segment"]]
        fp.append(f'<text class="lbl" x="110" y="{y+4}" text-anchor="end">{r["segment"]}</text>')
        x1, x2, xm = fx(r["ci_pp"][0]), fx(r["ci_pp"][1]), fx(r["lift_pp"])
        fp.append(f'<line x1="{x1:.0f}" y1="{y}" x2="{x2:.0f}" y2="{y}" stroke="{c}" stroke-width="2"/>')
        fp.append(f'<line x1="{x1:.0f}" y1="{y-5}" x2="{x1:.0f}" y2="{y+5}" stroke="{c}" stroke-width="2"/>')
        fp.append(f'<line x1="{x2:.0f}" y1="{y-5}" x2="{x2:.0f}" y2="{y+5}" stroke="{c}" stroke-width="2"/>')
        fp.append(f'<circle cx="{xm:.0f}" cy="{y}" r="4.5" fill="{c}"/>')
        fp.append(f'<text class="{"pos" if r["p"]<.05 else "note"}" x="612" y="{y+4}" text-anchor="end">{r["lift_pp"]:+.2f}pp · p={r["p"]:.3f}</text>')
    fp.append('<text class="note" x="300" y="395" text-anchor="middle">圆点 = 提升估计，横线 = 95% 置信区间；区间跨过 0 线表示该层不显著</text></svg>')
    forest = "".join(fp)

    h = O["h"]; pts = []
    for n in range(200, 10001, 100):
        z = abs(h) * math.sqrt(n/2) - 1.959963985
        pw = .5 * (1 + math.erf(z / math.sqrt(2)))
        pts.append(f"{60+500*(n-200)/9800:.1f},{260-216*pw:.1f}")
    xn = 60 + 500*(min(req,10000)-200)/9800
    xa = 60 + 500*(n_per-200)/9800
    power_svg = f'''<svg class="chart" viewBox="0 0 620 320" role="img" aria-label="统计功效曲线">
      <line class="gridline" x1="60" y1="260" x2="560" y2="260"/><line class="gridline" x1="60" y1="152" x2="560" y2="152"/>
      <line class="gridline" x1="60" y1="44" x2="560" y2="44"/>
      <text class="note" x="52" y="264" text-anchor="end">0</text><text class="note" x="52" y="156" text-anchor="end">50%</text><text class="note" x="52" y="48" text-anchor="end">100%</text>
      <line class="zeroline" x1="60" y1="{260-216*.8:.0f}" x2="560" y2="{260-216*.8:.0f}"/>
      <polyline points="{" ".join(pts)}" fill="none" stroke="#264785" stroke-width="2.4"/>
      <circle cx="{xn:.0f}" cy="{260-216*.8:.0f}" r="5" fill="#1A5C3B"/>
      <text class="pos" x="{xn+8:.0f}" y="{260-216*.8-8:.0f}">需每组 {req:,} 才达标</text>
      <circle cx="{xa:.0f}" cy="{260-216*O["power"]:.0f}" r="5" fill="#B00000"/>
      <text class="hot" x="{xa-8:.0f}" y="{260-216*O["power"]-10:.0f}" text-anchor="end">实际 n={n_per:,} → 功效 {power:.1f}%</text>
      <text class="note" x="310" y="308" text-anchor="middle">横轴：每组样本量　纵轴：统计功效</text></svg>'''

    lrows = "".join(f'''<tr><td><span class="dot" style="background:{colmap[r["segment"]]}"></span>{r["segment"]}</td>
      <td class="r">{r["n_c"]:,} / {r["x_c"]}</td><td class="r">{r["n_t"]:,} / {r["x_t"]}</td>
      <td class="r">{r["p_c"]*100:.1f}% → {r["p_t"]*100:.1f}%</td>
      <td class="r {"pos" if r["lift_pp"]>0 else "neg"}">{r["lift_pp"]:+.2f}pp</td>
      <td class="r">[{r["ci_pp"][0]:+.2f}, {r["ci_pp"][1]:+.2f}]</td><td class="r">{r["p"]:.4f}</td>
      <td class="r">{"<span class='pos'>显著</span>" if r["p"]<.05 else "不显著"}</td></tr>''' for r in L)

    sig_layers = [r for r in L if r["p"] < 0.05]
    sig_txt = "、".join(f"「{r['segment']}」{r['lift_pp']:+.2f}pp（p={r['p']:.3f}）" for r in sig_layers)

    # 分层转化率假设表（对照=旧版基线，实验=新版基线+提升）
    design_rows = "".join(
        f'<tr><td>{r["segment"]}</td><td class="r">{r["p_c"]*100:.1f}%</td>'
        f'<td class="r">{r["lift_pp"]:+.1f}pp</td><td class="r">{r["p_t"]*100:.1f}%</td></tr>'
        for r in L)

    body = masthead(3, 3, "模拟实验 · 新版首页推荐算法对转化率的影响") + f"""
<div class="cover">
  <div class="kicker">实验设计 · 统计推断</div>
  <h1>新版带来 {diff:.2f} 个百分点的提升，<br>但样本量未达 80% 功效标准</h1>
  <p class="deck">{M["n_total"]:,} 位用户按项目 2 的真实 RFM 分层分布随机、1:1 分配。实验组转化率 {pt:.2f}%，对照组 {pc:.2f}%，提升的 95% 置信区间不跨零（p={O["p"]:.4f}）。事后功效 {power:.1f}%，低于 80%；异质性检验 p={H["p"]:.4f}，不支持层间存在真实差异。</p>
  <div class="tags"><span class="tag mock">模拟数据 · 基于 UCI 真实客户分布</span><span class="tag">{M["n_total"]:,} 用户</span><span class="tag">分层随机 1:1</span><span class="tag">α=0.05 双尾</span></div>
</div>
{statbar([(f"{pc:.2f} → {pt:.2f}%","转化率 对照→实验",f"绝对提升 +{diff:.2f}pp","pos"),
  (f"+{rel:.1f}%","相对提升","","pos"),
  (f'p={O["p"]:.4f}',"两比例 z 检验",f'z={O["z"]:.3f}',""),
  (f"{power:.1f}%","事后统计功效","低于 80% 标准线","neg")])}
<div class="insight">本实验使用模拟数据：基于 UCI Online Retail II 真实客户的 RFM 分层分布，按预设转化率随机生成（seed={M["seed"]}），不是线上真实 A/B。统计流程完整可复现，仿真参数见下文实验设计。</div>
{sec(1,"假设、变量与分层转化基线","实验设计")}
<div class="panel">
  <h4>唯一变量：首页推荐结果的排序逻辑</h4>
  <div class="cap">对照（旧版）按商品历史销量排序展示通用榜单；实验（新版）按客户 RFM 分层做个性化排序，将高价值层常购品类前置。除排序逻辑外，页面布局、价格、促销与流量分配均保持一致。因此两组转化差异归因于排序逻辑，而非其他因素。</div>
  <div class="grid2e" style="gap:30px">
    <div><h4>假设</h4><div class="cap">H₀：新版与旧版的下单转化率相同，p_new − p_old = 0。<br>H₁：两者不同，p_new − p_old ≠ 0（双尾）。显著性水平 α=0.05。</div></div>
    <div><h4>样本量校验</h4><div class="cap">最小检测效应 MDE ≈ {O["mde_pp"]:.2f}pp；达到 80% 功效需每组 {req:,} 人，实际每组 {n_per:,}，存在缺口。</div></div>
  </div>
  <div class="cap" style="margin-top:20px;border-top:1px dashed var(--line);padding-top:16px">效应量 h = 2·arcsin(√p₁) − 2·arcsin(√p₀) = {O["h"]:.4f}　·　n = 2·(z₀.₉₇₅ + z₀.₈₀)² / h² = {req:,}</div>
</div>
<div class="panel">
  <h4>各层的模拟转化基线</h4>
  <div class="cap">旧版基线取该 RFM 层的历史下单率量级；新版在其上增加预设提升，高价值层提升更大，用于检验个性化排序是否对不同人群有差异化效果。这些数值为仿真假设，不是线上观测值。</div>
  <table><thead><tr><th>RFM 分层</th><th class="r">旧版基线转化率</th><th class="r">新版预设提升</th><th class="r">新版转化率</th></tr></thead><tbody>
  {design_rows}
  </tbody></table>
</div>
</section>
{sec(2,"提升的置信区间不跨零","核心结果")}
<div class="panel">
  <h4>实验组转化率 {pt:.2f}%，比对照组高 {diff:.2f} 个百分点</h4>
  <div class="cap">95% 置信区间 [{ci_lo:.2f}pp, {ci_hi:.2f}pp] 完全为正；区间较宽，反映样本量不足。</div>
  {conv}
  <div class="insight cool">绝对提升 <b>+{diff:.2f}pp</b>（95% CI: [{ci_lo:.2f}pp, {ci_hi:.2f}pp]），相对提升 {rel:.1f}%。z={O["z"]:.3f}，p={O["p"]:.6f}。Cohen's h={O["h"]:.4f}，属较小效应，方向可信但幅度待更多样本确认。</div>
</div>
</section>
{sec(3,"层间差异未达显著","异质性检验")}
<div class="panel">
  <h4>个别层显著提升，但整体不支持按人群差异化投放</h4>
  <div class="cap">分层检验结果：{sig_txt}。异质性检验如下。</div>
  {forest}
  <div class="insight">Cochran's Q 检验 <b>Q({H["df"]})={H["Q"]:.2f}, p={H["p"]:.4f} &gt; 0.05</b>，层间差异不显著，不能据此声称"新版对特定人群更有效"。对 8 个分层各做一次检验，即使全部为噪声，也有约 1−0.95⁸ ≈ 34% 的概率至少出现一个假阳性。</div>
</div>
<div class="panel" style="overflow-x:auto"><table><thead><tr><th>分层</th><th class="r">对照 人/转化</th><th class="r">实验 人/转化</th>
<th class="r">转化率</th><th class="r">提升</th><th class="r">95% CI (pp)</th><th class="r">p 值</th><th class="r">判定</th></tr></thead>
<tbody>{lrows}</tbody></table></div>
</section>
{sec(4,"功效复盘","灵敏度与局限")}
<div class="panel">
  <h4>需每组 {req:,} 人达标，实际 {n_per:,} 人给出 {power:.1f}% 功效</h4>
  <div class="cap">事后功效回答"给定效应量，当前样本能否稳定检出"。答案为勉强够，但不充裕。</div>
  {power_svg}
  <div class="insight">功效 {power:.1f}% 意味着即使新版真实有效，也有约 {100-power:.1f}% 的概率检出不来。本次检出了显著结果，但结论对抽样波动敏感；下一步应把样本补到 {req:,}/组。</div>
</div>
</section>
{sec(5,"决策建议","从结论到动作")}
<div class="panel">
  <div style="display:grid;gap:17px;font-size:var(--fs-body)">
    <div><b style="font-family:var(--font-display);font-size:var(--fs-h2);color:var(--heavy)">01</b>　<b>小范围上线，同时补样本。</b> 提升 +{diff:.2f}pp 显著，置信区间下界仍有 +{ci_lo:.2f}pp，但功效仅 {power:.1f}%，应先扩至 {req:,}/组再决定是否全量。</div>
    <div><b style="font-family:var(--font-display);font-size:var(--fs-h2);color:var(--heavy)">02</b>　<b>不按人群差异化投放。</b> 异质性检验 p={H["p"]:.4f} 不支持"特定客户群获益更多"，个别层的显著性在多重比较下不可靠。</div>
    <div><b style="font-family:var(--font-display);font-size:var(--fs-h2);color:var(--heavy)">03</b>　<b>上线后保留 5% 长期对照桶。</b> 观察 4 周验证提升持续性（novelty effect 风险），并监控客单价、GMV 等二级指标。</div>
  </div>
</div>
</section>
""" + foot([
    "数据性质：模拟数据，基于 UCI Online Retail II 真实客户 RFM 分层分布生成（seed={}，{} 行明细见 data/processed/ab_data.csv），非真实线上实验。".format(M["seed"], M["n_total"]),
    "仿真设定：各层旧版基线转化率与新版提升幅度为预设参数，见「实验设计」分层表；转化结果按该层概率随机生成。基线量级参考真实 RFM 客户的购买频次分布。",
    "方法：两比例 z 检验（合并方差）、Wald 95% CI、Cohen's h、Cochran's Q 异质性检验、正态近似功效分析，均由 Python 标准库实现（src/ab_analysis.py）。",
])
    return wrap("A/B 测试效果评估 · 数据分析作品 03", body)


PAGES = ROOT / "docs"  # GitHub Pages 站点根目录（发布研报风 HTML）
PAGES.mkdir(exist_ok=True)

for name, fn in [("project1-dashboard.html", project1),
                 ("project2-rfm.html", project2),
                 ("project3-abtest.html", project3)]:
    html = fn()
    (OUT / name).write_text(html, encoding="utf-8")
    (PAGES / name).write_text(html, encoding="utf-8")
    print(f"OK outputs/{name} + docs/{name}")
