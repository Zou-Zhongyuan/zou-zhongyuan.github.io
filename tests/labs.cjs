"use strict";
const assert = require("node:assert/strict");
const {chromium} = require("playwright-core");
const {pathToFileURL} = require("node:url");
const path = require("node:path");
const root = process.env.LAB_SITE || pathToFileURL(path.resolve(__dirname,"..") + path.sep).href;

async function exercise(browser,width) {
  const page = await browser.newPage({viewport:{width, height:860}, reducedMotion:"reduce"});
  const errors = [];
  page.setDefaultTimeout(6000);
  page.on("pageerror", error => errors.push(String(error)));
  const go = route => page.goto(new URL(route,root).href, {waitUntil:"domcontentloaded"});
  const click = id => page.locator("#" + id).click();
  const value = id => page.locator("#" + id).textContent();
  const fits = async () => {
    const pixels = await page.evaluate(() => document.documentElement.scrollWidth);
    assert.ok(pixels <= width, page.url() + " overflow " + pixels + " > " + width);
  };

  await go("labs/checkout/index.html");
  await page.locator("#probes button").first().waitFor();
  assert.equal(await value("separated"),"214");
  assert.equal(await page.locator("#pairs rect").count(),216);
  await click("optimal");
  assert.equal(await value("separated"),"216");
  await page.locator('#probes [aria-label="B 拒单"]').click();
  assert.equal(await value("separated"),"214");
  assert.match(await value("advice"),/B 拒单/);
  await click("clear");
  assert.equal(await value("separated"),"0");
  await click("six");
  assert.equal(await value("separated"),"214");
  assert.equal(await page.locator("#trace tbody tr").count(),4);
  assert.match(await value("rarity"),/12 条/);
  for (const opt of await page.locator("#fault option").all()) {
    await page.selectOption("#fault", await opt.getAttribute("value"));
    const n = await page.locator("#trace tbody tr").count();
    assert.ok(n > 0 && n <= 4);
    assert.match(await value("difference"),new RegExp("第 " + n + " 步"));
    assert.equal(await page.locator("#trace td.warn").count(),1);
  }
  assert.equal(await page.locator("#exits tr").count(),10);
  assert.equal(await page.locator("#races tr").count(),4);
  await page.locator("details").evaluateAll(nodes => nodes.forEach(d => d.open=true));
  await fits();

  assert.equal(await value("retry-count"),"126");
  assert.equal(await value("retry-posts"),"67");
  assert.equal(await value("retry-gap"),"10 / 84");
  await page.selectOption("#retry-sdk","square");
  assert.equal(await value("retry-posts"),"59");
  assert.equal(await value("retry-gap"),"13 / 69");
  await page.selectOption("#retry-view","with_policy");
  assert.equal(await value("retry-gap"),"5 / 69");
  assert.deepEqual(await page.locator("#retry-rows tr").evaluateAll(rs=>rs.map(r=>r.dataset.effects)),["0","1","3"]);
  assert.match(await value("report-gc"), /3.54%/);
  const profile = (id, attr) => page.locator('#system-results tr[data-profile="' + id + '"]').getAttribute("data-" + attr);
  assert.equal(await profile("aws_key","max"), "111");
  await page.selectOption("#system-view","receipt");
  assert.equal(await profile("aws_key","max"), "195");
  await page.selectOption("#system-view","executed");
  assert.equal(await profile("node_core","max"), "111");
  assert.equal(await profile("aws_default","min"), "11");
  await page.selectOption("#system-set","custom");
  await click("clear");
  assert.equal(await page.locator('#system-results tr[data-count="0"]').count(),6);
  await page.selectOption("#system-set","all");
  assert.ok(await page.locator("#system-results tr").evaluateAll(rows =>
    rows.every(r => r.dataset.count === r.dataset.max)));
  assert.equal(await value("excess"),"180,913");
  await page.selectOption("#dataset","retail2");
  await page.selectOption("#record-key","label_value_time");
  assert.equal(await value("excess"),"5,270");
  await page.selectOption("#model-view","status_only");
  assert.match(await value("model-contrast"), /207/);
  await fits();

  await page.locator('nav a[href*="boundary"]').click();
  // The heading is static. Wait for the deferred script to build the matrix.
  await page.locator("#matrix button").first().waitFor();
  assert.equal(await value("score"),"26");
  assert.equal(await page.locator("#matrix button").count(),29);
  assert.match(await value("tail"),/244 种/);
  assert.equal(await value("field-score"),"0");
  assert.equal(await page.locator("#field-rows tr").count(),9);
  await click("witness");
  assert.equal(await value("score"),"28");
  await page.locator('[data-suite="best"]').click();
  assert.equal(await value("score"),"28");
  await page.locator('[data-suite="minimum"]').click();
  assert.equal(await value("score"),"29");
  assert.equal(await value("field-score"),"6");
  assert.match(await value("tail"),/4,082,925/);
  await page.locator('[data-mode="allowed"]').click();
  assert.equal(await value("score"),"12");
  assert.equal(await page.locator("#matrix .blind").count(),17);
  await page.locator('[data-suite="upper"]').click();
  assert.equal(await value("score"),"9");
  await page.locator('[data-mode="full"]').click();
  await click("clear");
  assert.equal(await value("score"),"0");
  for (const n of [0,1,50,51,1]) {
    await page.fill("#count",String(n));
    await page.locator("#count").press("Enter");
  }
  assert.equal(await value("score"),"29");
  assert.equal(await page.locator("#suite button").count(),4);
  await page.locator('#suite [aria-label="移除输入 0"]').click();
  assert.equal(await value("score"),"28");
  await page.locator("#matrix button").filter({hasText:/^R10$/}).click();
  assert.match(await value("inspect"),/R10/);
  await page.locator("details").evaluateAll(nodes => nodes.forEach(d => d.open=true));
  await fits();
  await click("transfer-low");
  assert.equal(await value("field-score"),"7");
  await click("transfer-example");
  assert.equal(await value("field-score"),"8");
  await page.selectOption("#field-oracle","exception_bit");
  assert.equal(await value("field-score"),"2");
  await page.selectOption("#field-oracle","guard_alone");
  assert.equal(await value("field-score"),"9");
  await fits();
  for (const [id,count,fail,probe] of [
    ["Jackson","1,239","0 → 0","2"],["DRF","733","3 → 2","1"],
    ["Sphinx","591","1 → 1","91、92、93、94、95"],["Joda","4,157","21 → 0","6、7"],
    ["GCViewer","57","1 → 0","0"]
  ]) {
    await page.selectOption("#native-select",id);
    assert.equal(await value("native-ran"),count);
    assert.equal(await value("native-fails"),fail);
    assert.ok((await value("native-input")).includes(probe));
    await fits();
  }
  await go("projects.html");
  await page.fill("#project-search","49 50 51");
  assert.equal(await page.locator("article:visible").count(),1);
  assert.equal(await page.locator("article:visible").getAttribute("id"),"boundary");
  assert.deepEqual(errors,[]);
  await page.close();
  console.log("Both studies passed at " + width + "px");
}
(async () => {
  const browser = await chromium.launch({channel:"chrome", headless:true});
  try {
    for(const width of [1366,390,320]) await exercise(browser,width);
  } finally {
    await browser.close();
  }
})().catch(error => {console.error(error); process.exitCode=1;});
