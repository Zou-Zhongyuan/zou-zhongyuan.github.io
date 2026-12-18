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
  renderField(values);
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

// The fixture comparison and the export function have separate observables.
// They share the selected integers, never the interpretation of a return value.
const field = BOUNDARY_FIELD;
const commonCases = field.cases.filter(c => c.domain[0] === 0 && c.domain[1] === 100);
const fieldPresets = [
  [$("transfer-reset"), choices.upper],
  [$("transfer-best"), choices.best],
  [$("transfer-low"), [0,1,2]],
  [$("transfer-example"), field.triples.examples[0]]
];
const fieldNames = {
  9652: "Coconut · 简写", 24133: "Sphinx", 30754: "mypy", 38782: "Django REST",
  39931: "Buildbot", 41949: "Coconut · 括号", 45135: "Pokémon Go Bot",
  49187: "Zulip", 64687: "Read the Docs"
};
const planNames = {
  pre:"改前阈值", pre_neighbors:"改前阈值与邻点", pre_window:"改前三点平移",
  post:"改后阈值", post_neighbors:"改后阈值与邻点", post_window:"改后三点平移"
};

function randomHit(size, distinguishing) {
  // Probability of at least one witness in a uniform subset without replacement.
  let miss = 1;
  for (let i=0; i<size && miss>0; i++) miss *= (101 - distinguishing - i) / (101 - i);
  return 1 - miss;
}

function renderField(values) {
  const oracle = $("field-oracle").value;
  for (const [button, inputs] of fieldPresets) {
    button.setAttribute("aria-pressed", String(inputs.join() === values.join()));
  }
  let score = 0, expectation = 0, full = 0;
  const table = commonCases.map(c => {
    const witnesses = c.differences[oracle];
    const hit = witnesses.some(n => selected.has(n));
    if (hit) score++;
    if (c.differences.observed.some(n => selected.has(n))) full++;
    expectation += randomHit(values.length, witnesses.length);
    const status = hit ? "已区分" : witnesses.length ? "未区分" : "全域相同";
    const tr = row(["", "", status]);
    const link = document.createElement("a");
    link.textContent = fieldNames[c.record];
    link.href = c.commit_url;
    link.title = c.project + " · " + c.function + " · 查看原提交";
    const threshold = document.createElement("span");
    threshold.className = "threshold";
    threshold.textContent = c.thresholds.join(" → ");
    tr.cells[0].append(link,threshold);
    if (!witnesses.length) tr.cells[1].textContent = "—";
    witnesses.forEach((n,i) => {
      if (i) tr.cells[1].append(", ");
      const value = document.createElement(selected.has(n) ? "strong" : "span");
      value.textContent = n;
      tr.cells[1].append(value);
    });
    tr.cells[2].className = hit ? "yes" : witnesses.length ? "no" : "na";
    return tr;
  });
  $("field-rows").replaceChildren(...table);
  $("field-score").textContent = score;
  $("field-preview").textContent = "同一组输入能区分 " + full + " / 9 对历史函数的行为 →";
  $("field-label").textContent = oracle === "guard_alone" ? "真假不同的条件对" :
    oracle === "exception_bit" ? "异常状态不同的函数对" : "行为可区分的函数对";
  const inputs = values.length > 8 ? values.slice(0,6).join(", ") + " … 共 " + values.length + " 个" :
    values.join(", ") || "空集";
  $("field-inputs").textContent = "n ∈ " + (values.length ? "{ " + inputs + " }" : "∅");
  $("field-caption").textContent = {
    observed:"蓝色粗体表示当前选中的差异长度。点击项目名查看上游提交。Coconut 的两次变更分别计数。",
    exception_bit:"只区分正常返回与抛出异常。如果两个版本都抛出异常，即使异常类型不同也视为相同。",
    guard_alone:"直接计算修改前后条件的真假，不考虑程序是否执行到这里。即使条件有差异，函数也可能给出相同结果。"
  }[oracle];
  $("field-baseline").textContent = "从 0 至 100 均匀、不放回地取 " + values.length +
    " 个整数，期望能区分 " + expectation.toFixed(2) + " 对。" +
    (oracle === "observed" && values.length === 3 ?
      "全部 " + format(field.triples.total) + " 组三点中，只有 " + field.triples.best_count +
      " 组能区分 " + field.triples.best + " 对。这是看过结果后得到的上限。" : "");
  const plans = [row(["当前输入",values.length * commonCases.length,score])];
  for (const [key, name] of Object.entries(planNames)) {
    const plan = field.strategies[key];
    plans.push(row([name,plan.budget,plan.hits[oracle]]));
  }
  $("field-plans").replaceChildren(...plans);
}
$("field-oracle").onchange = () => renderField([...selected].sort((a,b)=>a-b));
for (const [button, inputs] of fieldPresets) button.onclick = () => choose(inputs);
$("field-extent").textContent = field.all.projects + " 个项目共 " + field.all.pairs + " 对函数，" +
  format(field.all.paired_inputs) + " 个配对输入，共运行 " + format(2*field.all.paired_inputs) +
  " 次。按各自的测试范围，有 " + field.all.distinguishable.observed + " 对表现出行为差异。" +
  "只看是否抛出异常，就只剩 " + field.all.distinguishable.exception_bit + " 对。";

function javaOverview({development,development_edits,transfer,preferred,paired,alternative,resamples}) {
  const labels = {right_center:"相等与大于", left_center:"小于与相等", flanks:"小于与大于"};
  const pct = x => (100*x).toFixed(1);
  $("java-scope").textContent = "从 ManySStuBs4J 中选取 " + development +
    " 个项目的 " + development_edits + " 处改动作为开发集，按项目平均区分率选出「" +
    labels[preferred] + "」。再用另外 " +
    transfer.projects + " 个项目的 " + format(transfer.n) + " 处比较符修改检验。";
  $("java-caption").textContent = "条长表示各项目区分率的等权平均。括号里是 " +
    format(transfer.n) + " 处修改中能区分的数量。";
  $("java-interval").textContent = "以项目为单位成对重采样 " + format(resamples) +
    " 次，计算两种策略平均区分率之差的 95% 自助法区间。";
  for (const key of ["flanks",preferred,preferred === "right_center" ? "left_center" : "right_center"]) {
    const result = transfer.probes[key];
    const bar = document.createElement("div");
    bar.className = "java-entry" + (key === preferred ? " preferred" : "");
    const title = document.createElement("b");
    title.textContent = labels[key];
    if (key === preferred) {
      const tag = document.createElement("small");
      tag.textContent = "开发集选定";
      title.append(tag);
    }
    const text = document.createElement("span");
    text.textContent = pct(result.macro) + "%（" + format(result.detected) + "）";
    const track = document.createElement("div");
    const fill = document.createElement("i");
    fill.style.width = result.macro * 100 + "%";
    track.append(fill);
    bar.append(title,text,track);
    $("java-bars").append(bar);
  }
  const interval = data => data.bootstrap95.map(pct).join(" 至 ") + " 个百分点";
  $("java-delta").textContent = "相比只测两侧，开发集选定的组合提高 " + pct(paired.difference) +
    " 个百分点，区间为 " + interval(paired) + "。";
  $("java-alternative").textContent = "相对另一个包含相等点的组合，差值为 " + pct(alternative.difference) +
    " 个百分点，区间为 " + interval(alternative) + "。区间跨过零，数据不足以判定应该固定选哪一侧。";
}
javaOverview(field.java);
render();

// These inputs are additional witnesses outside the upstream suite counts.
const nativeNotes = {
  Jackson: ["查询参数注解，索引", "ArrayIndexOutOfBoundsException", "null",
    "沿用原构建配置对 failing 目录的排除。历史快照依赖已不可用，两版都换为相应的正式版。"],
  DRF: ["表单中同一字段的值数量", "[]", "['a']",
    "上游的单值列表回归测试由失败变为通过。另两项失败涉及旧版 Markdown 和解释器报错文本。"],
  Sphinx: ["单行字节数", "行过长警告", "无警告",
    "单独运行旧版检查脚本，核验的是规则改变。每版有一项 namedtuple 断言失败，报告 16 次跳过，含一次模块初始化。"],
  GCViewer: ["相邻事件的时间差", "1 个间隔，均值 2", "2 个间隔，均值 1",
    "两个事件时间相同时，新版把零间隔计入分母。总间隔仍为 2。"],
  Joda: ["时区数据行宽度", "null", "EST",
    "5 列时两版结果相同。5、6 列由服务提供器构造，7 列来自原生 JDK。4,157 次执行包含一个重复标识。"]
};
function showNativeResults() {
  const name = $("native-select").value;
  const source = BOUNDARY_FIELD.projects[name];
  const [quantity,oldResult,newResult,notes] = nativeNotes[name];
  $("native-ran").textContent = format(source.ran);
  $("native-fails").textContent = source.fails.join(" → ");
  $("native-input").textContent = quantity + "为 " + source.diff.join("、") + " 时";
  $("native-left").textContent = oldResult;
  $("native-right").textContent = newResult;
  $("native-scope").textContent = notes;
}
$("native-select").addEventListener("change",showNativeResults);
showNativeResults();
