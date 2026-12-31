# -*- coding: utf-8 -*-
"""抓 CRM「科室一级」报表（oneSectionLevel1.rpx），纯 HTTP，无需浏览器。

服务端渲染，curl 即可拿到 id="report1" 的完整表格。
已实测与 Playwright 版本逐格一致（5 科室 × 2 月份 = 0 差异）。
"""
import json
import os
import urllib.request
from html.parser import HTMLParser
from gd_config import cfg, params
from gd_dates import validate_range
C = cfg()

BASE = C["report_base"]
USERID = C["userid"]   # 来自 ~/.gd-crm/config.json 或 GD_CRM_USERID
SECTIONS = [
    ("NONINVASIVE", "无创"),
    ("PLASTIC", "整形"),
    ("SKIN", "皮肤"),
    ("STOMATOLOGY", "口腔"),
    ("CNMED", "皮肤病"),
]


def build_url(section, sdate, edate, ym):
    start, _ = validate_range({"sdate": sdate, "edate": edate}, today=C["as_of"])
    if start.isoformat()[:7] != ym:
        raise ValueError("ym 与 sdate/edate 不一致")
    return (
        f"{BASE}/showReport.jsp?rpx=oneSectionLevel1.rpx&scale=100&w=1906"
        f"&form=oneSectionLevel1_arg.rpx&needQuery=1&sdate={sdate}&edate={edate}"
        f"&orgid=100&isadmin=NORMAL&userid={USERID}"
        f"&group=&emptype=&custlevel=&isOlap=&foldOnBegin=&deptempid=&grouporg="
        f"&company=&ismtype=&datetype=&datatype=&ym={ym}&years={ym[:4]}"
        f"&needFunctionBar=0&border=border%3A1px+solid+blue&section={section}"
    )


class ReportGrid(HTMLParser):
    """只解析 id=report1 的表格，按 colspan/rowspan 铺成二维网格。"""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.in_target = False
        self.depth = 0
        self.grid = []
        self.row = -1
        self.cell = None
        self.cur_col = 0

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "table":
            if not self.in_target and a.get("id") == "report1":
                self.in_target = True
                self.depth = 1
            elif self.in_target:
                self.depth += 1
            return
        if not self.in_target:
            return
        if tag == "tr":
            self.row += 1
            if self.row >= len(self.grid):
                self.grid.append([])
            self.cur_col = 0
        elif tag in ("td", "th"):
            self.cell = {
                "text": "",
                "colspan": int(a.get("colspan") or 1),
                "rowspan": int(a.get("rowspan") or 1),
            }

    def handle_data(self, data):
        if self.in_target and self.cell is not None:
            self.cell["text"] += data

    def handle_endtag(self, tag):
        if not self.in_target:
            return
        if tag == "table":
            self.depth -= 1
            if self.depth == 0:
                self.in_target = False
            return
        if tag in ("td", "th") and self.cell is not None:
            c = self.cell
            text = " ".join(c["text"].split())
            ci = self.cur_col
            while (self.row < len(self.grid) and ci < len(self.grid[self.row])
                   and self.grid[self.row][ci] is not None):
                ci += 1
            for r in range(self.row, self.row + c["rowspan"]):
                while len(self.grid) <= r:
                    self.grid.append([])
                row = self.grid[r]
                while len(row) < ci + c["colspan"]:
                    row.append(None)
                for cc in range(ci, ci + c["colspan"]):
                    row[cc] = text
            self.cur_col = ci + c["colspan"]
            self.cell = None


def fetch(section, sdate, edate, ym):
    url = build_url(section, sdate, edate, ym)
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=60) as r:
        raw = r.read()
    for enc in ("utf-8", "gb18030", "gbk"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return raw.decode("gb18030", errors="replace")


def scrape_month(sdate, edate, ym, label=""):
    out = {}
    for code, name in SECTIONS:
        html = fetch(code, sdate, edate, ym)
        p = ReportGrid()
        p.feed(html)
        grid = [[("" if v is None else v) for v in row] for row in p.grid if row]
        out[code] = {"name": name, "grid": grid}
        print(f"  {label}{name:<4} 行={len(grid):>3}  HTML={len(html):>6}B")
    return out


def health(sdate, edate, ym):
    """预检：拿一个科室试抓，确认报表接口能返回**有内容**的数据。

    返回 (ok, rows, positive, msg)。
    判据：能解析为数字且 > 0 的格子 ≥ 10 个。
    只看“有没有行”会误判——报表未生成时返回的是完整表头模板，10 行、65 个数字位，但全是 0。
    """
    try:
        html = fetch("NONINVASIVE", sdate, edate, ym)
    except Exception as e:
        return False, 0, 0, f"请求失败: {type(e).__name__}: {str(e)[:80]}"
    p = ReportGrid()
    p.feed(html)
    rows = [r for r in p.grid if r]
    positive = 0
    for r in rows:
        for c in r:
            if not c:
                continue
            t = str(c).replace(",", "").replace("%", "").strip()
            try:
                if float(t) > 0:
                    positive += 1
            except ValueError:
                pass
    if len(rows) < 5:
        return False, len(rows), positive, f"表格只有 {len(rows)} 行，疑似空表"
    if positive < 10:
        return False, len(rows), positive, f"{len(rows)} 行但只有 {positive} 个大于 0 的数字，报表未生成或月份参数错"
    return True, len(rows), positive, f"{len(rows)} 行 / {positive} 个大于 0 的数字"


def compare(new, old_path):
    if not os.path.exists(old_path):
        print(f"  （无基准 {os.path.basename(old_path)}，跳过比对）")
        return 0
    old = json.load(open(old_path, encoding="utf-8"))
    diffs = 0
    for code, name in SECTIONS:
        g_new = new.get(code, {}).get("grid", [])
        g_old = old.get(code, {}).get("grid", [])
        if len(g_new) != len(g_old):
            print(f"  ✗ {name}: 行数 {len(g_old)} → {len(g_new)}")
            diffs += 1
            continue
        bad = 0
        for ri in range(len(g_old)):
            r_new, r_old = g_new[ri], g_old[ri]
            for ci in range(max(len(r_new), len(r_old))):
                a = r_new[ci] if ci < len(r_new) else ""
                b = r_old[ci] if ci < len(r_old) else ""
                if str(a).strip() != str(b).strip():
                    bad += 1
        if bad:
            print(f"  ✗ {name}: {bad} 格不同")
            diffs += bad
        else:
            print(f"  ✓ {name}: {len(g_old)} 行逐格一致")
    return diffs
