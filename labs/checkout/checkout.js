"use strict";
const {histories, verification, durable} = CHECKOUT;
const {states, actions, separation} = histories;
const $ = id => document.getElementById(id);
const names = {PAYMENT_SUCCESS:"付款", VENDOR_ACCEPT:"接单", VENDOR_REJECT:"拒单",
  PAYMENT_REFUND_SUCCESS:"退款", CANCEL_BEFORE_PAYMENT:"取消", RESTORE:"恢复"};
const outcomes = {commit:"提交", replay:"重放", invalid:"非法转换", conflict:"冲突", restore:"恢复"};
const label = a => [a.event_id, names[a.event_type], a.payload.amount_cents].filter(Boolean).join(" ");
const path = state => state.prefix.map(i => label(actions[i])).join(" → ");
const pairs = [];
states.forEach((first, i) => {
  for (let j = i + 1; j < states.length; j++) {
    const second = states[j];
    if (first.order !== second.order || first.payment !== second.payment) continue;
    const diff = first.steps.flatMap(([result], j) => result !== second.steps[j][0] ? [j] : []);
    pairs.push({first, second, diff, firstIndex:i, secondIndex:j});
  }
});

const six = separation.example.filter(i => i !== 8);
let selected = new Set(six);
const probeButtons = [];
const grid = $("probes");
for (const heading of ["ID", "1250", "1251", "拒单", "接单", "退款", "取消"]) {
  const cell = document.createElement("span");
  cell.textContent = heading;
  grid.append(cell);
}
actions.forEach((action, i) => {
  if (!action.event_id) return;
  if (i % 6 === 0) {
    const head = document.createElement("b");
    head.textContent = action.event_id;
    grid.append(head);
  }
  const button = document.createElement("button");
  button.setAttribute("aria-label", label(action));
  button.title = label(action);
  button.onclick = () => {
    if (selected.has(i)) selected.delete(i);
    else selected.add(i);
    update();
  };
  grid.append(button);
  probeButtons.push(button);
});

function update() {
  if ($("system-set").value === "custom") renderSystems();
  probeButtons.forEach((button, i) => {
    button.setAttribute("aria-pressed", String(selected.has(i)));
    button.textContent = selected.has(i) ? "✓" : "·";
  });
  const misses = pairs.filter(p => !p.diff.some(i => selected.has(i)));
  const total = pairs.length - misses.length;
  $("separated").textContent = total;
  $("progress").innerHTML = "对历史可区分<br>" + selected.size + " 个回调 · " + misses.length + " 对仍混淆";
  $("pairs").innerHTML = pairs.map((p, i) => {
    const miss = misses.includes(p);
    return '<rect x="' + (i % 27 * 20 + 2) + '" y="' + (Math.floor(i / 27) * 16 + 1) +
      '" width="15" height="12" rx="2" fill="var(--' + (miss ? "amber" : "lit") + ')"/>';
  }).join("");
  $("pairs").setAttribute("aria-label", total + " 对历史已区分，" + misses.length + " 对仍混淆。");
  const k = selected.size;
  $("proposal").textContent = "同样选 " + k + " 项，最多能区分 " + (separation.best_by_size[k] ?? pairs.length) + " 对";
  if (misses.length) {
    const {first, second, diff} = misses[0];
    const i = diff[0];
    $("witness").innerHTML = "<strong>未区分的一对历史</strong><br>甲　<b>" + path(first) + "</b><br>乙　<b>" + path(second) + "</b>";
    $("advice").textContent = "试加「" + label(actions[i]) + "」。甲会返回" + outcomes[first.steps[i][0]] +
      "，乙会返回" + outcomes[second.steps[i][0]] + "。";
  } else {
    $("witness").innerHTML = "<em>全部历史对均可区分</em><br>同一组回调已经为每段历史生成不同的结果组合。";
    $("advice").textContent = k === separation.minimum ? "已找到 72 组最小解中的一组。去掉任一回调，就会出现无法区分的历史。" :
      "可以用 7 项完成。试着去掉一些回调，观察哪些历史会再次混淆。";
  }
}
for (const [id, choice] of [["six",six],["optimal",separation.example],["clear",[]]]) {
  $(id).onclick = () => { selected = new Set(choice); update(); };
}
const faults = {refund_noop:"退款空操作", payload_blind:"忽略金额变化", type_blind:"忽略类型变化",
  late_dedup:"先检查状态再去重", stale_replay:"重放返回旧快照", truncated_restore:"恢复丢失末笔提交",
  negative_cache:"错序失败被永久缓存", lost_refund:"恢复后遗失退款"};
const fault = $("fault");
for (const m of verification.mutants) fault.add(new Option(faults[m.id], m.id));
fault.value = "lost_refund";
const receipt = r => outcomes[r.outcome] + " · v" + r.version;
function showTrace() {
  const m = verification.mutants.find(item => item.id === fault.value);
  const last = m.trace.at(-1);
  $("trace").tBodies[0].innerHTML = m.trace.map((row, i) => "<tr><td>" + (i+1) + ". " + label(row) +
    "</td><td>" + receipt(row.expected) + "</td><td" + (row.differences.length ? ' class="warn"' : "") +
    ">" + receipt(row.observed) + "</td></tr>").join("");
  $("difference").textContent = "第 " + m.depth + " 步首次偏离。规约要求" + receipt(last.expected) +
    "，故障实现返回" + receipt(last.observed) + "。";
  const probability = verification.random_baselines[1].detection_probability[m.id];
  const pct = probability >= 0.99995 ? "超过 99.99%" : "约 " + (probability * 100).toFixed(2) + "%";
  $("rarity").textContent = "在全部序列中，有 " + m.detected_traces.toLocaleString("en-US") +
    " 条能检出这个故障。随机抽 874 条，至少检出一次的概率" + pct + "。";
}
fault.onchange = showTrace;
showTrace();
function row(cells) { return "<tr>" + cells.map(x => "<td>" + x + "</td>").join("") + "</tr>"; }
$("suites").innerHTML = verification.suites.map((s, i) => row([["仅合法提交","合法前缀 + 一步","全部序列"][i],
  s.traces.toLocaleString("en-US"), s.detected.length, verification.random_baselines[i]?.expected_detections.toFixed(2) ?? "8"])).join("");
const raceLabels = {duplicate:"同一付款重送", same_id_changed_amount:"同 ID 不同金额",
  opposing_decisions:"接单与拒单", opposing_decisions_at_v1:"接单与拒单，指定 v1"};
$("races").innerHTML = durable.races.map(r => row([raceLabels[r.scenario],
  r.atomic_serial_matches + " / " + r.rounds_per_strategy, r.split_serial_matches + " / " + r.rounds_per_strategy])).join("");
$("exits").innerHTML = durable.process_exits.map(e => row([names[e.event],
  e.phase === "before_commit" ? "提交前" : "提交后",e.expected_version,e.reopened_version,e.retried_version])).join("");

// These signatures preserve exactly the equalities in the measured matrix.
// The row and column orders come from the same graph as the simulator.
const profiles = {
  node_core:["Node core", "1.1.0"],
  montreal:["Montréal", "2.1.0"],
  express_v3:["Express v3", "3.0.0"],
  aws_validated:["Powertools", "3.42.1 · ID 校验"],
  aws_default:["Powertools", "3.42.1 · 全请求"],
  aws_key:["Powertools", "3.42.1 · 仅 ID"]
};
function profileLabel(key) {
  const [name, detail] = profiles[key];
  return `<b>${name}</b><small>${detail}</small>`;
}
const views = {
  class:"同一 ID 的内容发生变化时，四种配置报冲突，一种重新执行，一种返回旧回执。",
  status:"这里保留了冲突与非法转换各自的代码。模拟器中的“成功与失败”会合并这两类错误。",
  receipt:"仅按 ID 识别时，回执版本可以还原事件次序，却仍有 21 对历史因付款金额不同而无法区分。",
  executed:"如果只能知道处理函数是否运行，重放与冲突看起来完全相同。按整个请求识别时，只有精确重复才跳过执行。"
};
function renderSystems() {
  const mode = $("system-view").value;
  const sets = {
    seven:separation.example,
    eleven:RESEARCH.profiles.aws_default.views.class.example,
    two:RESEARCH.profiles.aws_key.views.class.example,
    custom:[...selected].sort((a,b) => a-b),
    all:probeButtons.map((_,i) => i)
  };
  const chosen = sets[$("system-set").value];
  const count = {};
  $("system-results").innerHTML = Object.keys(profiles).map(key => {
    const view = RESEARCH.profiles[key].views[mode];
    const sig = RESEARCH.signatures[view.index];
    const width = probeButtons.length;
    const hits = pairs.filter(({firstIndex,secondIndex}) =>
      chosen.some(j => sig[firstIndex * width + j] !== sig[secondIndex * width + j])
    ).length;
    count[key] = hits;
    const percent = (hits / pairs.length * 100).toFixed(1);
    return `<tr data-profile="${key}" data-count="${hits}" data-max="${view.max}" data-min="${view.min ?? ""}">
      <td>${profileLabel(key)}</td>
      <td><b>${hits} 对</b> <small>${percent}%</small>
        <span class="indicator${hits < pairs.length ? " incomplete" : ""}"><i style="width:${percent}%"></i></span></td>
      <td>${view.max}</td><td>${view.min ?? "无解"}</td></tr>`;
  }).join("");
  $("system-probes").textContent = chosen.map(i => label(actions[i])).join("、") || "尚未选择回调。";
  $("system-contrast").textContent = `用这 ${chosen.length} 项，Powertools 按整个请求识别时区分 ${count.aws_default} 对，` +
    `只认 ID 时区分 ${count.aws_key} 对，加上内容校验后区分 ${count.aws_validated} 对。${views[mode]}`;
}

const handling = {run:"执行", cache:"返回缓存", busy:"正在处理", conflict:"冲突"};
function renderControls() {
  const body = $("control-results");
  body.replaceChildren();
  for (const key of Object.keys(profiles)) {
    const row = body.insertRow();
    row.insertCell().innerHTML = profileLabel(key);
    const result = row.insertCell();
    const obs = RESEARCH.profiles[key].controls[$("control").value];
    if (!obs) {
      result.textContent = "未测，未设置已完成记录的有效期";
      continue;
    }
    const [kind, code, version] = obs;
    result.textContent = handling[kind] + " · " + code + (version === undefined ? "" : " · v" + version);
  }
}

const recordKeys = {label:"仅标签", label_value:"加数值", label_time:"加时间", label_value_time:"加两者", id:"唯一标识对照"};
const num = n => n.toLocaleString("en-US");
function renderRecords() {
  const source = $("dataset").value;
  const data = RESEARCH.records[source];
  const current = $("record-key").value;
  const {excess_rows, affected_cases} = data.keys[current];
  const base = data.keys.label.excess_rows;
  const percent = (excess_rows / data.rows * 100).toFixed(2);
  const noun = source === "bpi2019" ? "个采购单行" : "张发票";
  $("excess").textContent = num(excess_rows);
  $("record-caption").textContent = `占全部 ${num(data.rows)} 行的 ${percent}%。${num(data.cases)} ${noun}中，` +
    `有 ${num(affected_cases)} ${noun}受到影响。` +
    (current === "label" ? "" : `比仅用标签少合并 ${num(base - excess_rows)} 行。`);
  $("record-bars").innerHTML = Object.entries(recordKeys).map(([key, text]) => {
    const n = data.keys[key].excess_rows;
    return `<div class="rule${key === current ? " current" : ""}"><span>${text}</span>
      <span class="track"><i style="width:${100*n/base}%"></i></span><span>${num(n)}</span></div>`;
  }).join("");
  $("record-note").textContent = source === "bpi2019" ?
    "在同一采购单的同一行项目内比较。标签是活动名，数值是累计净值，时间取事件时间。唯一标识为原始 eventID。" :
    "在同一张表的同一发票内比较。标签是商品码，数值包括数量与单价，时间取开票时间。唯一标识用行号构造，只能保证每行不同。";
}

function renderBudget() {
  const {best, min, seven} = RESEARCH.curves[$("model-view").value];
  $("budget").innerHTML = best.slice(0, min + 1).map((count,k) =>
    `<div class="budget-line"><span>${k} 项</span><div><i style="width:${count / pairs.length * 100}%"></i></div>
    <span class="mono">${count}</span></div>`).join("");
  const greedy = seven.greedy_best === seven.greedy_worst ?
    seven.greedy_best : seven.greedy_worst + " 至 " + seven.greedy_best;
  $("model-contrast").textContent = `至少 ${min} 项才能区分全部 ${pairs.length} 对。` +
    `只选 7 项时，均匀随机选择平均能区分 ${seven.random_mean.toFixed(2)} 对，每步优先区分最多新历史对的贪心选择能区分 ${greedy} 对，穷举得到的上限为 ${seven.best} 对。`;
}

$("compare-selected").onclick = () => {
  $("system-set").value = "custom";
  renderSystems();
};
$("system-set").onchange = $("system-view").onchange = renderSystems;
$("control").onchange = renderControls;
$("dataset").onchange = $("record-key").onchange = renderRecords;
$("model-view").onchange = renderBudget;
update();
renderSystems();
renderControls();
renderRecords();
renderBudget();

// Read measured deliveries offline. The browser never calls a payment endpoint.
const retryData = RESEARCH.retries;
const sdkNames = {stripe:"Stripe", square:"Square"};
$("retry-count").textContent = retryData.posts;
$("retry-size").textContent = `${retryData.episodes} 个独立场景 · ${retryData.calls} 次 SDK 调用`;
for (const option of $("retry-sdk").options) {
  option.textContent = sdkNames[option.value] + " " + retryData.clients[option.value].version;
}
function renderRetries() {
  const sdk = $("retry-sdk").value;
  const data = retryData.clients[sdk];
  const mode = $("retry-view").value;
  const trace = data.traces[$("retry-scenario").value];
  $("retry-wire").textContent = sdkNames[sdk] + " · " + trace.map(step =>
    step === "disconnect" ? "断连" : step).join(" → ");
  $("retry-note").textContent = "首次投递后恢复正常，接收端保留幂等键。最多允许重试两次，" +
    (trace.length > 1 ? "客户端自动重试了一次。" : "客户端未重试。");
  $("retry-context").innerHTML = `${sdkNames[sdk]} 在全部场景中共送达 <b id="retry-posts">${data.posts}</b> 次 POST。表中每行是一次独立的 SDK 调用，重试上限为两次。`;
  $("retry-rows").innerHTML = data.steps.map((steps, i) => {
    const policy = ["处理前失败","记住幂等键","忽略幂等键"][i];
    const cells = steps.map(n => `<td><span class="${n === 0 ? "skipped" : n > 1 ? "extra" : ""}">${n}</span></td>`).join("");
    return `<tr data-effects="${steps.at(-1)}"><td>${policy}</td>${cells}<td>${steps.at(-1)}</td></tr>`;
  }).join("");
  $("retry-gap").textContent = data.lost[mode] + " / " + data.pairs;
  $("retry-gap-note").textContent = `从 ${sdkNames[sdk]} 中选出 ${data.total} 个使用固定键、允许两次重试的单次调用场景。即使` +
    ({terminal:"知道最终状态", deliveries:"知道每次投递内容和状态", with_policy:"知道接收端是否去重"})[mode] +
    "，仍有不同记账次数对应同一组观察值。";
}
for (const field of ["retry-sdk", "retry-view", "retry-scenario"]) $(field).onchange = renderRetries;
renderRetries();
$("report-gc").innerHTML = [["GLOBAL","全球"],["ENTERPRISE","大型企业"]].map(([id, name]) =>
  row([name, ...retryData.gocardless[id].map(n => n.toFixed(2) + "%")])).join("");
$("report-cfpb").innerHTML = retryData.cfpb.map((n,i) =>
  `<div><i style="height:${n * .7}px"></i><b>${n}%</b>第 ${i + 1} 次</div>`).join("");
$("retry-plan").textContent = "如果先知道订单与付款标签，再根据上一次响应选择下一项回调，" +
  `按处理来源和结果码辨识，Powertools 校验内容时最坏需要 ${RESEARCH.adaptive.aws_validated} 项，按整个请求识别时最坏需要 ${RESEARCH.adaptive.aws_default} 项。` +
  "每一步都要从原始历史的独立副本开始。";
