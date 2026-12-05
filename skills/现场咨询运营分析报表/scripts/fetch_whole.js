// 抓 CRM 全院汇总报表（wholeHosipitalSummary.rpx）的全部表格。
// 这页是前端 JS 渲染，静态 HTML 里没有数据，必须连 CDP 浏览器取渲染后的 DOM。
// 用法: node fetch_whole.js <url> <out.json> [cdp_endpoint]
//   cdp_endpoint 默认 http://127.0.0.1:9222，也可用环境变量 CDP_ENDPOINT
const { chromium } = require('C:/Users/TJL/.agents/skills/browser-automation/node_modules/playwright');
const fs = require('fs');

const url = process.argv[2];
const out = process.argv[3] || 'D:/DSH/_report_tables.json';
const endpoint = process.argv[4] || process.env.CDP_ENDPOINT || 'http://127.0.0.1:9222';
if (!url) { console.error('用法: node fetch_whole.js <url> [out.json] [cdp_endpoint]'); process.exit(1); }

(async () => {
  const browser = await chromium.connectOverCDP(endpoint);
  const ctx = browser.contexts()[0] || await browser.newContext();
  const page = await ctx.newPage();
  await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 60000 });
  await page.waitForTimeout(2500);

  const tableInfo = await page.evaluate(() => {
    const res = [];
    document.querySelectorAll('table').forEach((t, ti) => {
      const rows = [];
      t.querySelectorAll('tr').forEach(tr => {
        const cells = [...tr.querySelectorAll('td,th')].map(c => ({
          text: (c.innerText || '').trim().replace(/\s+/g, ' ').slice(0, 80),
          cs: c.colSpan, rs: c.rowSpan, cls: c.className
        }));
        rows.push(cells);
      });
      res.push({ index: ti, id: t.id, cls: t.className, rows });
    });
    return res;
  });

  fs.writeFileSync(out, JSON.stringify(tableInfo, null, 2), 'utf8');
  const main = tableInfo.find(t => t.id === 'report1');
  const nums = main ? main.rows.reduce((n, r) => n + r.filter(c => /\d/.test(c.text)).length, 0) : 0;
  console.log(`  [${endpoint}] 抓到 ${tableInfo.length} 张表 → ${out}`);
  if (!main) {
    console.log('  主表 report1: 缺失 ✗');
    process.exit(2);
  }
  console.log(`  主表 report1: ${main.rows.length} 行，${nums} 个含数字的格子`);
  if (main.rows.length < 10) {
    console.log('  ✗ 行数过少，可能取到了空表');
    process.exit(3);
  }
  await page.close();
  process.exit(0);
})().catch(e => { console.error('ERR', String(e).slice(0, 400)); process.exit(1); });
