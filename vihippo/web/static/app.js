const $ = selector => document.querySelector(selector);
const form = $('#question-form');
const question = $('#question');
const estimate = $('#estimate');
const error = $('#error');
const submit = $('#submit');
const tabs = [...document.querySelectorAll('#trace-tabs [role=tab]')];
const saved = new URLSearchParams(location.search).get('q') || sessionStorage.getItem('vihippo-draft') || '';
question.value = saved;
window.Afterglow.icons();

fetch('/api/status').then(r => r.json()).then(data => {
  const badge = $('#index-status');
  badge.textContent = data.ready ? 'Chỉ mục v2 sẵn sàng' : 'Chỉ mục đang chuẩn bị';
  badge.className = `ag-badge ag-badge--${data.ready ? 'running' : 'draft'}`;
}).catch(() => { $('#index-status').textContent = 'Không kết nối được'; });

async function request(url, payload) {
  const response = await fetch(url, {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(payload)});
  const data = await response.json();
  if (!response.ok) throw new Error(typeof data.detail === 'string' ? data.detail : 'Yêu cầu không hợp lệ.');
  return data;
}
function el(tag, text, cls) {
  const item = document.createElement(tag);
  if (text !== null && text !== undefined) item.textContent = String(text);
  if (cls) item.className = cls;
  return item;
}
function setEstimate(data) {
  const num = value => el('span', value, 'ag-num');
  const unit = value => el('span', value, 'ag-unit');
  estimate.replaceChildren(num(data.llm_calls), unit(' lượt LLM · '), num(data.llm_input_tokens.toLocaleString('vi-VN')),
    unit(' token vào · '), num(data.estimated_usd.toLocaleString('vi-VN', {minimumFractionDigits: 3, maximumFractionDigits: 3})), unit(' USD'));
}
let timer;
function updateEstimate() {
  const value = question.value.trim();
  sessionStorage.setItem('vihippo-draft', question.value);
  const url = new URL(location.href);
  if (value) url.searchParams.set('q', value); else url.searchParams.delete('q');
  history.replaceState(null, '', url);
  clearTimeout(timer);
  if (!value) { estimate.textContent = 'Dự toán sẽ hiện khi nhập câu hỏi.'; return; }
  timer = setTimeout(async () => {
    try { const data = await request('/api/estimate', {question: value}); if (question.value.trim() === value) setEstimate(data); }
    catch { estimate.textContent = 'Không lấy được dự toán. Hãy thử lại.'; }
  }, 250);
}
question.addEventListener('input', updateEstimate);
if (saved) updateEstimate();

function selectTab(tab, focus = false) {
  for (const item of tabs) {
    const active = item === tab;
    item.setAttribute('aria-selected', String(active));
    item.tabIndex = active ? 0 : -1;
    document.getElementById(item.getAttribute('aria-controls')).hidden = !active;
  }
  if (focus) tab.focus();
  const url = new URL(location.href);
  url.searchParams.set('tab', tab.id.slice(4));
  history.replaceState(null, '', url);
}
for (const tab of tabs) {
  tab.addEventListener('click', () => selectTab(tab));
  tab.addEventListener('keydown', event => {
    const current = tabs.indexOf(tab);
    let next;
    if (event.key === 'ArrowRight') next = (current + 1) % tabs.length;
    else if (event.key === 'ArrowLeft') next = (current + tabs.length - 1) % tabs.length;
    else if (event.key === 'Home') next = 0;
    else if (event.key === 'End') next = tabs.length - 1;
    else return;
    event.preventDefault(); selectTab(tabs[next], true);
  });
}
const selected = tabs.find(tab => tab.id === `tab-${new URLSearchParams(location.search).get('tab')}`);
if (selected) selectTab(selected);

const statuses = {valid: 'Còn hiệu lực', amended: 'Đã sửa đổi', repealed: 'Bị bãi bỏ/thay thế',
  doc_expired: 'Văn bản hết hiệu lực', expired: 'Văn bản hết hiệu lực', not_yet: 'Chưa có hiệu lực'};
function badge(status) {
  return el('span', statuses[status] || 'Chưa rõ hiệu lực', `ag-badge ag-badge--${status === 'valid' ? 'running' : status === 'amended' ? 'paused' : 'draft'}`);
}
function makeTable(headers, rows, columns) {
  const scroll = el('div', null, 'scroll-table');
  const wrap = el('div', null, 'ag-table-wrap');
  const table = el('div', null, 'ag-table'); table.setAttribute('role', 'table'); table.style.setProperty('--cols', columns);
  const head = el('div', null, 'ag-table__row ag-table__head'); head.setAttribute('role', 'row');
  for (const label of headers) { const cell = el('span', label); cell.setAttribute('role', 'columnheader'); head.append(cell); }
  const body = el('div', null, 'ag-table__body'); body.setAttribute('role', 'rowgroup');
  for (const row of rows) body.append(row);
  table.append(head, body); wrap.append(table); scroll.append(wrap); return scroll;
}
function cell(content, cls = 'ag-cell') {
  const item = el('span', null, cls); item.setAttribute('role', 'cell');
  if (content instanceof Node) item.append(content); else item.textContent = content;
  return item;
}
function openSource(passage, button) {
  const detail = $('#source-detail');
  const wasOpen = detail.hasAttribute('data-open') && button.getAttribute('aria-expanded') === 'true';
  document.querySelectorAll('.citation-row').forEach(row => row.setAttribute('aria-expanded', 'false'));
  if (wasOpen) { detail.removeAttribute('data-open'); return; }
  button.setAttribute('aria-expanded', 'true');
  const content = el('div', null, 'source-inner');
  content.append(el('h3', passage.citation), badge(passage.status));
  if (passage.status_note) content.append(el('p', passage.status_note, 'muted'));
  if (passage.superseded_note) content.append(el('p', passage.superseded_note, 'muted'));
  content.append(el('p', passage.content)); $('#source-content').replaceChildren(content); detail.setAttribute('data-open', '');
}
function listBlock(title, values, emptyText) {
  const block = el('div', null, 'trace-block'); block.append(el('h3', title));
  if (!values.length) block.append(el('p', emptyText, 'muted'));
  else { const list = el('ol', null, 'trace-list'); values.forEach(value => list.append(el('li', value))); block.append(list); }
  return block;
}
function ranked(title, entries, passageByPid) {
  const block = el('div', null, 'trace-block'); block.append(el('h3', title));
  if (!entries.length) { block.append(el('p', 'Không có dữ liệu ở tầng này.', 'muted')); return block; }
  const rows = entries.slice(0, 5).map((entry, i) => {
    const row = el('div', null, 'ag-table__row'); row.setAttribute('role', 'row');
    row.append(cell(String(i + 1), 'ag-cell ag-num'), cell(entry.citation || entry.pid || 'Chưa rõ'), cell(badge(entry.status || passageByPid.get(entry.pid)?.status))); return row;
  });
  block.append(makeTable(['Hạng', 'Văn bản, điều, khoản', 'Hiệu lực'], rows, '60px minmax(240px,1fr) 165px')); return block;
}
function renderTrace(trace, passages) {
  const byPid = new Map(passages.map(p => [p.pid, p]));
  const scope = trace.time_scope || {};
  const recognition = $('#panel-recognition'); recognition.replaceChildren();
  recognition.append(listBlock('Tham chiếu văn bản', (trace.doc_refs || []).map(r => r.doc_id || r.label || JSON.stringify(r)), 'Không nhận diện được tham chiếu.'));
  const time = el('div', null, 'trace-block'); time.append(el('h3', 'Phạm vi thời gian'), el('p', [scope.kind || 'Không xác định', scope.as_of, scope.evidence].filter(Boolean).join(' · '), 'muted')); recognition.append(time);
  const seeds = $('#panel-seeds'); seeds.replaceChildren();
  if (!(trace.seeds || []).length) seeds.append(el('p', 'Không có dữ liệu hạt giống trong kết quả đã lưu.', 'muted'));
  else {
    const rows = trace.seeds.map(seed => { const row = el('div', null, 'ag-table__row'); row.setAttribute('role', 'row');
      row.append(cell(seed.label || seed.name || seed.id || 'Chưa rõ'), cell(typeof seed.weight === 'number' ? seed.weight.toLocaleString('vi-VN', {maximumFractionDigits: 5}) : 'Chưa có', 'ag-cell ag-num')); return row; });
    seeds.append(makeTable(['Nút', 'Trọng số'], rows, 'minmax(290px,1fr) 140px'));
  }
  const ranking = $('#panel-ranking'); ranking.replaceChildren(ranked('PageRank', trace.ppr || [], byPid), ranked('Vector', trace.vector || [], byPid));
  $('#panel-final').replaceChildren(ranked('Top 5 sau lọc hiệu lực', trace.final || [], byPid));
}
function render(data) {
  $('#empty').hidden = true; $('#answer-section').hidden = false;
  $('#answer-status').textContent = data.refused ? 'Không đủ căn cứ' : 'Có trích dẫn';
  $('#refusal-title').hidden = !data.refused;
  $('#answer-text').textContent = data.answer; $('#answer-explanation').textContent = data.explanation || '';
  const citations = data.citations || []; $('#citation-count').textContent = `${citations.length} đoạn`;
  $('#source-detail').removeAttribute('data-open');
  const rows = citations.flatMap(index => {
    const passage = data.passages[index - 1]; if (!passage) return [];
    const row = el('button', null, 'ag-table__row citation-row'); row.type = 'button'; row.setAttribute('aria-expanded', 'false'); row.setAttribute('aria-controls', 'source-detail');
    row.append(cell(String(index), 'ag-cell ag-num'), cell(passage.citation), cell(badge(passage.status)));
    row.addEventListener('click', () => openSource(passage, row)); return [row];
  });
  $('#citations').replaceChildren(rows.length ? makeTable(['Số', 'Văn bản, điều, khoản', 'Hiệu lực'], rows, '60px minmax(240px,1fr) 165px') : el('p', 'Không có đoạn trích dẫn.', 'muted'));
  renderTrace(data.trace || {}, data.passages || []);
  const graph = $('#panel-graph');
  if (!data.trace_id) {
    graph.replaceChildren(el('p', 'Chưa có dữ liệu đồ thị cho câu hỏi này.', 'muted'));
  } else {
    graph.replaceChildren(el('p', 'Đang tải đồ thị đã lưu.', 'muted'));
    fetch(`/api/subgraph?id=${encodeURIComponent(data.trace_id)}`).then(response => {
      if (!response.ok) throw new Error('Không tải được đồ thị đã lưu.');
      return response.json();
    }).then(value => window.renderDemoGraph(graph, value)).catch(() => graph.replaceChildren(el('p', 'Không tải được đồ thị đã lưu.', 'muted')));
  }
}
form.addEventListener('submit', async event => {
  event.preventDefault(); const value = question.value.trim(); if (!value) { question.focus(); return; }
  error.hidden = true; submit.disabled = true; submit.setAttribute('data-busy', ''); submit.querySelector('.ag-spinner').removeAttribute('data-hidden'); submit.querySelector('.ag-btn__label').textContent = 'Đang tra cứu';
  try {
    const cost = await request('/api/estimate', {question: value});
    if (cost.estimated_usd > 3) throw new Error('Dự toán vượt 3 USD. Cần học viên phê duyệt trước khi chạy.');
    setEstimate(cost); render(await request('/api/ask', {question: value}));
  } catch (exception) { error.textContent = `${exception.message} Câu hỏi vẫn được giữ lại.`; error.hidden = false; }
  finally { submit.disabled = false; submit.removeAttribute('data-busy'); submit.querySelector('.ag-spinner').setAttribute('data-hidden', ''); submit.querySelector('.ag-btn__label').textContent = 'Tra cứu'; }
});
