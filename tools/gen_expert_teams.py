#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""扫本机专家团包，生成可展示的全家福页面 apps/expert-teams.html
数据来源：~/.workbuddy/plugins/cache/my-experts/<name>/<version>/.codebuddy-plugin/plugin.json
头像：包内 avatars/*.png 缩到 56px，内嵌 base64
"""
import base64
import glob
import io
import json
import os
import re

from PIL import Image

ROOT = os.path.expanduser("~/.workbuddy/plugins/cache/my-experts")
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "apps", "expert-teams.html")


def zh(v):
    if isinstance(v, dict):
        return v.get("zh") or v.get("en") or ""
    return str(v or "")


def vkey(s):
    return tuple(int(x) for x in re.findall(r"\d+", str(s)) or [0])


def thumb(path, size=56):
    try:
        im = Image.open(path).convert("RGBA")
        im.thumbnail((size, size), Image.LANCZOS)
        if im.mode == "RGBA" and im.getextrema()[3][0] == 255:
            im = im.convert("RGB")
        buf = io.BytesIO()
        if im.mode == "RGB":
            im.save(buf, "JPEG", quality=82, optimize=True)
            return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()
        im.save(buf, "PNG", optimize=True)
        return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()
    except Exception:
        return ""


def avatar_html(src, fallback, cls):
    """把 <img>/<i> 的拼接抽出来，避免在 f-string 表达式里写反斜杠"""
    if src:
        return '<img class="' + cls + '" src="' + src + '" alt="" loading="lazy">'
    initial = (fallback or "·")[:1]
    return '<i class="' + cls + '">' + initial + "</i>"


def load_packs():
    # 同一个包可能有多个版本目录，只留版本号最高的那个
    best = {}
    for pj in glob.glob(os.path.join(ROOT, "*", "*", ".codebuddy-plugin", "plugin.json")):
        parts = pj.split(os.sep)
        name, ver = parts[-4], parts[-3]
        if name not in best or vkey(ver) > vkey(best[name][0]):
            best[name] = (ver, pj)

    packs, seen = [], set()
    for name, (ver, pj) in sorted(best.items()):
        vdir = os.path.dirname(os.path.dirname(pj))
        try:
            d = json.load(open(pj, encoding="utf-8"))
        except Exception:
            continue
        members = d.get("members") or []
        if not isinstance(members, list) or not members:
            continue
        title = zh(d.get("displayName")) or d.get("name", "") or name
        if title in seen:
            continue
        seen.add(title)

        mem = []
        for m in members:
            if not isinstance(m, dict):
                continue
            av = m.get("avatar") or ""
            avp = os.path.join(vdir, av) if av else ""
            mem.append({
                "n": zh(m.get("displayName")) or "成员",
                "role": zh(m.get("role")) if m.get("role") else "",
                "av": thumb(avp) if avp and os.path.exists(avp) else "",
            })

        tav = d.get("avatar") or ""
        tavp = os.path.join(vdir, tav) if tav else ""
        packs.append({
            "name": d.get("name", "") or name,
            "title": title,
            "desc": (zh(d.get("displayDescription")) or zh(d.get("description"))).strip(),
            "type": d.get("expertType", "") or "team",
            "tags": [str(t) for t in (d.get("tags") or [])][:4],
            "v": d.get("version", "") or ver,
            "av": thumb(tavp, 88) if tavp and os.path.exists(tavp) else "",
            "n": len(mem),
            "mem": mem,
        })
    return packs


def render(packs):
    total_mem = sum(p["n"] for p in packs)
    cards = []
    for p in packs:
        chips = []
        for m in p["mem"]:
            av = avatar_html(m["av"], m["n"], "ma")
            chips.append(
                '<span class="m" title="' + m["n"] + '">' + av + "<b>" + m["n"] + "</b></span>"
            )
        mem_html = "".join(chips)
        tags = "".join("<em>" + t + "</em>" for t in p["tags"])
        lead = avatar_html(p["av"], p["title"], "la")
        key = (p["title"] + " " + p["name"] + " " + " ".join(p["tags"]) + " " + " ".join(m["n"] for m in p["mem"]))
        cards.append(
            '<article class="card" data-k="' + key.lower() + '" data-t="' + (p["type"] or "team") + '">\n'
            '  <div class="hd"><span class="lead">' + lead + "</span>\n"
            "    <div><h3>" + p["title"] + "</h3>"
            '<p class="sub"><b>' + str(p["n"]) + "</b> 个角色 · v" + str(p["v"]) + " · " + (p["type"] or "team") + "</p></div></div>\n"
            '  <p class="d">' + (p["desc"][:110] or "本机已装，可直接开工。") + "</p>\n"
            '  <div class="mem">' + mem_html + "</div>\n"
            '  <div class="tg">' + tags + "</div>\n"
            "</article>"
        )
    cards = "\n".join(cards)

    return """<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>专家团全家福 · %%N%% 个团</title>
<style>
:root{--bg:#0d0a1a;--card:#171226;--line:#2d2545;--tx:#e8e3f5;--dim:#9a91b5;--or:#ffb45c;--pk:#ff7eb6}
*{box-sizing:border-box}
body{margin:0;background:radial-gradient(1200px 600px at 10% -10%,#3a1a4d 0,transparent 60%),radial-gradient(900px 500px at 110% 110%,#1a2a5c 0,transparent 55%),var(--bg);color:var(--tx);font:15px/1.6 -apple-system,"PingFang SC","Microsoft YaHei",sans-serif;padding:28px 20px 60px}
h1{font-size:26px;margin:0 0 6px;background:linear-gradient(90deg,#fff,#ffd9a0,var(--pk));-webkit-background-clip:text;background-clip:text;color:transparent}
.lead-p{color:var(--dim);margin:0 0 18px;font-size:14px}
.bar{display:flex;gap:10px;flex-wrap:wrap;margin-bottom:14px;position:sticky;top:0;background:rgba(13,10,26,.92);padding:10px 0;backdrop-filter:blur(8px);z-index:5}
input,select{background:#1d1630;border:1px solid var(--line);color:var(--tx);border-radius:10px;padding:9px 12px;font-size:14px;outline:none}
input{flex:1;min-width:200px} input:focus{border-color:var(--or)}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(320px,1fr));gap:14px}
.card{background:linear-gradient(180deg,#1a1430,#141020);border:1px solid var(--line);border-radius:16px;padding:16px}
.card:hover{border-color:#5b4a86}
.hd{display:flex;gap:12px;align-items:center;margin-bottom:8px}
.hd h3{margin:0;font-size:16px}
.sub{margin:2px 0 0;color:var(--dim);font-size:12px} .sub b{color:var(--or)}
.lead .la{width:44px;height:44px;border-radius:12px;object-fit:cover}
.lead i.la{display:grid;place-items:center;background:#2a2145;font-style:normal;font-size:18px;color:var(--or)}
.d{color:#bdb4d6;font-size:13px;margin:6px 0 10px;min-height:40px}
.mem{display:flex;flex-wrap:wrap;gap:6px}
.m{display:flex;align-items:center;gap:5px;background:#221a3a;border-radius:20px;padding:3px 9px 3px 3px;font-size:11px;color:#cfc6e8}
.m .ma{width:22px;height:22px;border-radius:50%;object-fit:cover}
.m i.ma{display:grid;place-items:center;background:#332857;font-style:normal;font-size:11px}
.m b{font-weight:500}
.tg{margin-top:9px} .tg em{font-style:normal;font-size:11px;color:#8f83b5;border:1px solid #332a52;border-radius:6px;padding:1px 6px;margin-right:5px}
.count{color:var(--dim);font-size:13px;margin:0 0 12px}
.count b{color:var(--or)}
</style></head><body>
<h1>专家团全家福</h1>
<p class="lead-p">这 %%N%% 个团全部装在本机，每个都能直接开工。下面列的是包里读出的真实角色，不是示意图。</p>
<div class="bar"><input id="q" placeholder="搜团名、角色、关键词…"><select id="t"><option value="">全部类型</option><option value="team">团队型</option><option value="agent">单专家</option></select></div>
<p class="count">共 <b id="c">%%N%%</b> 个团 / <b>%%M%%</b> 个角色 · 头像与成员均从包内读出</p>
<div class="grid" id="g">
%%CARDS%%
</div>
<script>
const q=document.getElementById('q'),t=document.getElementById('t'),cards=[...document.querySelectorAll('.card')],c=document.getElementById('c');
function f(){const k=q.value.trim().toLowerCase(),ty=t.value;let n=0;cards.forEach(el=>{const ok=(!k||el.dataset.k.includes(k))&&(!ty||el.dataset.t===ty);el.style.display=ok?'':'none';if(ok)n++});c.textContent=n}
q.addEventListener('input',f);t.addEventListener('change',f);
</script></body></html>""".replace("%%CARDS%%", cards).replace("%%N%%", str(len(packs))).replace("%%M%%", str(total_mem))


if __name__ == "__main__":
    packs = load_packs()
    packs.sort(key=lambda x: (-x["n"], x["title"]))
    html = render(packs)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    open(OUT, "w", encoding="utf-8").write(html)
    print("生成 " + OUT)
    print("共 %d 个包 / %d 个角色，文件 %.0f KB" % (len(packs), sum(p["n"] for p in packs), len(html) / 1024))
    print("样例:", [p["title"] for p in packs[:6]])
