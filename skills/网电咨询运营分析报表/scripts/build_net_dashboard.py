# -*- coding: utf-8 -*-
"""把 net_dashboard_data.json 注入模板，生成网电看板。"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gd_config import cfg

C = cfg()
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = C["out"]

tpl = open(os.path.join(HERE, "net_template.html"), encoding="utf-8").read()
data = json.load(open(os.path.join(OUT, "net_dashboard_data.json"), encoding="utf-8"))

html = tpl.replace("/*__DATA__*/", json.dumps(data, ensure_ascii=False, separators=(",", ":")))
html = html.replace("{{CRM_HOST}}", C["host"] or "CRM")
path = os.path.join(OUT, f"网电咨询运营看板_{C['ym']}.html")
open(path, "w", encoding="utf-8").write(html)
print(f"已生成 {path}  ({os.path.getsize(path):,} 字节)")
