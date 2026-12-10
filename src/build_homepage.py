# -*- coding: utf-8 -*-
"""生成作品集一页主页，含三个项目卡片与内嵌二维码（零 CDN）。

运行：python src/build_homepage.py
"""
import qrcode
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs"
OUT.mkdir(exist_ok=True)

# 在线报告地址：GitHub Pages（发布后二维码与链接均指向此处）
PAGES = "https://672qiu.github.io/retail-analytics-trilogy"

LINKS = [
    ("01", "电商经营分析看板", "经营分析 · 增长质量",
     "25 个月真实交易销售额 GBP 2,012 万，21.1% 的商品贡献八成营收。分析销售趋势、商品 ABC 与取消订单中的账面冲销。",
     [("GBP 2,012 万", "有效销售额"), ("21.1%", "SKU 贡献八成"), ("GBP 72.9 万", "取消订单金额")],
     f"{PAGES}/project1-dashboard.html"),
    ("02", "RFM 用户分层", "用户分层 · 统计验证",
     "5,861 位真实客户八层细分，前 20% 贡献 77.2% 消费。用相关分析、ANOVA 与 Welch t 检验验证分层。",
     [("5,861", "有 ID 客户"), ("77.2%", "前 20% 贡献"), ("η²=0.041", "分层解释力")],
     f"{PAGES}/project2-rfm.html"),
    ("03", "A/B 测试效果评估", "实验设计 · 统计推断",
     "基于真实分层分布设计模拟实验：推荐排序逻辑改动带来 1.74pp 提升，报告给出假设、置信区间与功效复盘。",
     [("+1.74pp", "转化率提升"), ("p=0.0133", "两比例 z 检验"), ("69.7%", "事后功效")],
     f"{PAGES}/project3-abtest.html"),
]


def qr_svg(url):
    qr = qrcode.QRCode(version=None, box_size=1, border=2)
    qr.add_data(url)
    qr.make(fit=True)
    m = qr.get_matrix()
    n = len(m)
    parts = [f'<svg viewBox="0 0 {n} {n}" width="86" height="86" shape-rendering="crispEdges" aria-label="扫码打开项目">']
    parts.append(f'<rect width="{n}" height="{n}" fill="#FFFFFF"/>')
    for y, row in enumerate(m):
        for x, v in enumerate(row):
            if v:
                parts.append(f'<rect x="{x}" y="{y}" width="1" height="1" fill="#1A305A"/>')
    parts.append('</svg>')
    return "".join(parts)


CSS = """
:root{
  --paper:#FFFFFF; --ink:#161616; --muted:#333333;
  --line:#9FB3D4; --hair:#C9D6E8; --heavy:#1A305A;
  --blue:#264785; --accent:#B00000; --blue-faint:#DDE8F5;
  --fs-hero:26px; --fs-num:22px; --fs-h2:18px; --fs-body:14px; --fs-min:12px;
  --font-display:"Times New Roman",Georgia,"Songti SC",serif;
  --font-body:"PingFang SC","Microsoft YaHei","Helvetica Neue",Arial,sans-serif;
}
*{box-sizing:border-box;margin:0;padding:0}
body{font-family:var(--font-body);font-size:var(--fs-body);line-height:1.6;color:var(--ink);background:var(--paper)}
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
.statbar{display:grid;grid-template-columns:repeat(4,1fr);border-top:2px solid var(--heavy);
  border-bottom:2px solid var(--heavy);border-left:1px solid var(--line);margin:18px 0 30px;background:#EDF2FA}
.stat{padding:14px 18px;border-right:1px solid var(--line)}
.stat:last-child{border-right:none}
.stat .v{font-family:var(--font-display);font-size:var(--fs-num);font-weight:700;line-height:1.2;color:var(--heavy)}
.stat .k{font-size:var(--fs-body);font-weight:700;margin-top:5px}
.stat .sub{font-size:var(--fs-min);color:var(--muted);margin-top:3px}
.sec-head{display:flex;align-items:baseline;gap:12px;border-bottom:2px solid var(--heavy);padding-bottom:9px;margin-bottom:15px}
.sec-no{font-family:var(--font-display);font-size:var(--fs-h2);color:var(--heavy);font-weight:700}
.sec-title{font-size:var(--fs-h2);font-weight:700;line-height:1.35}
.sec-sub{font-size:var(--fs-min);color:var(--muted);margin-left:auto;text-align:right}
.proj{display:grid;grid-template-columns:1fr 130px;gap:30px;border-top:1px solid var(--line);padding:17px 0 20px;align-items:start}
.proj h3{font-family:var(--font-display);font-size:var(--fs-h2);font-weight:700;color:var(--heavy);margin-bottom:7px;line-height:1.4}
.proj .role{font-size:var(--fs-min);font-weight:700;color:var(--accent);margin-bottom:8px}
.proj p{font-size:var(--fs-body);color:var(--muted);line-height:1.8;max-width:720px}
.kv{display:flex;gap:26px;border-top:1px solid var(--hair);margin-top:13px;padding-top:11px;flex-wrap:wrap}
.kv div{display:flex;flex-direction:column}
.kv b{font-family:var(--font-display);font-size:var(--fs-num);font-weight:700;color:var(--heavy);line-height:1.2}
.kv small{font-size:var(--fs-min);color:var(--muted);margin-top:3px}
.qrbox{text-align:center;border-left:1px solid var(--hair);padding-left:24px}
.qrbox .qr{line-height:0;margin-bottom:9px}
.qrbox a{font-size:var(--fs-min);color:var(--blue);font-weight:700;text-decoration:none;display:block;line-height:1.7}
.qrbox a:hover{text-decoration:underline}
.qrbox .cap{font-size:var(--fs-min);color:var(--muted);margin-top:4px;line-height:1.6}
.insight{border-left:3px solid var(--blue);background:var(--blue-faint);padding:13px 17px;margin-top:15px;font-size:var(--fs-body);line-height:1.8}
.insight b{color:var(--heavy)}
.foot{border-top:2px solid var(--heavy);margin-top:30px;padding-top:13px;font-size:var(--fs-min);color:var(--muted);line-height:1.9}
.foot b{color:var(--ink)}
@media(max-width:860px){.statbar{grid-template-columns:repeat(2,1fr)}.proj{grid-template-columns:1fr}.qrbox{border-left:none;border-top:1px solid var(--hair);padding-left:0;padding-top:14px;text-align:left}}
"""

proj_sections = ""
for no, title, role, desc, kvs, url in LINKS:
    kv_html = "".join(f'<div><b>{v}</b><small>{k}</small></div>' for v, k in kvs)
    proj_sections += f'''
<div class="proj">
  <div>
    <div class="role">{role}</div>
    <h3>{no} · {title}</h3>
    <p>{desc}</p>
    <div class="kv">{kv_html}</div>
  </div>
  <div class="qrbox">
    <div class="qr">{qr_svg(url)}</div>
    <a href="{url}" target="_blank">在线报告 →</a>
    <div class="cap">扫码查看</div>
  </div>
</div>'''

stat_cells = "".join(
    f'<div class="stat"><div class="v">{v}</div><div class="k">{k}</div><div class="sub">{sub}</div></div>'
    for v, k, sub in [("3", "分析项目", "一条工作流"),
                      ("106.7 万", "原始交易行", "清洗全程留痕"),
                      ("39,565", "笔有效订单", "2009—2011"),
                      ("01—03", "在线报告", "扫码可读")])
statbar_html = f'<div class="statbar">{stat_cells}</div>'

body = f'''<div class="wrap">
<div class="masthead">
  <div><div class="brand">数据分析作品集 · DATA ANALYSIS PORTFOLIO</div><div class="issue">三个递进式分析项目 · 一份共同数据源</div></div>
  <div class="folio">作品 01 — 03 / 03</div>
</div>
<div class="cover">
  <div class="kicker">数据分析实习 · 广州</div>
  <h1>一份真实交易数据，三个递进的问题</h1>
  <p class="deck">三个项目共用一份 UK 在线零售真实交易数据：先描述经营现状，再诊断客户结构，最后验证策略效果。每个项目给出数据来源、口径说明和可复现代码，具体方法见仓库 README。</p>
  <div class="tags"><span class="tag solid">真实交易数据 · DOI 可查</span><span class="tag">UCI Online Retail II</span><span class="tag">Python + SQL + 统计检验</span><span class="tag">CC BY 4.0</span></div>
</div>
{statbar_html}
<div class="sec-head"><span class="sec-no">01 /</span><span class="sec-title">项目概览</span><span class="sec-sub">扫码或点击打开完整报告</span></div>
{proj_sections}
<div class="insight"><b>项目关系：</b>项目 1 描述整体经营（销售规模、商品集中度、取消订单）；项目 2 深入客户层，用 RFM 分层刻画客户价值并做统计检验；项目 3 在项目 2 的分层分布上设计模拟实验，演示从假设、样本量校验到假设检验与功效复盘的完整流程。三者数据口径一致。</div>
<div class="foot">
<b>数据说明</b>：项目 1、2 使用 UCI Online Retail II 真实交易数据（DOI 10.24432/C5CG6D）；项目 3 为模拟实验，基于真实客户 RFM 分布生成，非线上真实 A/B。<br>
<b>数据来源</b>：Chen, D. (2012). Online Retail II [Dataset]. UCI Machine Learning Repository. CC BY 4.0。<br>
<b>代码与复现</b>：数据清洗、分析与报告生成的脚本均在仓库 src/ 目录，复现步骤见 README.md。
</div>
</div>'''

html = ('<!DOCTYPE html>\n<html lang="zh-CN"><head><meta charset="UTF-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        '<title>数据分析作品集 · 三个真实数据项目</title><style>' + CSS + '</style></head><body>'
        + body + '</body></html>')
# 同时写入 outputs/（仓库存档）与 docs/（GitHub Pages 站点根目录）
(OUT / "portfolio-home.html").write_text(html, encoding="utf-8")
PAGES = ROOT / "docs"
PAGES.mkdir(exist_ok=True)
(PAGES / "index.html").write_text(html, encoding="utf-8")       # Pages 首页
(PAGES / "portfolio-home.html").write_text(html, encoding="utf-8")
print(f"OK outputs + docs (index.html + portfolio-home.html), {len(html)} chars")
