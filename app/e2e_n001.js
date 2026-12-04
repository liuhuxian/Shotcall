const fs = require('fs');
const path = require('path');
const { chromium } = require(process.env.PW_CORE);

const BASE = process.env.BASE_URL;
const P = process.env.E2E_PROJECT;
const CHROME = process.env.PW_CHROMIUM;

function ok(cond, msg) {
  if (!cond) throw new Error(msg);
}
async function waitApp(page) {
  await page.waitForFunction(() => {
    const el = document.querySelector('#ctxbar');
    return el && el.innerText.includes('N001');
  }, { timeout: 12000 });
  await page.waitForFunction(() => {
    const el = document.querySelector('#pageBody');
    return el && el.innerText.includes('N001');
  }, { timeout: 12000 });
}

(async () => {
  const browser = await chromium.launch({
    headless: true, executablePath: CHROME, args: ['--no-sandbox', '--disable-crash-reporter'],
  });
  const page = await browser.newPage({ viewport: { width: 1600, height: 1000 } });
  const pageErrors = []; const consoles=[];
  page.on('pageerror', e => pageErrors.push(String(e.message || e)));
  page.on('console', m => consoles.push(m.type()+': '+m.text()));

  // 1) 冷启动 URL + N001 + stage 文案
  await page.goto(BASE + '/', { waitUntil: 'domcontentloaded' });
  await waitApp(page);
  let u = new URL(page.url());
  ok(u.searchParams.get('scene') === 'N001', 'URL 缺 scene=N001，实际 ' + page.url());
  ok((u.searchParams.get('tab') || '') !== 'stages', '默认不应回 stages');
  let body = await page.locator('body').innerText();
  ok(body.includes('N001'), '首屏没有 N001');
  ok(body.includes('已拆镜'), 'N001 进度不是已拆镜');
  ok(!body.includes('已出片'), 'N001 假“已出片”仍在');
  ok(body.includes('表演 v'), '场次页没有 acting 版本');
  ok(body.includes('已通过 1/8'), '场次卡没有按 reviewState 显示 1/8');

  // 2) 生成台 gate：S020 revise -> 提交 disabled
  await page.getByRole('button', { name: '生成台', exact: true }).click();
  await page.waitForTimeout(1200);
  body = await page.locator('body').innerText();
  ok(body.includes('SC01-S020') || body.includes('U002'), '生成台没有 gate 原因');
  const submit = page.locator('button', { hasText: '提交生成' }).first();
  ok(await submit.count() > 0, '没有提交按钮');
  ok(await submit.isDisabled(), 'gate 红时提交按钮仍可用');

  // 2b) 取消勾选红单元，只提交其余单元 -> 200（fake）
  await page.waitForFunction(() => GEN.gate && (GEN.gate.units || []).length === 5, { timeout: 12000 });
  const cbIndex = await page.evaluate(() => {
    const boxes = [...document.querySelectorAll('input[type=checkbox]')];
    return boxes.findIndex(b => {
      const row = b.closest('div[style*="border-radius:9px"]');
      return row && row.innerText.includes('U002');
    });
  });
  ok(cbIndex >= 0, '找不到 U002 的勾选框');
  await page.locator('input[type=checkbox]').nth(cbIndex).click();
  await page.waitForFunction(() => GEN.gate && GEN.gate.canSubmit === true, { timeout: 12000 });
  ok(!(await page.locator('button', { hasText: '提交生成' }).first().isDisabled()), '只勾绿/黄单元时提交仍被禁用');
  const submitStatus = [];
  page.on('response', r => { if (r.url().includes('/api/gen/submit')) submitStatus.push(r.status()); });
  await page.locator('button', { hasText: '提交生成' }).first().click();
  await page.waitForTimeout(1500);
  ok(submitStatus.includes(200), '只勾绿/黄单元提交未返回 200：' + submitStatus.join(','));

  // 3) 刷新/后退保留镜头上下文
  await page.getByRole('button', { name: '镜头', exact: true }).click();
  await page.waitForTimeout(1200);
  const row = page.locator('tr').filter({ hasText: 'SC01-S050' }).first();
  ok(await row.count() > 0, '镜头页没有 S050');
  await row.click();
  await page.waitForTimeout(600);
  u = new URL(page.url());
  ok(u.searchParams.get('tab') === 'shots', '镜头页未写 tab=shots');
  ok(u.searchParams.get('shot') === 'SC01-S050', '镜头页未写 shot=SC01-S050');
  await page.reload({ waitUntil: 'domcontentloaded' });
  await waitApp(page);
  body = await page.locator('body').innerText();
  if (!body.includes('SC01-S050')) {
    console.error('RELOAD STATE:', await page.evaluate(()=>({tab:state.tab,scene:state.scene,shot:state.shot,url:location.href})));
    console.error('RELOAD ERRORS:', pageErrors.join(' | '));
    console.error('CONSOLES:', consoles.slice(-10).join(' | '));
    console.error('RELOAD BODY:', body.slice(0, 1000));
  }
  ok(body.includes('SC01-S050'), '刷新后丢失当前镜');
  await page.goBack({ waitUntil: 'domcontentloaded' });
  await page.waitForTimeout(800);
  ok(page.url().startsWith(BASE), '浏览器后退离开了应用');

  // 4) N002 单元接口失败：不显示 N001 单元
  await page.getByRole('button', { name: '生成台', exact: true }).click();
  await page.waitForTimeout(900);
  await page.route('**/api/gen/units?scene=N002', r => r.abort('failed'));
  await page.getByText('N002', { exact: true }).first().click();
  await page.waitForTimeout(1200);
  body = await page.locator('body').innerText();
  ok(!body.includes('U001'), 'N002 失败时仍显示 N001 的 U001');
  ok(body.includes('读取') || body.includes('失败') || body.includes('重试'), 'N002 失败没有错误态');
  await page.unroute('**/api/gen/units?scene=N002');

  // 5) boot /api/scenes 失败 -> 错误面板
  const page2 = await browser.newPage({ viewport: { width: 1200, height: 800 } });
  await page2.route('**/api/scenes*', r => r.abort('failed'));
  await page2.goto(BASE + '/', { waitUntil: 'domcontentloaded' });
  await page2.waitForTimeout(1200);
  body = await page2.locator('body').innerText();
  ok(body.includes('无法读取') || body.includes('读取项目') || body.includes('重试'), '启动失败没有错误面板');
  await page2.close();

  // 6) 校验页进入即请求 skills
  const skillsReqs = [];
  page.on('request', r => { if (r.url().includes('/api/skills/status')) skillsReqs.push(r.url()); });
  await page.getByRole('button', { name: '校验', exact: true }).click();
  await page.waitForTimeout(1500);
  ok(skillsReqs.length > 0, '校验页没有请求 /api/skills/status');
  body = await page.locator('body').innerText();
  ok(!body.includes('读取中…'), '校验页仍永久读取中');

  // 7) acting 变更 -> 场次待复核，生成台 disabled
  fs.writeFileSync(path.join(P, '08-镜头规划/N001/acting-v004.md'), '# changed by e2e\n', 'utf8');
  await page.goto(BASE + '/?scene=N001&tab=scenes', { waitUntil: 'domcontentloaded' });
  await waitApp(page);
  body = await page.locator('body').innerText();
  if (!(body.includes('待复核') || body.includes('需复核'))) console.error('ACT BODY:', body.slice(0, 1600));
  ok(body.includes('待复核') || body.includes('需复核'), 'acting 变更后场次没有待复核');
  ok(!body.includes('已通过 1/8'), '场次卡仍按旧 approval 显示通过');
  await page.getByRole('button', { name: '生成台', exact: true }).click();
  await page.waitForTimeout(1200);
  const submit2 = page.locator('button', { hasText: '提交生成' }).first();
  ok(await submit2.isDisabled(), '场次待复核时提交仍可用');

  // 8) 首帧 SC 生成 -> 候选 -> 采用
  await page.getByRole('button', { name: '首帧', exact: true }).click();
  const ff = page.getByRole('button', { name: '出首帧' }).first();
  try { await ff.waitFor({ timeout: 12000 }); }
  catch (e) {
    console.error('FIRST BODY:', (await page.locator('#pageBody').innerText()).slice(0, 1200));
    console.error('PAGEERRORS:', pageErrors.join(' | '));
    throw new Error('没有出首帧按钮');
  }
  await ff.click();
  await page.waitForTimeout(6500);
  body = await page.locator('body').innerText();
  ok(body.includes('e2e.png') || body.includes('采用'), '首帧候选没有出现');
  const adopt = page.getByRole('button', { name: '采用', exact: true }).first();
  if (!(await adopt.count() > 0)) {
    console.error('ADOPT BODY:', (await page.locator('#pageBody').innerText()).slice(0, 1800));
  }
  ok(await adopt.count() > 0, '没有首帧采用按钮');
  await adopt.click();
  await page.waitForTimeout(800);
  body = await page.locator('body').innerText();
  ok(body.includes('已采用'), '首帧采用后没有已采用');

  // 9) 旧 SH001 只展示，不自动采用
  ok(body.includes('旧档'), '首帧页没有旧档展示');

  ok(pageErrors.length === 0, '页面异常：' + pageErrors.join(' | '));
  await browser.close();
  console.log('e2e n001 ok');
})().catch(e => { console.error('E2E FAIL: ' + e.message); process.exit(1); });
