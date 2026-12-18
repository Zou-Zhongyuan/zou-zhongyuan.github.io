"use strict";
const {mutants, reference, suites, modes, sensitivity} = BOUNDARY;
const $ = id => document.getElementById(id);
const choices = {...suites, best:[1,50,51]};
const format = n => n.toLocaleString("en-US");
const describe = ([allowed, left, full]) => [allowed ? "允许" : "拒绝", "余 " + left, full ? "满额" : "未满"].join(" / ");
let selected = new Set(suites.upper);
let mode = "full";
let current = "L6";
const buttons = new Map();
const fullDiffs = m => Object.keys(m.diffs).map(Number);
function detect(m) {
  const visible = fullDiffs(m).filter(x => mode === "full" || m.diffs[x][0] !== reference[x][0]);
  const hits = visible.filter(x => selected.has(x));
  return {visible, hits, status:hits.length ? "检出" : visible.length ? "漏检" : "不可见"};
}
function choose(values) {
  selected = new Set(values);
  render();
}
function add(x) {
  if (!Number.isInteger(x) || x < 0 || x > 100) return;
  selected.add(x);
  render();
}
for (const m of mutants) {
  const b = document.createElement("button");
  b.textContent = m.id;
  b.onclick = () => { current = m.id; render(); };
  $("matrix").append(b);
  buttons.set(m.id, b);
}
for (const b of $("presets").children) b.onclick = () => choose(choices[b.dataset.suite]);
for (const b of $("modes").children) b.onclick = () => { mode = b.dataset.mode; render(); };
$("clear").onclick = () => choose([]);
$("add").onsubmit = e => {
  e.preventDefault();
  add($("count").valueAsNumber);
  $("count").value = "";
  $("count").focus();
};

function inspect(m, {hits, visible, status}) {
  const x = hits[0] ?? visible[0] ?? fullDiffs(m)[0];
  const title = document.createElement("strong");
  title.textContent = m.id + " · " + status;
  const code = document.createElement("code");
  code.textContent = m.original + " → " + m.expression;
  const example = document.createElement("div");
  example.textContent = "输入 " + x + "　原结果为 " + describe(reference[x]) + "，变异后为 " + describe(m.diffs[x]) + "。";
  const note = document.createElement("div");
  note.textContent = !visible.length ? "允许标志没有变化。切换到全部返回值才能观察差异。" :
    hits.length ? "当前有 " + hits.length + " 个输入检出本类变异。" : "共有 " + visible.length + " 个输入能检出本类变异，当前均未选中。";
  $("inspect").replaceChildren(title, code, example, note);
  const witness = $("witness");
  witness.disabled = !!hits.length;
  witness.textContent = hits.length ? "已检出 " + m.id : !visible.length ? "检查全部字段" : "补入 " + x;
  witness.onclick = () => {
    if (!visible.length) {
      mode = "full";
      render();
    } else add(x);
  };
}

function histogram(score, baseline) {
  const total = BigInt(baseline.total);
  let tail = 0n;
  const bars = [], counts = [];
  for (let i=0; i<=mutants.length; i++) {
    const count = BigInt(baseline.histogram[i] || 0);
    if (i >= score) tail += count;
    const pct = 100 * Number(count) / Number(total);
    const share = pct && pct < .01 ? "＜0.01%" : pct.toFixed(2) + "%";
    const bar = document.createElement("div");
    bar.title = i + " 类 · " + format(count) + " 组 · " + share;
    bar.className = count === 0n ? "zero" : i === score ? "active" : "";
    bar.style.height = pct + "%";
    bars.push(bar);
    if (count) counts.push("<tr><td>" + i + "</td><td style='overflow-wrap:anywhere'>" +
      format(count) + "</td><td>" + share + "</td></tr>");
  }
  $("hist").replaceChildren(...bars);
  $("hist-caption").textContent = "随机选取 " + selected.size + " 个输入";
  $("mean").textContent = "期望 " + baseline.expected.toFixed(2) + " 类";
  $("freq").innerHTML = counts.join("");
  $("tail").textContent = "共有 " + format(total) + " 种组合，其中 " + format(tail) +
    " 种能检出至少 " + score + " 类。最优得分为 " + baseline.best + " 类。";
}
function render() {
  let score = 0;
  for (const m of mutants) {
    const result = detect(m);
    const button = buttons.get(m.id);
    if (m.id === current) inspect(m, result);
    if (result.hits.length) score++;
    button.className = result.hits.length ? "" : result.visible.length ? "miss" : "blind";
    button.setAttribute("aria-pressed", String(current === m.id));
    button.title = m.id + " " + m.label + " · " + result.status;
    button.setAttribute("aria-label", button.title);
  }
  const values = [...selected].sort((a,b)=>a-b);
  for (const b of $("presets").children) b.setAttribute("aria-pressed", String(values.join() === choices[b.dataset.suite].join()));
  for (const b of $("modes").children) b.setAttribute("aria-pressed", String(mode === b.dataset.mode));
  $("suite").replaceChildren(...values.map(x => {
    const b = document.createElement("button");
    b.textContent = x + " ×";
    b.setAttribute("aria-label", "移除输入 " + x);
    b.onclick = () => {
      const index = values.indexOf(x);
      selected.delete(x);
      render();
      ($("suite").children[Math.min(index,selected.size-1)] ?? $("count")).focus();
    };
    return b;
  }));
  if (!selected.size) $("suite").textContent = "尚未选择输入";
  const {detectable, random} = modes[mode];
  const baseline = random[selected.size];
  $("score").textContent = score;
  $("summary").innerHTML = "类变异被检出<br>" + selected.size + " 个输入 · " +
    (detectable - score) + " 类漏检 · " + (mutants.length - detectable) + " 类不可见";
  $("comparison").textContent = "同样选 " + selected.size + " 个输入，最多能检出 " + baseline.best + " 类";
  $("finding").textContent = mode === "allowed" ? "即使测遍所有输入，也只能检出 12 类。余量与满额标志的错误都被隐藏了。" :
    score === mutants.length ? "这组输入覆盖了所有纳入的变异。范围之外的错误仍可能逃过检查。" :
    "随机选取的期望为 " + baseline.expected.toFixed(2) + " 类。试着点选一格橙色变异，补入能检出它的输入。";
  histogram(score, baseline);
}
function row(values) {
  const tr = document.createElement("tr");
  for (const x of values) tr.insertCell().textContent = x;
  return tr;
}
for (const id of ["L6","L5","U1","U7"]) {
  const m = mutants.find(m => m.id === id);
  $("examples").append(row([m.id,m.original.replace("limit","50"),m.expression.replace("limit + 1","51").replace("limit","50"),fullDiffs(m)[0]]));
}
for (const s of sensitivity) {
  $("sensitivity").append(row([s.limit,"0 – " + s.domain_max,s.upper + " / " + s.classes,s.random3.toFixed(2)]));
}
render();
