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
  for (const second of states.slice(i + 1)) {
    if (first.order !== second.order || first.payment !== second.payment) continue;
    const diff = first.steps.flatMap(([result], j) => result !== second.steps[j][0] ? [j] : []);
    pairs.push({first, second, diff});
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
update();
$("budget").innerHTML = separation.best_by_size.map((count,k) =>
  '<div style="display:grid;align-items:center;grid-template-columns:48px 1fr 38px;gap:12px;font-size:13px;line-height:2.15"><span>' + k +
  ' 项</span><div style="background:var(--soft)"><div style="background:var(--bright);height:8px;width:' + count / pairs.length * 100 +
  '%"></div></div><span class="mono">' + count + '</span></div>').join("");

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
