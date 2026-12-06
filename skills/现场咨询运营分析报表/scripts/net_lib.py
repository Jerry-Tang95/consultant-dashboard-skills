# -*- coding: utf-8 -*-
"""公共库：HTML 表格解析器 + 报表抓取。被各脚本 import。"""
import json
import os
import urllib.request
from html.parser import HTMLParser
from gd_config import cfg, params
C = cfg()

UID = C["userid"]
BASE = C["report_base"] + "/showReport.jsp"
import calendar as _cal

def _month_params(ym):
    """按 YYYY-MM 生成报表参数（默认取 gd_config 里的 ym）；截止日不超过昨天。"""
    import datetime as _dt
    y, m = map(int, ym.split("-"))
    last = _cal.monthrange(y, m)[1]
    yesterday = _dt.date.today() - _dt.timedelta(days=1)
    if (y, m) == (yesterday.year, yesterday.month):
        last = min(last, yesterday.day)   # 当月只取到昨天，避免把今天半天的数据算进来
    return ("&scale=100&w=1906&needQuery=1&sdate=%s-01&edate=%s-%02d" % (ym, ym, last) +
            "&orgid=100&isadmin=NORMAL&userid=" + UID +
            "&group=&emptype=&custlevel=&isOlap=&foldOnBegin=&deptempid=&grouporg="
            "&company=&ismtype=&datetype=&datatype=&ym=" + ym + "&years=" + str(y) +
            "&needFunctionBar=0&border=border%3A1px+solid+blue")

PARAMS = _month_params(C["ym"])
OUT = C["out"]
GUID = {"颌面整形": "3EA1105732D74ED8A0E990622F5A8C22",
        "正颌整形": "575D824EA39847328BDAAA0900AB17C3",
        "正畸项目": "64B0983DFF2649FB9854AFCA00BA689A"}


class T(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.active = None
        self.depth = 0
        self.tab = {"main": [], "left": []}
        self.row = -1
        self.cell = None
        self.col = 0

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "table":
            tid = a.get("id", "")
            if self.active is None and tid in ("report1", "report1_$_left"):
                self.active = "main" if tid == "report1" else "left"
                self.depth = 1
            elif self.active:
                self.depth += 1
            return
        if not self.active:
            return
        if tag == "tr":
            self.row += 1
            while len(self.tab[self.active]) <= self.row:
                self.tab[self.active].append([])
            self.col = 0
        elif tag in ("td", "th"):
            self.cell = {"t": "", "cs": int(a.get("colspan") or 1), "rs": int(a.get("rowspan") or 1)}

    def handle_data(self, d):
        if self.active and self.cell is not None:
            self.cell["t"] += d

    def handle_endtag(self, tag):
        if not self.active:
            return
        if tag == "table":
            self.depth -= 1
            if self.depth == 0:
                self.active = None
                self.row = -1
            return
        if tag in ("td", "th") and self.cell is not None:
            c = self.cell
            txt = " ".join(c["t"].split())
            cur = self.tab[self.active]
            ci = self.col
            while self.row < len(cur) and ci < len(cur[self.row]) and cur[self.row][ci] is not None:
                ci += 1
            for r in range(self.row, self.row + c["rs"]):
                while len(cur) <= r:
                    cur.append([])
                rr = cur[r]
                while len(rr) < ci + c["cs"]:
                    rr.append(None)
                for cc in range(ci, ci + c["cs"]):
                    rr[cc] = txt
            self.col = ci + c["cs"]
            self.cell = None


def fetch(rpx, form, extra=""):
    url = f"{BASE}?rpx={rpx}&form={form}{extra}{PARAMS}"
    raw = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=120).read()
    p = T()
    p.feed(raw.decode("utf-8", errors="replace"))
    return ([[("" if v is None else v) for v in r] for r in p.tab["main"] if r],
            [[("" if v is None else v) for v in r] for r in p.tab["left"] if r])


def num(s):
    s = str(s).replace(",", "").replace("%", "").strip()
    try:
        return float(s)
    except ValueError:
        return 0.0


GROUPS = ["新客首次", "新客二次", "新客", "老客"]


def parse(main, left):
    """返回 {姓名: {groups:{...}, total:{...}}}"""
    out = {}
    cur = None
    for i in range(len(main)):
        lab = [x for x in (left[i] if i < len(left) else []) if x]
        if len(lab) < 2:
            continue
        name, g = lab[0], lab[-1]
        if name in ("合计", "报表说明：") or g == "报表说明：":
            continue
        vals = [num(x) for x in main[i][:5]]
        rec = {"visits": int(vals[0]), "deals": int(vals[1]), "rate": vals[2],
               "revenue": vals[3], "avg": vals[4]}
        if name != cur:
            if name not in out:
                out[name] = {"groups": {}, "total": None}
            cur = name
        if g == "合计":
            out[name]["total"] = rec
        elif g in GROUPS:
            out[name]["groups"][g] = rec
    return out


