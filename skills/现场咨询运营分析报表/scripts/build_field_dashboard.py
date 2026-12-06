# -*- coding: utf-8 -*-
"""把 dashboard_data.json 注入模板，生成单文件看板。"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gd_config import cfg

C = cfg()
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = C["out"]

tpl = open(os.path.join(HERE, "field_template.html"), encoding="utf-8").read()
data = json.load(open(os.path.join(OUT, "dashboard_data.json"), encoding="utf-8"))

html = tpl.replace("/*__DATA__*/", json.dumps(data, ensure_ascii=False, separators=(",", ":")))
html = html.replace("{{CRM_HOST}}", C["host"] or "CRM")

# ---- 月份相关的占位符 ----
ym = str(data.get("month", ""))
y, mo = int(ym[:4]), int(ym[5:7])
rng = data.get("range") or {}
sd, ed = rng.get("sdate", f"{ym}-01"), rng.get("edate", f"{ym}-{mo:02d}-01")
pym = rng.get("prev", "2026-11")
pmo = int(pym[5:7])
months = (data.get("whole_hist") or {}).get("months") or []
html = html.replace("{{YM_CN}}", f"{y}年{mo}月")
html = html.replace("{{M_CN}}", str(mo)).replace("{{PREV_M_CN}}", str(pmo))
html = html.replace("{{RANGE}}", f"{sd} ~ {ed[5:]}")
html = html.replace("{{RANGE_CN}}", f"{pmo} 月 / {mo} 月")
html = html.replace("{{TREND_TITLE}}", "三个月趋势" if len(months) >= 3 else "同期对比趋势")
html = html.replace("{{TAKE_DATE}}", data.get("take_date", ""))

path = os.path.join(OUT, f"现场咨询运营看板_{C['ym']}.html")
open(path, "w", encoding="utf-8").write(html)
print(f"已生成 {path}  ({os.path.getsize(path):,} 字节)")
