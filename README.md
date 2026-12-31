# 咨询师运营看板 · Agent Skills

两个可直接复用的 Agent Skill，用来把院内 CRM 的月度报表变成**单文件、可交互、可下钻**的运营分析看板（左侧导航 + 多板块 + 原始数据可查）。

适用于医美／连锁医疗的**现场咨询师**、**网电咨询师**两条线的月度经营分析会；网电那份 skill 同时能出**三方营销渠道**的质量看板。

| Skill | 对象 | 核心口径 | 特色模块 |
|---|---|---|---|
| `现场咨询运营分析报表` | 现场咨询师 | 全院 + 整形双口径 | 客群结构、项目×人矩阵、来源分析（一级/二级媒介） |
| `网电咨询运营分析报表` | 网电咨询师 + 三方渠道 | 全院 + 整形双口径 | 媒介 × 咨询师矩阵、二级来源下钻、三方质量看板（四象限/帕累托/异常） |

> 现场与网电覆盖同一批客户，**数字不可相加**，各自独立成表；三方营销是渠道来源维度，统计口径不同，同样不能相加。

---

## 一、产物长什么样

单文件 HTML（约 300 KB），双击即开，不需要服务器：

- **总览**：5 个 KPI + 环比、三因子归因瀑布、3 月趋势、板块贡献、客群、转化漏斗、风险清单、结论
- **① 咨询师总榜**：可排序、点名字跳画像
- **② 客群结构**：每人 × 新客首次／新客二次／新客／老客，来院／成交／成交率／成交额／人均
- **③ 项目 × 人矩阵**：板块 × 咨询师，色阶热力
- **④ 个人画像**：KPI、项目结构、客群明细、新老客构成
- **⑤ 项目视角**：4 个板块页签，客群拆解 + 咨询师长表
- **⑥ 来源／媒介分析**：一级媒介全景、咨询师 × 媒介矩阵、二级来源下钻
- **⑦ 人效结构**：真人数量、有正业绩人数、前 4 人集中度、累计集中度曲线（全名可横向滚动）
- **⑧ 原始数据**：逐人逐客群明细，可搜索、可导出 CSV
- **⑨ 口径与校验**：数据来源、闭合校验（逐项对账）

---

## 二、环境要求

- Python **3.10+**（仅用标准库 + 生成 Excel 时需要 `openpyxl`）
- 能访问院内 CRM 报表引擎（HTTP，默认 `http://<host>:8080/bmsprd/reportJsp`）
- 不需要浏览器。现场线的全链路脚本可选依赖 Edge + CDP（仅当你要抓浏览器渲染版时）

```bash
pip install openpyxl   # 可选：导出 Excel 用
```

---

## 三、安装

把 `skills/` 下的目录复制进你的 Agent skills 目录（Hermes 默认 `~/.hermes/skills/productivity/`，Windows 为 `%LOCALAPPDATA%\hermes\skills\productivity\`）：

```bash
cp -r skills/* ~/.hermes/skills/productivity/
```

之后 Agent 会自动按 `SKILL.md` 的说明执行。

---

## 四、配置

建一份 `~/.gd-crm/config.json`（Windows：`C:\Users\<你>\.gd-crm\config.json`）：

```json
{
  "host": "10.0.0.10:8080",
  "userid": "你的32位USERID",
  "out_dir": "/path/to/output",
  "ym": ""
}
```

| 字段 | 说明 |
|---|---|
| `host` | CRM 主机:端口，不要带 `http://` |
| `userid` | 登录 CRM 后，任意报表页地址栏里 `userid=` 后面那串 32 位大写十六进制 |
| `out_dir` | 产物目录（会写入 json / html） |
| `ym` | 报表月份，`YYYY-MM`；留空自动使用北京时间最近完整业务日所在月 |

也可以用环境变量覆盖：`GD_CRM_HOST`、`GD_CRM_USERID`、`GD_CRM_OUT`、`GD_CRM_YM`、`GD_CRM_CONFIG`（自定义配置文件路径）。

自检：

```bash
python scripts/gd_config.py
```

---

## 五、跑一条线

### 现场

```bash
cd skills/现场咨询运营分析报表/scripts

# 1) 抓科室表（5 科室 × 月度）
python fetch_level1.py

# 2) 生成看板数据 + HTML
python gd_crm_month.py --ym 2026-11 --prev 2026-10
python build_field_dashboard.py
```

产物：`<out_dir>/现场咨询运营看板_2026-11.html`

### 网电

```bash
cd skills/网电咨询运营分析报表/scripts

python net_fetch.py        # 全院表 + 整形科室 + 4 板块 Level2
python net_dept.py         # Level1/Level2 解析
python net_hist.py         # 按目标月份动态抓历史：满月三期，月中两期同期
python net_media_dim.py    # 媒介 × 咨询师（需先抓 net_media_med 并带 range，或使用 --source-start/--source-end）
python net_build_data.py   # 汇总成 net_dashboard_data.json
python net_media_build.py  # 将已校验同期区间的媒介数据注入看板
python build_net_dashboard.py
```

产物：`<out_dir>/网电咨询运营看板_2026-11.html`

> 仅当现场和网电的实际统计区间完全一致时，才展示「网电 vs 现场」；没有或过期的现场数据不参与比较。

---

## 日期口径和升级（跨月/跨年）

- 所有日期计算统一使用北京时间 UTC+08:00，与电脑或服务器本地时区无关。
- 未指定月份时，默认昨天所在月份；例：2027-01-01 默认统计 2026-12-01 ~ 2026-12-31。显式指定 `GD_CRM_YM=2027-01` 或 `--ym 2027-01` 时，当天暂无完整业务日，脚本停止且不发起 CRM 查询。定时任务须检查退出码，不得继续发送上次产物。
- 历史月份按真实整月；未结月只统计至昨天。完整月的趋势比较三个完整月，部分月份与上月同日对比（上月较短时截到其月末，具体日期写在看板）。
- `*_mtd.py` 的 `--ed` 必须属于目标月份且不超过昨天。留空时历史月份取月末，当月取昨天。
- 网电/现场看板使用抓数时写入的真实区间和取数日期，不会在打开旧 HTML 时自动变更。
- 现有 `~/.gd-crm/config.json` 若仍写死 `ym`（或定时任务写死环境变量），需留空才会自动滚月；明确需要复盘历史月份时才指定。
- 升级后需从源头重抓本期 JSON。旧版 `net_data_raw.json`、`net_dept.json`、`net_hist.json` 和未记录日期的媒介数据无法验证，不允许混用。手工抓取的 `net_media_med.json` 可保存 `"range": {"sdate": "...", "edate": "..."}`，或在解析时用 `--source-start YYYY-MM-DD --source-end YYYY-MM-DD` 声明**真实抓数区间**。不可给旧数据补写新日期。
- 三方营销源 HTML 只能使用月初起连续完整日；仅两个相邻完整月份可使用 `--oct` 做全月环比，月中早报不传。仓库之外的导出程序须同步保证截止到昨天。

离线回归测试（不会连接 CRM）：`python -m unittest discover -s tests -v`。

---

## 六、关键口径（踩过的坑）

- **现场与网电不可相加**：同一客户两边各记一次。整形 11 月现场 362/130、网电 364/131，科室实际只有 362/130。
- **全院版 rpx 忽略 `section`**：`fieldConsultant.rpx` / `netConsultant.rpx` 传任何 section 都返回全院；科室口径只能用 `*Level1.rpx`。
- **网电媒介必须带 `twolevwd`**：`queryReport.jsp?rpx=NetConsultantMediaChannel.rpx&twolevwd=媒介+咨询师`，不带就是渠道占位分组。
- **报表小计行的「成交人数」列有缺陷**：取的是该组最后一个咨询师的值，成交必须逐人相加或用去重列。
- **人数不可跨维度相加**：同一客户会同时出现在多个分类里，金额能闭合、人数不能。

详见各 skill 的 `SKILL.md` 与 `references/`。

---

## 七、脱敏说明

本仓库中的文档示例已脱敏：内网地址、userid、真实姓名与具体金额均替换为占位符或示例值，仅保留结构与比例。**使用时请把 `<你的CRM主机:端口>`、`<你的CRM_USERID>` 换成你自己的配置。**

---

## License

MIT

---

**三方营销质量看板**（网电 skill 内的第二份产物）数据源不同：读的是已导出的**分析报告 HTML**（CRM → 三方营销报表 → 导出报告），不是实时抓 `*.rpx`。

```bash
cd skills/网电咨询运营分析报表/scripts

python sanfang_extract.py --nov "<报告目录>/2026.11/三方营销_质量数据分析Pro_融合版.html" --oct "<报告目录>/2026.10/三方营销媒介分析报告_2026年10月.html" --out "<输出目录>"
python sanfang_build.py  --data "<输出目录>/sanfang_data.json" --out "<输出目录>"
```

产物 `三方营销质量看板_YYYY-MM.html`：9 个板块（总览 / 四象限 / 媒介榜 / 咨询师 / 客群 / 30 天趋势 / 质量诊断 / 原始数据 / 口径）。


## 八、更新流程（本地与仓库保持一致）

**仓库是唯一事实来源，本地 skills 目录是它的镜像。**

```bash
# 0) 动手前先存档
git add -A && git commit -m "chore: 存档"

# 1) 改文件（只改仓库里的 skills/）

# 2) 提交并推送
git add -A && git commit -m "feat: ..."
git push

# 3) 同步到本地 skills 目录（自动校验哈希）
python sync.py

# 4) 只想知道有没有漂移
python sync.py --check
```

`sync.py` 会逐文件比对 sha256，输出「一致 / 不一致」，并在复制后复查；退出码非 0 表示仍有差异。

> 反过来也行：如果你先在本地改了，先把改动搬回仓库再同步，避免两边各改一份。
