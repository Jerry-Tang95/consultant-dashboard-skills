# -*- coding: utf-8 -*-
"""把 net_dashboard_data.json 注入模板，生成网电看板。"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gd_config import cfg
from gd_dates import validate_range, validate_trend

C = cfg()
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = C["out"]

tpl = open(os.path.join(HERE, "net_template.html"), encoding="utf-8").read()
data = json.load(open(os.path.join(OUT, "net_dashboard_data.json"), encoding="utf-8"))

try:
    meta = data["meta"]
    start, end = validate_range(meta["range"], today=C["as_of"])
    ym = meta["month"]
    if start.isoformat()[:7] != ym:
        raise ValueError("数据月份与统计区间不一致")
    validate_trend(data["whole_hist"], (start, end))
except (KeyError, TypeError, ValueError) as exc:
    raise SystemExit(f"网电看板缺少有效的统计区间：{exc}；请重跑 net_build_data.py")

html = tpl.replace("{{YM}}", ym).replace("/*__DATA__*/", json.dumps(data, ensure_ascii=False, separators=(",", ":")))
html = html.replace("{{CRM_HOST}}", C["host"] or "CRM")
path = os.path.join(OUT, f"网电咨询运营看板_{ym}.html")
open(path, "w", encoding="utf-8").write(html)
print(f"已生成 {path}  ({os.path.getsize(path):,} 字节)")
