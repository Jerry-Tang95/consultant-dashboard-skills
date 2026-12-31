# -*- coding: utf-8 -*-
"""离线回归测试：虚构日期、虚构报表、禁止真实 CRM HTTP。"""
import contextlib
import datetime as dt
import importlib
import io
import json
import os
from pathlib import Path
import runpy
import sys
import tempfile
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs
import warnings

ROOT = Path(__file__).resolve().parents[1]
FIELD = ROOT / "skills" / "现场咨询运营分析报表" / "scripts"
NET = ROOT / "skills" / "网电咨询运营分析报表" / "scripts"
D = dt.date.fromisoformat
MODULES = ("gd_dates", "gd_config", "net_lib", "field_month", "field_mtd",
           "net_mtd", "net_hist", "fetch_level1", "gd_crm_month", "sanfang_extract")


@contextlib.contextmanager
def isolated(skill, today="2027-01-02", ym="2027-01"):
    """两个 skill 可独立安装，分别加载同名模块; 不读取用户配置。"""
    saved = {name: sys.modules.pop(name) for name in MODULES if name in sys.modules}
    sys.path.insert(0, str(skill))
    try:
        with tempfile.TemporaryDirectory() as folder, patch.dict(os.environ, {
            "GD_CRM_CONFIG": str(Path(folder) / "absent.json"),
            "GD_CRM_HOST": "crm.invalid",
            "GD_CRM_USERID": "FAKE",
            "GD_CRM_OUT": folder,
            "GD_CRM_YM": ym,
        }), patch("urllib.request.urlopen", side_effect=AssertionError("禁止真实 HTTP")), \
                contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()), \
                warnings.catch_warnings():
            warnings.simplefilter("ignore", ResourceWarning)
            dates = importlib.import_module("gd_dates")
            with patch.object(dates, "business_today", return_value=D(today)):
                cfg = importlib.import_module("gd_config")
                lib = importlib.import_module("net_lib")
                yield dates, cfg, lib, Path(folder)
    finally:
        sys.path.pop(0)
        for name in MODULES:
            sys.modules.pop(name, None)
        sys.modules.update(saved)


def values(window):
    return tuple(str(day) for day in window)


class DateRules(unittest.TestCase):
    def test_copies_match(self):
        for name in ("gd_dates.py", "gd_config.py", "net_lib.py"):
            self.assertEqual((FIELD / name).read_bytes(), (NET / name).read_bytes())

    def test_month_first_skips_explicit_new_month(self):
        for skill in (FIELD, NET):
            for day in ("2027-01-01", "2027-02-01", "2028-03-01"):
                with self.subTest(skill=skill.name, day=day), isolated(skill, day, day[:7]) as (dates, cfg, nb, _):
                    with self.assertRaisesRegex(ValueError, "暂无完整业务日"):
                        dates.report_window(day[:7], today=D(day))
                    with self.assertRaisesRegex(ValueError, "暂无完整业务日"):
                        nb.fetch("fake", "fake")

    def test_default_new_year_previous_month(self):
        for skill in (FIELD, NET):
            with isolated(skill, "2027-01-01", "") as (_, cfg, nb, _):
                self.assertEqual(cfg.cfg()["ym"], "2026-12")
                self.assertEqual(parse_qs(nb._month_params("2026-12"))["edate"], ["2026-12-31"])

    def test_date_windows_all_days_across_two_years(self):
        for skill in (FIELD, NET):
            with isolated(skill) as (dates, _, _, _):
                current = D("2027-01-01")
                until = D("2029-01-01")
                while current < until:
                    ym = current.isoformat()[:7]
                    if current.day == 1:
                        with self.assertRaises(ValueError):
                            dates.report_window(ym, today=current)
                    else:
                        start, end = dates.report_window(ym, today=current)
                        self.assertEqual(start, current.replace(day=1))
                        self.assertEqual(end, current - dt.timedelta(days=1))
                    p = dates.previous_month(ym)
                    self.assertEqual(dates.report_window(p, today=current)[1], dates.month_end(p))
                    current += dt.timedelta(days=1)

    def test_january_second(self):
        with isolated(NET) as (dates, _, _, _):
            self.assertEqual(values(dates.report_window("2027-01")), ("2027-01-01", "2027-01-01"))

    def test_leap_and_non_leap_february(self):
        with isolated(NET, "2029-01-01", "2028-02") as (dates, _, _, _):
            self.assertEqual(values(dates.report_window("2028-02")), ("2028-02-01", "2028-02-29"))
            self.assertEqual(values(dates.report_window("2027-02")), ("2027-02-01", "2027-02-28"))

    def test_future_and_invalid_dates(self):
        with isolated(NET) as (dates, _, _, _):
            for ym in ("2027-02", "2027-13", "2027-1", "nope"):
                with self.subTest(ym=ym), self.assertRaises(ValueError):
                    dates.report_window(ym)
            for ed in (0, 2, 32):
                with self.subTest(ed=ed), self.assertRaises(ValueError):
                    dates.report_window("2027-01", end_day=ed)

    def test_beijing_midnight_independent_of_host_timezone(self):
        # business_today was mocked in isolated(), so restore original for this test.
        spec = importlib.util.spec_from_file_location("gd_dates_clock_test", NET / "gd_dates.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        self.assertEqual(mod.business_today(dt.datetime.fromisoformat("2026-12-31T15:59:59+00:00")), D("2026-12-31"))
        self.assertEqual(mod.business_today(dt.datetime.fromisoformat("2026-12-31T16:00:00+00:00")), D("2027-01-01"))

    def test_invalid_explicit_mtd_date(self):
        with isolated(FIELD, "2027-01-15") as (dates, _, _, _):
            for ed in ("2026-12-31", "2027-01-15", "2027-02-01"):
                with self.subTest(ed=ed), self.assertRaises(ValueError):
                    dates.mtd_windows("2027-01", ed)

    def test_historical_mtd_defaults_month_end(self):
        with isolated(FIELD, "2027-04-10", "2027-02") as (dates, _, _, _):
            cur, prev = dates.mtd_windows("2027-02")
            self.assertEqual(values(cur), ("2027-02-01", "2027-02-28"))
            self.assertEqual(values(prev), ("2027-01-01", "2027-01-28"))

    def test_mtd_clips_short_previous_month(self):
        with isolated(NET, "2028-03-31", "2028-03") as (dates, _, _, _):
            cur, prev = dates.mtd_windows("2028-03")
            self.assertEqual(values(cur), ("2028-03-01", "2028-03-30"))
            self.assertEqual(values(prev), ("2028-02-01", "2028-02-29"))

    def test_full_month_history_uses_actual_month_ends(self):
        with isolated(FIELD, "2027-04-01", "2027-03") as (dates, _, _, _):
            self.assertEqual([values(w) for w in dates.trend_windows("2027-03")], [
                ("2027-01-01", "2027-01-31"), ("2027-02-01", "2027-02-28"),
                ("2027-03-01", "2027-03-31")])

    def test_full_february_history_uses_full_longer_previous_month(self):
        with isolated(FIELD, "2027-03-01", "2027-02") as (dates, _, _, _):
            self.assertEqual([values(w) for w in dates.trend_windows("2027-02")], [
                ("2026-12-01", "2026-12-31"), ("2027-01-01", "2027-01-31"),
                ("2027-02-01", "2027-02-28")])

    def test_partial_history_across_year(self):
        with isolated(NET, "2027-01-05") as (dates, _, _, _):
            self.assertEqual([values(w) for w in dates.trend_windows("2027-01")],
                             [("2026-12-01", "2026-12-04"), ("2027-01-01", "2027-01-04")])

    def test_params_all_four_date_fields(self):
        for skill in (FIELD, NET):
            with isolated(skill, "2027-01-05") as (_, cfg, nb, _):
                for ym, eday, expected in (("2026-12", 4, "2026-12-04"), ("2027-01", None, "2027-01-04")):
                    q = parse_qs(nb._month_params(ym, eday))
                    for key, val in (("sdate", ym+"-01"), ("edate", expected), ("ym", ym), ("years", ym[:4])):
                        self.assertEqual(q[key], [val])
                    self.assertEqual(nb._month_params(ym, eday), cfg.params(ym, eday))

    def test_malformed_saved_range(self):
        with isolated(NET) as (dates, _, _, _):
            for period in ({"sdate": "2027-01-01", "edate": "2026-12-31"},
                           {"sdate": "2027-01-01", "edate": "2027-02-01"},
                           {"sdate": "2026-12-02", "edate": "2026-12-31"}):
                with self.subTest(period=period), self.assertRaises(ValueError):
                    dates.validate_range(period)


class ScriptIntegration(unittest.TestCase):
    def test_both_mtd_scripts_skip_before_any_fetch(self):
        for skill, name in ((FIELD, "field_mtd"), (NET, "net_mtd")):
            with isolated(skill, "2027-01-01") as (_, _, _, folder):
                mod = importlib.import_module(name)
                with patch.object(mod, "fetch") as fetch, patch.object(sys, "argv", [name, "--ym", "2027-01", "--out", str(folder)]):
                    with self.assertRaises(SystemExit):
                        mod.main()
                    fetch.assert_not_called()
                    self.assertFalse(list(folder.glob("*.html")))

    def test_both_mtd_scripts_write_real_window(self):
        for skill, name in ((FIELD, "field_mtd"), (NET, "net_mtd")):
            with isolated(skill, "2027-01-05") as (_, _, _, folder):
                mod = importlib.import_module(name)
                with patch.object(mod, "fetch", return_value={}) as fetch, patch.object(sys, "argv", [name, "--ym", "2027-01", "--out", str(folder)]):
                    mod.main()
                    self.assertEqual([c.args for c in fetch.call_args_list], [("2027-01", 1, 4), ("2026-12", 1, 4)])
                html = next(folder.glob("*.html")).read_text(encoding="utf-8")
                self.assertIn("2027-01-01 ~ 2027-01-04", html)
                self.assertIn("2026-12-01 ~ 2026-12-04", html)

    def test_field_month_first_skips(self):
        with isolated(FIELD, "2027-01-01") as (_, _, _, folder):
            mod = importlib.import_module("field_month")
            with patch.object(mod, "fetch") as fetch, patch.object(sys, "argv", ["field_month", "--ym", "2027-01", "--out", str(folder)]):
                with self.assertRaises(SystemExit):
                    mod.main()
                fetch.assert_not_called()

    def test_field_month_full_window_and_cohort_keys(self):
        with isolated(FIELD, "2027-04-01", "2027-03") as (_, _, _, folder):
            mod = importlib.import_module("field_month")
            with patch.object(mod, "fetch", return_value=([], [])) as fetch, patch.object(sys, "argv", ["field_month", "--ym", "2027-03", "--out", str(folder)]):
                mod.main()
            ranges = {(c.args[-2], c.args[-1]) for c in fetch.call_args_list}
            self.assertEqual(ranges, {("2027-03", 31), ("2027-02", 28), ("2027-01", 31)})
            data = json.loads((folder / "dashboard_data.json").read_text(encoding="utf-8"))
            self.assertEqual(list(data["whole_cohort_hist"]), ["2027-02", "2027-03"])
            self.assertEqual(data["whole_hist"]["ranges"][1]["edate"], "2027-02-28")

    def test_legacy_full_month_entrypoint_rejects_partial(self):
        with isolated(FIELD, "2027-01-02") as (_, _, _, _):
            old = importlib.import_module("gd_crm_month")
            with self.assertRaises(ValueError):
                old.ym_bounds("2027-01")
            self.assertEqual(old.ym_bounds("2026-12"), ("2026-12-01", "2026-12-31", "2026-12"))

    def test_field_level1_url_year_and_window(self):
        with isolated(FIELD, "2027-02-01") as (_, _, _, _):
            f = importlib.import_module("fetch_level1")
            q = parse_qs(f.build_url("PLASTIC", "2027-01-01", "2027-01-31", "2027-01").split("?")[1])
            self.assertEqual(q["years"], ["2027"])
            with self.assertRaises(ValueError):
                f.build_url("PLASTIC", "2027-01-01", "2027-02-01", "2027-01")

    def test_net_history_no_hardcoded_months(self):
        with isolated(NET, "2027-01-05") as (_, _, _, folder):
            hist = importlib.import_module("net_hist")
            with patch.object(hist, "fetch_month", return_value=([["1", "1", "100", "10", "10"]], [["合计", "合计"]])) as fetch:
                hist.main()
            self.assertEqual([c.args for c in fetch.call_args_list], [("2026-12", 4), ("2027-01", 4)])
            data = json.loads((folder / "net_hist.json").read_text(encoding="utf-8"))
            self.assertEqual(data["months"], ["2026-12", "2027-01"])

    def test_net_pipeline_from_mocked_reports_and_stale_range_rejected(self):
        with isolated(NET, "2027-01-05") as (_, _, nb, folder):
            def fake_fetch(rpx, form, extra="", **kwargs):
                if rpx == "netConsultant.rpx":
                    return ([["1", "1", "100", "10", "10"]]*2, [["测试", "合计"], ["合计", "合计"]])
                return ([["测试", "合计", "1", "1", "100", "10", "10"],
                         ["合计", "合计", "1", "1", "100", "10", "10"]], [])
            with patch.object(nb, "fetch", side_effect=fake_fetch):
                runpy.run_path(str(NET/"net_fetch.py"), run_name="__main__")
                runpy.run_path(str(NET/"net_dept.py"), run_name="__main__")
                runpy.run_path(str(NET/"net_hist.py"), run_name="__main__")
            # Legacy field JSON with incorrect period must not contaminate today's dashboard.
            (folder/"dashboard_data.json").write_text(json.dumps({"range":{"sdate":"2026-12-01","edate":"2026-12-31"}}))
            runpy.run_path(str(NET/"net_build_data.py"), run_name="__main__")
            data = json.loads((folder/"net_dashboard_data.json").read_text(encoding="utf-8"))
            self.assertEqual(data["meta"]["range"], {"sdate":"2027-01-01","edate":"2027-01-04"})
            self.assertEqual(data["shi_total"], {})
            runpy.run_path(str(NET/"build_net_dashboard.py"), run_name="__main__")
            html = (folder/"网电咨询运营看板_2027-01.html").read_text(encoding="utf-8")
            self.assertNotIn("new Date().getDate()", html)
            self.assertIn('"edate":"2027-01-04"', html)
            bad = folder/"net_hist.json"
            data = json.loads(bad.read_text(encoding="utf-8"))
            data["ranges"][0]["edate"] = "2026-12-31"
            bad.write_text(json.dumps(data), encoding="utf-8")
            with self.assertRaisesRegex(SystemExit, "历史趋势区间不匹配"):
                runpy.run_path(str(NET/"net_build_data.py"), run_name="__main__")

    def test_media_source_provenance_required(self):
        with isolated(NET, "2027-01-05") as (_, _, _, folder):
            raw = folder / "net_media_med.json"
            raw.write_text(json.dumps({"main": [], "left": []}), encoding="utf-8")
            with patch.object(sys, "argv", ["net_media_dim.py"]):
                with self.assertRaises(SystemExit):
                    runpy.run_path(str(NET / "net_media_dim.py"), run_name="__main__")
            self.assertFalse((folder / "net_media_people.json").exists())
            with patch.object(sys, "argv", ["net_media_dim.py", "--source-start", "2026-12-01",
                                            "--source-end", "2026-12-31"]):
                with self.assertRaises(SystemExit):
                    runpy.run_path(str(NET / "net_media_dim.py"), run_name="__main__")
            with patch.object(sys, "argv", ["net_media_dim.py", "--source-start", "2027-01-01",
                                            "--source-end", "2027-01-04"]):
                runpy.run_path(str(NET / "net_media_dim.py"), run_name="__main__")
            output = json.loads((folder / "net_media_people.json").read_text(encoding="utf-8"))
            self.assertEqual(output["range"], {"sdate": "2027-01-01", "edate": "2027-01-04"})

    def test_field_builder_persisted_window_and_rejects_legacy_history(self):
        with isolated(FIELD, "2027-04-01", "2027-03") as (_, _, _, folder):
            mod = importlib.import_module("field_month")
            with patch.object(mod, "fetch", return_value=([], [])), patch.object(sys, "argv", ["field_month", "--ym", "2027-03", "--out", str(folder)]):
                mod.main()
            runpy.run_path(str(FIELD / "build_field_dashboard.py"), run_name="__main__")
            html = (folder/"现场咨询运营看板_2027-03.html").read_text(encoding="utf-8")
            self.assertIn("2027-03-01 ~ 2027-03-31", html)
            self.assertIn("02-01~02-28", html)
            f = folder/"dashboard_data.json"
            data = json.loads(f.read_text(encoding="utf-8"))
            del data["whole_hist"]["ranges"]
            f.write_text(json.dumps(data), encoding="utf-8")
            with self.assertRaisesRegex(SystemExit, "缺少有效的统计区间"):
                runpy.run_path(str(FIELD / "build_field_dashboard.py"), run_name="__main__")

    def test_sanfang_invalid_and_non_contiguous_ranges(self):
        with isolated(NET, "2027-01-05") as (_, _, _, _):
            s = importlib.import_module("sanfang_extract")
            for days in ([], ["2027-01-01", "2027-01-03"], ["2027-01-01", "2027-01-01"], ["2027-01-01", "2027-01-05"]):
                with self.subTest(days=days), self.assertRaises(ValueError):
                    s.daily_range([{"date": x} for x in days])
            self.assertEqual(values(s.daily_range([{"date": "2027-01-01"}, {"date": "2027-01-02"}])),
                             ("2027-01-01", "2027-01-02"))

    def test_sanfang_requires_adjacent_full_months(self):
        with isolated(NET) as (_, _, _, _):
            s = importlib.import_module("sanfang_extract")
            s.validate_comparison((D("2026-12-01"), D("2026-12-31")), (D("2026-11-01"), D("2026-11-30")))
            for cur, prev in (
                (("2027-01-01", "2027-01-01"), ("2026-12-01", "2026-12-31")),
                (("2026-12-01", "2026-12-31"), ("2026-10-01", "2026-10-31")),
            ):
                with self.assertRaises(ValueError):
                    s.validate_comparison(tuple(map(D, cur)), tuple(map(D, prev)))

    def test_net_template_guards_missing_field_compare(self):
        """现场线缺数据/区间不一致时 shi_total 为空，校验表的双线行不能拼出 NaN。"""
        tpl = (NET / "net_template.html").read_text(encoding="utf-8")
        self.assertNotIn("'网电 + 现场 ≠ 科室业绩（不可相加）', fmt(T.revenue)", tpl)
        self.assertIn("(D.shi_total&&D.shi_total.revenue) ? fmt(T.revenue)+' + '+fmt(D.shi_total.revenue) : '—'", tpl)


if __name__ == "__main__":
    unittest.main()
