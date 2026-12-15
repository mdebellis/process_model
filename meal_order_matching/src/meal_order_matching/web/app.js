"use strict";
const $ = sel => document.querySelector(sel);
const data = JSON.parse($("#data").textContent);
const { rounds } = data;
const fmt = n => Number(n).toLocaleString("en-US");
const time = iso => iso.slice(11, 16);
const interval = v => time(v.start) + "–" + time(v.end);
const nameOf = iri => iri.split("/").pop().replaceAll("_", " ");
const short = iri => iri.replace("https://in2use.com/process_model/", "pm:");
const esc = text => String(text).replaceAll("&","&amp;").replaceAll("<","&lt;")
  .replaceAll(">","&gt;").replaceAll('"',"&quot;").replaceAll("'","&#39;");
const term = iri => iri ? `<code title="${esc(iri)}">${esc(short(iri))}</code>` : "";
const icons = {
  graph:"M15 5a3 3 0 1 1-6 0 3 3 0 1 1 6 0M8 18a3 3 0 1 1-6 0 3 3 0 1 1 6 0M22 18a3 3 0 1 1-6 0 3 3 0 1 1 6 0M10.5 8l-4 7M13.5 8l4 7M8 18h8",
  down:"M6 9l6 6 6-6",
  code:"M7 7l-5 5 5 5M17 7l5 5-5 5M14 4l-4 16",
  chat:"M20 11.5a8.5 8.5 0 0 1-8.5 8.5 10 10 0 0 1-4-.9L3 21l1.4-4.7a8.5 8.5 0 1 1 15.6-4.8ZM8 11.5h.1m3.4 0h.1m3.4 0h.1",
  chevron:"M9 6l6 6-6 6", right:"M4 12h16m-6-6 6 6-6 6", left:"M20 12H4m6-6-6 6 6 6",
  reset:"M3 10a9 9 0 1 1 2 8M3 4v6h6", close:"M6 6l12 12M18 6 6 18",
  check:"M5 12l5 5L20 7",
  db:"M4 6a8 3 0 1 1 16 0 8 3 0 1 1-16 0v12a8 3 0 0 0 16 0V6M4 12a8 3 0 0 0 16 0",
  copy:"M9 9h12v12H9zM15 5V3H3v12h2", download:"M12 3v12m-5-5 5 5 5-5M4 16v5h16v-5",
  external:"M14 4h6v6M20 4l-9 9M10 5H4v15h15v-6", question:"M8 8a4 4 0 1 1 6 3.5q-2 1-2 3M12 18h.1",
  pause:"M9 6v12m6-12v12",
};
function icon(k) {
  return `<svg aria-hidden="true" viewBox="0 0 24 24" class="icon"><path d="${icons[k]}"/></svg>`;
}
document.querySelectorAll("[data-icon]").forEach(el => el.innerHTML = icon(el.dataset.icon));

const checks = {registry:"Registry", credential:"Licence", menu:"Menu", process:"Process", availability:"Window"};
const marks = {Satisfied:"check", Unknown:"question", Unsatisfied:"close"};
const dot = status => `<span class="dot ${status}" role="img" aria-label="${status}">${icon(marks[status])}</span>`;
const tones = { "Spice Garden":"red", "Udupi Kitchen":"purple", "Rasoi Collective":"blue", "Cloud Kitchen":"sky",
  "Ghost Kitchen":"gray", "Trattoria":"sand" };
const initials = text => text.split(" ").map(w => w[0]).slice(0, 2).join("").toUpperCase();
const provider = (r, iri) => r.offers.find(o => o.provider === iri)?.name || nameOf(iri);
const selected = r => r.offers.filter(o => o.allocated != null);
const eligible = r => r.offers.filter(o => o.eligible);
const total = list => list.reduce((sum, n) => sum + n, 0);
const capacityGap = r => r.eligible_capacity - r.threshold;
const buffer = req => fmt(100 * req.buffer_fraction) + "%";
const requirementNames = req => ({
  registry:"Positive listing at the snapshot time",
  credential:req.credentials.map(nameOf).join(", "),
  menu:nameOf(req.item), process:nameOf(req.process), availability:interval(req) + " IST"
});
let index = 0;
let onlyEligible = false;
const current = () => rounds[index];
const dialog = $("#detail");
const content = $("#content");
function show(title, html, wide = false) {
  $("#dialog-title").textContent = title;
  dialog.classList.toggle("wide", wide);
  content.innerHTML = html;
  if (!dialog.open) dialog.showModal();
  content.scrollTop = 0;
}

function renderOrder(r) {
  const req = r.requirements;
  const date = new Date(req.start.slice(0,10)+"T00:00:00Z").toLocaleDateString("en-GB",
    {timeZone:"UTC", day:"numeric",month:"long",year:"numeric"});
  $("#date").textContent = "Order  ·  " + date;
  $("#item").textContent = nameOf(req.item).replace(/^Standard Vegetarian Thali V1$/, "Vegetarian thali");
  $("#numbers").innerHTML = [
    ["Order size", fmt(req.quantity), "meals"],
    ["Capacity needed", fmt(r.threshold), "incl. " + buffer(req) + " buffer"],
    ["Production window", interval(req), "IST (UTC+05:30)"],
    ["Kitchen limit", fmt(req.max_providers), "providers"]
  ].map(([label,n,unit]) => `<div><span>${label}</span><b>${n}</b><small>${unit}</small></div>`).join("");
}
function renderSteps() {
  $("#steps").innerHTML = rounds.map((r, i) =>
    `<button data-action="step" data-id="${i}" ${i===index?'aria-current="step"':""} class="step ${i<index?"past":""}">
      <span class="num">${i<index ? icon("check") : i+1}</span>
      <span>Round ${r.round}<small>${time(r.as_of)} IST</small></span>
    </button>`).join('<span class="track"></span>');
  $("#back").disabled = !index;
  $("#next").innerHTML = index === rounds.length-1 ? "Start over " + icon("reset") : "Next round " + icon("right");
}

function renderOffers(r) {
  const list = (onlyEligible ? eligible(r) : r.offers).slice();
  list.sort((a,b) => Number(b.eligible)-Number(a.eligible) || a.name.localeCompare(b.name));
  $("#count").textContent = list.length;
  for (const choice of ["eligible","all"]) {
    $(`[data-action="${choice}"]`).setAttribute("aria-pressed", String(onlyEligible === (choice==="eligible")));
  }
  const names = requirementNames(r.requirements);
  const titles = Object.keys(checks).map(k => `<th class="metric" title="${esc(names[k])}">${checks[k]}</th>`).join("");
  const rows = list.map(o => {
    const id = r.offers.indexOf(o);
    const earlier = rounds[index-1]?.offers.find(prev => prev.provider === o.provider);
    const delta = !index ? "" : !earlier ? "New offer" : o.capacity !== earlier.capacity ? `Revised from ${fmt(earlier.capacity)}` : "";
    const values = Object.keys(checks).map(k => {
      const result = o.checks[k].result;
      return `<td class="metric" title="${esc(checks[k]+': '+result+' · '+names[k])}">${dot(result)}</td>`;
    }).join("");
    const mismatch = Object.values(o.checks).some(c => c.result === "Unsatisfied");
    const status = o.eligible ? "Eligible" : mismatch ? "Mismatch" : "Unknown";
    return `<tr data-offer="${id}"><td><button class="kitchen" data-action="offer" data-id="${id}">
        <span class="avatar ${tones[o.name]||"gray"}">${esc(initials(o.name))}</span>
        <span>${esc(o.name)}${delta ? `<small>${delta}</small>`:""}</span></button></td>
      <td class="capacity">${fmt(o.capacity)}</td>${values}
      <td><span class="tag ${status}">${status}</span></td>
      <td class="end">${icon("chevron")}</td></tr>`;
  }).join("");
  $("#offer-table").innerHTML = `<thead><tr><th>Kitchen</th><th class="capacity">Capacity</th>
    ${titles}<th>Eligibility</th><th aria-label="Inspect"></th></tr></thead><tbody>${rows}</tbody>`;
  $("#legend").innerHTML = `<span>${dot("Satisfied")} Met</span><span>${dot("Unknown")} Missing evidence</span>
    <span>${dot("Unsatisfied")} Failed</span><span class="hint">Select a kitchen for evidence ${icon("chevron")}</span>`;
}

function gauge(r) {
  const gap = capacityGap(r);
  const proportion = Math.min(1, r.eligible_capacity / r.threshold);
  return `<div class="gauge" aria-label="${r.eligible_capacity} of ${r.threshold} required capacity">
    <svg viewBox="0 0 240 132" aria-hidden="true">
      <path class="base" pathLength="100" d="M16 120 A104 104 0 0 1 224 120"/>
      <path class="fill" pathLength="100" d="M16 120 A104 104 0 0 1 224 120" stroke-dasharray="${proportion*100} 100"/>
    </svg>
    <div><strong>${fmt(r.eligible_capacity)}</strong><span>of ${fmt(r.threshold)} required</span></div>
  </div><div class="gap">${gap === 0 ? "Threshold met" : fmt(Math.abs(gap))+" meals "+(gap < 0 ? "short" : "above threshold")}</div>`;
}
function matchExplanation(r) {
  const names = eligible(r).map(o => o.name+" ("+fmt(o.capacity)+")").join(" + ");
  const sum = `${names || "No qualifying offers"} = ${fmt(r.eligible_capacity)} eligible meals.`;
  if (r.decision === "Deferred") return sum + " No eligible group meets the threshold within the kitchen limit. No meals are allocated.";
  return sum + ` The proposed split covers ${fmt(r.requirements.quantity)} meals. The remaining ${fmt(r.headroom)} units of selected capacity are unreserved.`;
}
function renderDecision(r) {
  const offered = r.decision === "Proposed";
  const list = offered ? selected(r) : eligible(r);
  $("#decision").className = offered ? "met" : "short";
  $("#decision").innerHTML = `<div class="summary-head"><h2>Eligible capacity</h2>
    <span class="outcome">${icon(offered?"check":"pause")}${esc(r.decision)}</span></div>
    ${gauge(r)}
    <div class="split"><div class="split-label">${offered?"Proposed allocation":"Eligible offers"}<span>Meals</span></div>
    ${list.map(o => `<div>${esc(o.name)}<b>${fmt(offered ? o.allocated : o.capacity)}</b></div>`).join("")}
    </div>
    <div class="summary-foot">${offered ? `<span><b>${fmt(total(list.map(o=>o.allocated)))}</b> proposed · ${fmt(r.headroom)} unreserved</span>`
    : `<span>No allocation · ${list.length} of ${r.offers.length} kitchens eligible</span>`}
    <button class="explain" data-action="explain">How was this decided? ${icon("right")}</button></div>`;
}
function reviewText(r) {
  if (!r.review) return "No plan was proposed for coordinator review.";
  const refused = r.review.assignments.filter(a => a.confirmation==="Unsatisfied");
  if (refused.length) return refused.map(a => `${provider(r,a.provider)} declined its ${a.quantity}-meal assignment.`).join(" ");
  return r.review.approved_plan ? `All ${r.review.assignments.length} providers confirmed their revised assignments. ${fmt(total(r.review.assignments.map(a=>a.reserved)))} meals reserved.`
    : "The review has no approved plan. Check the individual responses and reservations.";
}
function renderReview(r) {
  const el = $("#review");
  el.hidden = !r.review;
  if (!r.review) { el.innerHTML = ""; return; }
  const ready = r.readiness;
  const accepted = !!r.review.approved_plan;
  el.innerHTML = `<div class="review-icon ${accepted?"success":""}">${icon(accepted?"check":r.review.outcome==="Rejected"?"close":"pause")}</div>
    <div class="review-text"><h3>${time(r.review.as_of)} · ${accepted?"Plan approved":r.review.outcome==="Rejected"?"Proposal rejected":"Review deferred"}</h3>
    <p>${esc(reviewText(r))}</p></div>
    ${ready ? `<div class="review-text"><h3>${time(ready.as_of)} · ${ready.result==="Satisfied"?"Ready for pickup":"Readiness "+esc(ready.result)}</h3>
    <p>${fmt(ready.ready_quantity)} meals · Synthetic trace</p></div>`:""}
    <button class="btn" data-action="review">${ready?"View full trace":"Review details"} ${icon("right")}</button>`;
}
function render() {
  const r = current();
  renderContextChoices();
  renderOrder(r);
  renderSteps();
  renderOffers(r);
  renderDecision(r);
  renderReview(r);
  $("#source").innerHTML = icon("db") + data.source + " snapshot &nbsp; · &nbsp; Read-only replay";
  $("#announce").textContent = `Round ${r.round}, ${r.decision}. ${r.eligible_capacity} eligible. ${reviewText(r)}`;
}

function records(label, iris) {
  return `<details><summary>${esc(label)}</summary>${iris.filter(Boolean).map(term).join("")}</details>`;
}
function pairs(entries) {
  return `<dl>${entries.map(([key,value])=>`<dt>${esc(key)}</dt><dd>${esc(value)}</dd>`).join("")}</dl>`;
}
function openRequirements(r) {
  const req = r.requirements;
  show("Order requirements", `<p class="lead">Each kitchen must pass all five checks. The group must be able to cover the order plus its capacity buffer.</p>
    ${pairs([["Order quantity", fmt(req.quantity)+" meals"],["Capacity threshold",fmt(req.quantity)+" + "+buffer(req)+" = "+fmt(r.threshold)],
    ["Maximum kitchens",req.max_providers], ...Object.entries(requirementNames(req)).map(([k,v])=>[checks[k],v])])}
    <p class="note">The buffer is extra capacity. Only the ordered meals can be assigned and reserved. The scope ends at pickup readiness.</p>
    ${records("Requirement records",[req.iri,req.order_line,req.item,req.process,...req.credentials])}`);
}
function openOffer(r, o) {
  const req = r.requirements;
  const need = requirementNames(req);
  const offered = {menu:nameOf(o.item),process:nameOf(o.process),availability:interval(o)+" IST",
    registry:o.checks.registry.result === "Satisfied" ? "Listed at "+time(r.as_of) : "No positive listing supplied",
    credential:o.checks.credential.result === "Satisfied" ? "Covering evidence supplied" : "No acceptable record supplied"};
  const assessment = Object.entries(checks).map(([key,label]) => {
    const c = o.checks[key];
    return `<details class="check"><summary>${dot(c.result)} ${label} <span>${esc(c.result)}</span></summary>
        ${pairs([["Required",need[key]],["Offered evidence",offered[key]]])}
        <p>${esc(c.explanation)}</p>${c.evidence.map(term).join("")}</details>`;
  }).join("");
  const gaps = Object.keys(checks).filter(k=>o.checks[k].result !== "Satisfied");
  const reason = gaps.length ? gaps.map(k=>checks[k]+" · "+o.checks[k].result).join(" / ") : "All five checks satisfied";
  show(o.name, `<div class="overline">Round ${r.round} · ${time(r.as_of)} IST</div>
    <p class="lead">${esc(reason)}</p>
    ${pairs([["Capacity",fmt(o.capacity)+" meals"], ["Proposed",o.allocated==null?"No assignment":fmt(o.allocated)+" meals"],
      ["Menu",offered.menu],["Availability",offered.availability]])}
    <h3>Inspect the evidence</h3>${assessment}
    ${records("Source records", [o.iri,o.provider,r.snapshot,r.registry_snapshot])}`);
}
function openExplanation(r) {
  const req = r.requirements;
  const gaps = r.offers.filter(o=>!o.eligible).map(o=>[o.name,
    Object.entries(o.checks).filter(([,c])=>c.result!=="Satisfied").map(([k,c])=>checks[k]+" · "+c.result).join(", ")]);
  show("Matching decision", `<div class="overline">Round ${r.round} · ${time(r.as_of)} IST · ${esc(r.decision)}</div>
    <p class="lead">${esc(matchExplanation(r))}</p>
    ${pairs([["Threshold",fmt(req.quantity)+" meals + "+buffer(req)+" = "+fmt(r.threshold)],["Kitchen limit",req.max_providers],
      ["Eligible capacity",fmt(r.eligible_capacity)],["Selected capacity",fmt(r.selected_capacity)]])}
    <details><summary>How are kitchens and quantities chosen?</summary>
      <p>The matcher looks for the smallest number of eligible kitchens that can cover the threshold.
      Among equally small groups it prefers less surplus capacity. It splits the order in proportion
      to each selected kitchen’s capacity, rounding down and distributing remaining meals by largest
      fractional remainder. Offer identifiers break ties.</p>
      ${r.review ? pairs(selected(r).map(o=>[o.name,`${fmt(req.quantity)} × ${fmt(o.capacity)} / ${fmt(r.selected_capacity)} → ${fmt(o.allocated)} meals`])):""}
    </details>
    <h3>Excluded offers</h3>${pairs(gaps)}
    <p class="note">Unknown means evidence is missing. A failed check means the evidence conflicts with a requirement.</p>
    ${r.review ? `<button class="btn primary" data-action="review">See the later review ${icon("right")}</button>`:""}
    ${records("Input records", [r.snapshot,r.registry_snapshot,req.iri])}`);
}
function openReview(r) {
  const v = r.review, ready = r.readiness, auth = r.authorization;
  const labels = {Satisfied:"Confirmed", Unsatisfied:"Declined", Unknown:"Unknown"};
  const rows = v.assignments.map(a => `<tr><td>${esc(provider(r,a.provider))}</td><td>${fmt(a.quantity)}</td>
    <td>${labels[a.confirmation]}</td><td>${a.reservation==="Satisfied" ? fmt(a.reserved) : esc(a.reservation)}</td></tr>`).join("");
  const reports = ready?.reports.slice().sort((a,b)=>a.ready_at.localeCompare(b.ready_at));
  const trace = ready ? `<h3>${time(auth.issued_at)} · Cooking authorization · ${esc(auth.outcome)}</h3>
    <div class="scroll"><table><thead><tr><th>Kitchen</th><th>Started</th><th>Reported ready</th><th>Meals</th></tr></thead>
    <tbody>${reports.map(t=>`<tr><td>${esc(provider(r,t.provider))}</td><td>${time(t.started_at)}</td><td>${time(t.ready_at)}</td><td>${fmt(t.quantity)}</td></tr>`).join("")}</tbody></table></div>
    <h3>${time(ready.as_of)} · Pickup readiness · ${esc(ready.result)}</h3>
    <p>${fmt(ready.ready_quantity)} of ${fmt(r.requirements.quantity)} meals reported ready. The example stops before collection or delivery.</p>` : "";
  show(`Round ${r.round} · Review and evidence`, `<div class="overline">Synthetic example · All times IST</div>
    <h3>${time(r.as_of)} · Matching · ${esc(r.decision)}</h3>
    <p>${esc(matchExplanation(r))}</p>
    <div class="scroll"><table><thead><tr><th>Kitchen</th><th>Proposed</th><th>Response</th><th>Reserved</th></tr></thead><tbody>${rows}</tbody></table></div>
    <h3>${time(v.as_of)} · Review · ${esc(v.outcome)}</h3><p>${esc(reviewText(r))}</p>
    <p>Coordinator decision · ${esc(v.coordinator)}. ${v.approved_plan ? "The approved plan has its own identifier and preserves the reviewed assignments." : "No approved plan was created. Unknown indicates missing evidence."}</p>
    ${trace}
    ${records("Plan and evidence records",[v.candidate,v.review_input,v.coordinator_record,v.decision,v.approved_plan,
      ...v.assignments.flatMap(a=>[a.assignment,a.response,a.reservation_record]), auth?.record,
      ...(reports||[]).map(rep=>rep.iri),ready?.record])}
    <button class="btn" data-action="queries" data-id="06">${icon("code")} Inspect the lifecycle query</button>`);
}

let activeQuery;
function openQueries(id) {
  const q = activeQuery = data.queries.find(item=>item.id===id) || data.queries[0];
  const options = data.queries.map(item=>`<option value="${item.id}" ${item===q?"selected":""}>${item.kind} · ${esc(item.title)}</option>`).join("");
  const graph = q.kind === "CONSTRUCT";
  // Keep the most useful fields together while retaining every query column.
  const priority = q.id === "04" ? ["provider","offer","allocatedMeals","orderedMeals"] :
    q.id === "06" ? ["round","stage","outcome","provider","quantity"] :
    ["provider","capacity","offeredSpecification","requiredSpecification","availableFrom","availableUntil"];
  const ordered = [...new Set([...priority, ...q.columns])].filter(c=>q.columns.includes(c));
  const indices = ordered.map(c=>q.columns.indexOf(c));
  show("SPARQL queries", `<label for="preset">Choose a query</label><select id="preset">${options}</select>
    <p>${esc(q.description)}</p>
    <div class="switch" role="group" aria-label="Query display">
      <button data-action="preview" aria-pressed="true">${fmt(q.rows.length)} ${graph ? "triples":"rows"}</button>
      <button data-action="code" aria-pressed="false">SPARQL</button></div>
    <div class="scroll results ${graph ? "triples":""}" id="preview" tabindex="0"><table><thead><tr>${ordered.map(c=>`<th>${esc(c)}</th>`).join("")}</tr></thead>
      <tbody>${q.rows.map(row=>`<tr>${indices.map(i=>`<td>${esc(row[i]).replaceAll("_","_<wbr>")}</td>`).join("")}</tr>`).join("")}</tbody></table></div>
    <textarea id="code" aria-label="SPARQL query" wrap="off" readonly hidden>${esc(q.text)}</textarea>
    <div class="actions"><button class="btn primary" data-action="copy">${icon("copy")} Copy query</button>
      <button class="btn" data-action="download">${icon("download")} Download .rq</button><span role="status" class="feedback"></span></div>
    <p class="note">Preview from the ${data.source} snapshot. ${graph ? "" : "Scroll right for more columns. "}Paste the query into Gruff or Stardog Studio with the example in the default graph. ${graph ?
      "Run it as a graph query to see connected nodes. This view omits parallel links." :
      "Run it for a table. Choose a CONSTRUCT query for a connected graph."}</p>`, true);
  $("#preset").onchange = event => { openQueries(event.target.value); $("#preset").focus(); };
}
function queryTab(which) {
  for (const name of ["preview","code"]) {
    $("#" + name).hidden = name !== which;
    $(`[data-action="${name}"]`).setAttribute("aria-pressed", String(name === which));
  }
}
async function writeClipboard(text) {
  try { await navigator.clipboard.writeText(text); return true; }
  catch {
    // Some standalone exports only support copying a selected text field.
    const area = document.createElement("textarea");
    area.readOnly = true;
    area.value = text;
    area.className = "sr-only";
    const previous = document.activeElement;
    (dialog.open ? dialog : document.body).append(area);
    try {
      area.focus({preventScroll:true});
      area.select();
      return document.execCommand("copy");
    } catch { return false; }
    finally { area.remove(); previous?.focus({preventScroll:true}); }
  }
}
async function copyText(text, feedback) {
  if (await writeClipboard(text)) {
    feedback.textContent = "Copied";
    return;
  }
  feedback.textContent = "Text selected. Press Ctrl+C or ⌘C.";
  const area = document.createElement("textarea");
  area.readOnly = true;
  area.value = text;
  area.setAttribute("aria-label","Text to copy");
  feedback.after(area);
  area.focus();
  area.select();
}

const contextButton = $('[data-action="context"]');
const contextMenu = $("#context-menu");
const copyStatus = $("#copy-status");
let copyTimer;
function renderContextChoices() {
  copyStatus.replaceChildren();
  const titles = ["Capacity shortfall", "Proposal rejected", "Approval and pickup readiness"];
  $("#context-choices").innerHTML = rounds.slice(0,index+1).map((r,i) =>
    `<button data-action="copy-context" data-id="${i}">
      <span class="sr-only">Copy context graph query for </span>
      <span><strong>Round ${r.round}${i===index ? " · Current" : ""}</strong>${titles[i]}</span>
      ${icon("copy")}</button>`).reverse().join("");
}
function setContextOpen(open) {
  if (open) copyStatus.replaceChildren();
  contextMenu.hidden = !open;
  contextButton.setAttribute("aria-expanded", String(open));
}
function closeContext() {
  setContextOpen(false);
  contextButton.focus({preventScroll:true});
}
document.addEventListener("keydown", event => {
  if (event.key === "Escape" && !contextMenu.hidden) closeContext();
});
document.addEventListener("focusin", event => {
  if (!contextMenu.hidden && !event.target.closest("#context-picker")) setContextOpen(false);
});
async function copyContext(i) {
  closeContext();
  clearTimeout(copyTimer);
  copyStatus.replaceChildren();
  const query = data.contextGraphs[i];
  if (await writeClipboard(query)) {
    copyStatus.innerHTML = icon("check") + `Round ${i+1} query copied. Paste it into Gruff.`;
    copyTimer = setTimeout(() => copyStatus.replaceChildren(), 4000);
  } else {
    show(`Round ${i+1} context graph`, `<p>Automatic copying was blocked. Press Ctrl+C or ⌘C, then paste into Gruff.</p>
      <textarea id="code" aria-label="SPARQL query" wrap="off" readonly>${esc(query)}</textarea>`, true);
    $("#code").focus();
    $("#code").select();
  }
}
function download() {
  const a = document.createElement("a");
  a.download = "meal-order-" + activeQuery.id + ".rq";
  a.href = URL.createObjectURL(new Blob([activeQuery.text], {type:"application/sparql-query"}));
  a.click();
  setTimeout(()=>URL.revokeObjectURL(a.href), 10000);
}

function changes(r) {
  const old = rounds[r.round - 2];
  if (!old) return "This is the initial snapshot.";
  const updated = [];
  for (const o of r.offers) {
    const prev = old.offers.find(v=>v.provider === o.provider);
    if (!prev) updated.push(`${o.name} joined with capacity for ${o.capacity} meals.`);
    else if (prev.capacity !== o.capacity) updated.push(`${o.name} revised capacity from ${prev.capacity} to ${o.capacity} meals.`);
  }
  return updated.join(" ") + ` Eligible capacity went from ${fmt(old.eligible_capacity)} to ${fmt(r.eligible_capacity)}.`;
}
function guided(r) {
  const excluded = r.offers.filter(o=>!o.eligible).map(o => o.name + " — " +
    Object.keys(checks).filter(k=>o.checks[k].result!=="Satisfied").map(k=>checks[k]+" "+o.checks[k].result.toLowerCase()).join(", ")+".");
  const items = [
    ["How was the matching decision reached?", matchExplanation(r), [r.snapshot,r.requirements.iri]],
    ["Why were some kitchens excluded?", excluded.join("\n")+"\nMissing evidence leaves the check unknown.", [r.registry_snapshot, r.snapshot]]
  ];
  if (r.review) items.unshift(["What changed since the previous round?",changes(r),[rounds[r.round-2].snapshot,r.snapshot]]);
  if (r.review) items.push(["Did the proposal become an approved plan?",
    `Review outcome · ${r.review.outcome}. ${reviewText(r)}`,[r.review.decision,r.review.approved_plan]]);
  if (r.readiness) items.push(["How do we know the meals were ready?",
    `Pickup readiness · ${r.readiness.result} at ${time(r.readiness.as_of)} IST.\n`+
    r.readiness.reports.map(t=>`${provider(r,t.provider)} reported ${fmt(t.quantity)} meals at ${time(t.ready_at)}.`).join("\n") +
    "\nThese are synthetic reports.",r.readiness.reports.map(t=>t.iri)]);
  return items;
}
// Keep the handle and display history in this page only. The server owns the
// proxy address. Each successful turn replaces the handle used by the last one.
const chat = {limit:data.chat?.defaultIterations, handle:null, turns:[], drafts:{},
  pending:null, notice:"", timer:null, until:0};
const chatHeaders = {"Content-Type":"application/json","X-Meal-Session":data.token};
function expireChat(message) {
  clearTimeout(chat.timer);
  chat.handle = null;
  chat.notice = message + " The next question starts a new conversation.";
  paintChat();
}
function scheduleHeartbeat() {
  clearTimeout(chat.timer);
  const handle = chat.handle;
  if (!handle || chat.pending) return;
  chat.timer = setTimeout(async () => {
    if (handle !== chat.handle || chat.pending) return;
    let active = false;
    if (Date.now() < chat.until) {
      try {
        const response = await fetch("/api/heartbeat", {method:"POST", headers:chatHeaders,
          body:JSON.stringify({conversation:handle})});
        active = response.ok;
      } catch { /* A follow-up needs a known live instance. */ }
    }
    if (handle !== chat.handle || chat.pending) return;
    if (active) scheduleHeartbeat();
    else expireChat("GraphTalker’s session has ended.");
  }, data.chat.heartbeatSeconds * 1000);
}
function questionRound(question, selectedRound) {
  const named = question.match(/\brounds?\s*([123])\b/i);
  return named ? rounds[Number(named[1])-1] : selectedRound;
}
// Only these Markdown constructs create elements. All model content stays text.
function answerBody(text) {
  const body = document.createElement("section");
  body.className = "chat-answer";
  function child(parent, tag, value = "") {
    const el = document.createElement(tag);
    parent.append(el);
    for (const part of value.split(/(\*\*[^*]+\*\*|`[^`]+`)/g)) {
      if (part.startsWith("**") && part.endsWith("**") && part.length > 4 ||
          part.startsWith("`") && part.endsWith("`") && part.length > 2) {
        const bold = part.startsWith("**");
        const span = document.createElement(bold ? "strong" : "code");
        span.textContent = bold ? part.slice(2,-2) : part.slice(1,-1);
        el.append(span);
      } else el.append(part);
    }
    return el;
  }
  const cells = line => line.trim().replace(/^\||\|$/g,"").split("|").map(s => s.trim());
  const lines = text.split(/\r?\n/);
  let list;
  for (let i = 0; i < lines.length; i++) {
    const line = lines[i].trim();
    const item = line.match(/^([-*+]|\d+[.)])\s+(.+)/);
    if (item) {
      const tag = item[1].length === 1 ? "ul" : "ol";
      if (list?.localName !== tag) {
        list = child(body, tag);
        if (tag === "ol") list.start = parseInt(item[1], 10);
      }
      child(list, "li", item[2]);
      continue;
    }
    list = null;
    if (!line) continue;
    if (line.startsWith("```")) {
      const start = ++i;
      while (i < lines.length && lines[i].trim() !== "```") i++;
      child(body, "pre").textContent = lines.slice(start, i).join("\n");
    } else if (line.includes("|") && lines[i+1]?.includes("|") &&
               cells(lines[i+1]).every(c => /^:?-+:?$/.test(c))) {
      const table = child(child(body, "figure"), "table");
      const header = child(child(table, "thead"), "tr");
      for (const cell of cells(line)) child(header, "th", cell);
      const rows = child(table, "tbody");
      i++;
      while (lines[i+1]?.includes("|")) {
        const row = child(rows, "tr");
        for (const cell of cells(lines[++i])) child(row, "td", cell);
      }
    } else if (/^#{1,6}\s/.test(line)) child(body, "h4", line.replace(/^#+\s+/, ""));
    else child(body, "p", line);
  }
  return body;
}
function renderTurn(turn, latest = false) {
  const usage = turn.count == null ? `Limit ${turn.limit}` : `${turn.count} of ${turn.limit} iterations`;
  let answer = turn.answer;
  if (turn.limited) {
    answer = `GraphTalker reached the ${turn.limit}-iteration limit.`;
    if (latest && chat.handle) answer += turn.limit < data.chat.maxIterations
      ? " Increase Max iterations and send again to continue with the available context."
      : " Try a narrower follow-up question.";
  }
  const entry = document.createElement("article");
  const question = document.createElement("strong");
  question.textContent = turn.question;
  const footer = document.createElement("small");
  footer.textContent = `GraphTalker · Round ${turn.round} · ${usage}`;
  entry.append(question, answerBody(answer), footer);
  return entry;
}
function paintChat() {
  const button = $('[data-action="send"]');
  if (!button) return;
  const busy = Boolean(chat.pending);
  button.disabled = busy;
  $("#iterations").disabled = busy;
  $('[data-action="fresh"]').disabled = busy || (!chat.turns.length && !chat.notice);
  const last = chat.turns.at(-1);
  const earlier = chat.turns.slice(0,-1);
  $("#earlier").hidden = !earlier.length;
  $("#earlier summary").textContent = `Earlier questions (${earlier.length})`;
  $("#earlier div").replaceChildren(...earlier.map(turn => renderTurn(turn)));
  $("#chat-status").textContent = chat.notice;
  $("#reply").classList.toggle("limited", Boolean(last?.limited && !busy));
  if (!last && !busy) $("#reply").replaceChildren();
  else $("#reply").replaceChildren(busy ? `Waiting for GraphTalker… Up to ${chat.pending.limit} iterations.`
    : renderTurn(last, true));
}
function newConversation() {
  if (chat.pending) return;
  // Reuse a live instance with continue=false on the next submission.
  chat.turns = [];
  chat.notice = "";
  chat.drafts = {};
  $("#answer").replaceChildren();
  $(".feedback").textContent = "";
  paintChat();
  $("#question").focus();
  $("#question").select();
}
function openAsk(r) {
  const answers = guided(r);
  const live = Boolean(data.token);
  show("Ask the graph", `<div class="overline">Round ${r.round} · ${time(r.as_of)} IST</div>
    <h3>Guided questions</h3><p>Explore answers calculated from this snapshot.</p>
    <div class="questions">${answers.map(([q],i)=>`<button data-q="${i}">${esc(q)} ${icon("chevron")}</button>`).join("")}</div>
    <div id="answer" aria-live="polite"></div>
    <hr>${live ? `<div class="chat-heading"><h3>GraphTalker</h3>
      <button class="link" data-action="fresh">${icon("reset")} New conversation</button></div>
      <p class="chat-help">Follow-ups share context across rounds. Claude may receive your questions and graph excerpts.</p>
      <div class="chat-settings"><label for="iterations">Max iterations</label>
      <input id="iterations" type="number" step="1" min="1" max="${data.chat.maxIterations}" value="${chat.limit}" required aria-describedby="iteration-note">
      <small id="iteration-note">Higher limits can use more Claude credit.</small></div>
      <details id="earlier" hidden><summary></summary><div></div></details>
      <div id="chat-status" role="status"></div>` :
      `<h3>GraphTalker</h3><p>Copy a question with its round context, then paste it into GraphTalker in AllegroGraph. This view sends nothing.</p>`}
    <label for="question">Your question</label>
    <textarea id="question" maxlength="2000" rows="3" placeholder="Which records support the decision?"></textarea>
    <div class="actions">${live ? `<button class="btn primary" data-action="send">Ask GraphTalker ${icon("right")}</button>`:""}
    <button class="btn ${live?"":"primary"}" data-action="prompt">${icon("copy")} Copy prompt</button>
    ${data.nativeUrl ? `<a class="btn" href="${esc(data.nativeUrl)}" target="_blank" rel="noopener noreferrer">Open GraphTalker ${icon("external")}</a>`:""}
    <span class="feedback" role="status"></span></div>
    <div id="reply" role="status"></div>`);
  const input = $("#question");
  input.value = chat.drafts[r.round] ?? answers[0][0];
  input.oninput = () => { chat.drafts[r.round] = input.value; };
  if (live) {
    $("#iterations").oninput = event => {
      if (event.target.validity.valid) chat.limit = event.target.valueAsNumber;
    };
    paintChat();
  }
  document.querySelectorAll("[data-q]").forEach(button => button.onclick = () => {
    const [q,answer,evidence] = answers[Number(button.dataset.q)];
    $("#answer").innerHTML = `<section class="note"><b>${esc(q)}</b><p>${esc(answer)}</p>${records("Supporting records", evidence)}</section>`;
    chat.drafts[r.round] = input.value = q;
    $(".feedback").textContent = "";
  });
}
async function askGraph(r, send) {
  const question = $("#question").value.trim();
  const feedback = $(".feedback");
  feedback.textContent = "";
  if (!question) { feedback.textContent = "Enter a question first."; $("#question").focus(); return; }
  const focus = questionRound(question, r);
  if (!send) {
    const context = `Use read-only SPARQL on the synthetic meal-order reference example. Default to Round ${focus.round} and follow explicit comparisons. Start at <${focus.snapshot}>. Distinguish matching from review, authorization and pickup readiness. Cite evidence, distinguish missing from failed checks, and verify dateTime offsets with TIMEZONE().\n\n`;
    return copyText(context+question,feedback);
  }
  if (chat.pending || !$("#iterations").reportValidity()) return;
  const limit = $("#iterations").valueAsNumber;
  const continuing = Boolean(chat.handle && chat.turns.length);
  clearTimeout(chat.timer);
  chat.limit = limit;
  chat.notice = "";
  chat.pending = {limit};
  paintChat();
  try {
    const res = await fetch("/api/ask", {method:"POST", headers:chatHeaders,
      body:JSON.stringify({question,round:r.round, maxIterations:limit,
        conversation:chat.handle, continue:continuing})});
    if (res.status === 403) {
      expireChat("Refresh this page to reconnect to the local server.");
      return;
    }
    const result = await res.json();
    if (!res.ok) {
      if (res.status === 400) chat.notice = result.error;
      else expireChat(result.error);
      return;
    }
    if (!continuing) chat.turns = [];
    chat.handle = result.conversation;
    chat.until = Date.now() + data.chat.idleSeconds * 1000;
    chat.turns.push({question, round:focus.round, limit, answer:result.answer, count:result.iterations,
                     limited:result.limitReached});
  } catch {
    expireChat("Could not reach the local server. Check that the demo is running.");
  } finally {
    chat.pending = null;
    scheduleHeartbeat();
    paintChat();
    if (dialog.open) $(chat.notice ? "#chat-status" : "#reply")?.scrollIntoView({block:"nearest"});
  }
}

document.addEventListener("click", event => {
  if (!contextMenu.hidden && !event.target.closest("#context-picker")) setContextOpen(false);
  const el = event.target.closest("[data-action], [data-offer]");
  if (!el) return;
  const { action, id, offer } = el.dataset;
  const r = current();
  switch (action || "offer") {
    case "all": case "eligible": onlyEligible = action==="eligible"; renderOffers(r); break;
    case "next": case "back": case "step":
      index = action==="step" ? Number(id) : action==="next" ? (index+1)%rounds.length : Math.max(index-1,0);
      render();
      if (action==="step") $('[aria-current="step"]').focus({preventScroll:true});
      break;
    case "offer": openOffer(r, r.offers[Number(id ?? offer)]); break;
    case "requirements": openRequirements(r); break;
    case "explain": openExplanation(r); break;
    case "review": openReview(r); break;
    case "context": setContextOpen(contextMenu.hidden); break;
    case "copy-context": copyContext(Number(id)); break;
    case "queries": openQueries(id || "01-"+r.round); break;
    case "code": case "preview": queryTab(action); break;
    case "copy": copyText(activeQuery.text, $(".feedback")); break;
    case "download": download(); break;
    case "ask": openAsk(r); break;
    case "fresh": newConversation(); break;
    case "send": case "prompt": askGraph(r, action==="send"); break;
    case "close": dialog.close(); break;
  }
});
dialog.addEventListener("click", event => {
  if (event.target !== dialog) return;
  const box = dialog.getBoundingClientRect();
  if (event.clientX<box.left || event.clientX>box.right || event.clientY<box.top || event.clientY>box.bottom) dialog.close();
});
render();
