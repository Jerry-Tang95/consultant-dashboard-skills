# -*- coding: utf-8 -*-
"""把 dashboard_data.json 注入模板，生成单文件看板。"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gd_config import cfg
from gd_dates import previous_month, validate_range, validate_trend

C = cfg()
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = C["out"]

tpl = open(os.path.join(HERE, "field_template.html"), encoding="utf-8").read()
data = json.load(open(os.path.join(OUT, "dashboard_data.json"), encoding="utf-8"))

html = tpl.replace("/*__DATA__*/", json.dumps(data, ensure_ascii=False, separators=(",", ":")))
html = html.replace("{{CRM_HOST}}", C["host"] or "CRM")

# ---- 月份相关的占位符 ----
ym = str(data.get("month", ""))
rng = data.get("range") or {}
try:
    start, end = validate_range(rng, today=C["as_of"])
    if start.isoformat()[:7] != ym:
        raise ValueError("数据月份与统计区间不一致")
    validate_trend(data["whole_hist"], (start, end))
except (KeyError, TypeError, ValueError) as exc:
    raise SystemExit(f"现场看板缺少有效的统计区间：{exc}；请重跑 field_month.py")
y, mo = start.year, start.month
sd, ed = start.isoformat(), end.isoformat()
pym = rng.get("prev") or previous_month(ym)
pmo = int(pym[5:7])
months = (data.get("whole_hist") or {}).get("months") or []
html = html.replace("{{YM_CN}}", f"{y}年{mo}月")
html = html.replace("{{M_CN}}", str(mo)).replace("{{PREV_M_CN}}", str(pmo))
html = html.replace("{{RANGE}}", f"{sd} ~ {ed}")
html = html.replace("{{RANGE_CN}}", (" / ".join(f"{r['sdate'][5:]}~{r['edate'][5:]}" for r in (data.get("whole_hist") or {}).get("ranges", [])) or f"{pmo} 月 / {mo} 月"))
html = html.replace("{{TREND_TITLE}}", "三个月趋势" if len(months) >= 3 else "同期对比趋势")
html = html.replace("{{TAKE_DATE}}", data.get("take_date", ""))

path = os.path.join(OUT, f"现场咨询运营看板_{ym}.html")
open(path, "w", encoding="utf-8").write(html)
print(f"已生成 {path}  ({os.path.getsize(path):,} 字节)")
