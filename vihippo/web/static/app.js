const form = document.querySelector('#question-form');
const question = document.querySelector('#question');
const estimate = document.querySelector('#estimate');
const error = document.querySelector('#error');
const submit = document.querySelector('#submit');
const section = document.querySelector('#answer-section');
const saved = new URLSearchParams(location.search).get('q') || sessionStorage.getItem('vihippo-draft') || '';
question.value = saved;

document.querySelector('#theme').addEventListener('click', () => {
  const next = document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark';
  document.documentElement.dataset.theme = next;
  localStorage.setItem('vihippo-theme', next);
});

fetch('/api/status').then(r => r.json()).then(data => {
  document.querySelector('#index-status').textContent = data.ready ? 'Chỉ mục sẵn sàng' : 'Chỉ mục đang chuẩn bị';
}).catch(() => { document.querySelector('#index-status').textContent = 'Không kết nối được'; });

async function request(url, payload) {
  const response = await fetch(url, {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(payload)});
  const data = await response.json();
  if (!response.ok) throw new Error(typeof data.detail === 'string' ? data.detail : 'Yêu cầu không hợp lệ.');
  return data;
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
    try {
      const data = await request('/api/estimate', {question: value});
      if (question.value.trim() !== value) return;
      estimate.textContent = `Ước ${data.llm_calls} lượt LLM (${data.llm_input_tokens} vào / ${data.llm_output_tokens} ra), ${data.embedding_calls} lượt embedding (${data.embedding_input_tokens} token) · ${data.estimated_usd.toFixed(3)} USD`;
    } catch { estimate.textContent = 'Không lấy được dự toán. Hãy thử lại.'; }
  }, 250);
}
question.addEventListener('input', updateEstimate);
if (saved) updateEstimate();

function node(tag, text, className) {
  const element = document.createElement(tag);
  if (text !== undefined && text !== null) element.textContent = String(text);
  if (className) element.className = className;
  return element;
}

function showSource(passage) {
  const detail = document.querySelector('#source-detail');
  const statuses = {valid: 'Còn hiệu lực', amended: 'Đã sửa đổi', repealed: 'Đã bãi bỏ', expired: 'Hết hiệu lực', not_yet: 'Chưa có hiệu lực', unknown: 'Chưa rõ'};
  detail.replaceChildren(node('h3', passage.citation), node('p', `Trạng thái: ${statuses[passage.status] || 'Chưa rõ'}`));
  if (passage.status_note) detail.append(node('p', passage.status_note, 'muted'));
  if (passage.superseded_note) detail.append(node('p', passage.superseded_note, 'muted'));
  detail.append(node('p', passage.content));
  detail.hidden = false;
  detail.scrollIntoView({block: 'nearest'});
}

function renderTrace(trace) {
  const container = document.querySelector('#trace-body');
  const grid = node('div', null, 'trace-grid');
  const scope = trace.time_scope;
  const scopeText = typeof scope === 'object' && scope ? `${scope.kind || 'Chưa rõ'}${scope.as_of ? ` · ${scope.as_of}` : ''}${scope.evidence ? ` · ${scope.evidence}` : ''}` : (scope || 'Không xác định');
  const fields = [
    ['Tham chiếu văn bản', (trace.doc_refs || []).map(r => r.doc_id || JSON.stringify(r)).join(', ') || 'Không nhận diện được'],
    ['Phạm vi thời gian', scopeText],
    ['Hạt giống', (trace.seeds || []).map(s => s.label || s.name).join(', ') || 'Không có'],
  ];
  for (const [name, value] of fields) { const block = node('div'); block.append(node('h3', name), node('p', value)); grid.append(block); }
  for (const [name, key] of [['PPR', 'ppr'], ['Vector', 'vector'], ['RRF', 'rrf'], ['Sau lọc hiệu lực', 'final']]) {
    const block = node('div'); block.append(node('h3', name));
    const entries = trace[key] || [];
    if (!entries.length) block.append(node('p', 'Không có kết quả ở tầng này.'));
    else { const list = node('ol'); for (const entry of entries) list.append(node('li', entry.citation || entry.pid)); block.append(list); }
    grid.append(block);
  }
  container.replaceChildren(grid);
}

function render(data) {
  document.querySelector('#empty').hidden = true;
  section.hidden = false;
  document.querySelector('#answer-status').textContent = data.refused ? 'Không đủ căn cứ' : 'Có trích dẫn';
  document.querySelector('#answer-text').textContent = data.answer;
  document.querySelector('#answer-explanation').textContent = data.explanation || '';
  const citations = document.querySelector('#citations');
  citations.replaceChildren();
  document.querySelector('#source-detail').hidden = true;
  for (const index of data.citations || []) {
    const passage = data.passages[index - 1];
    if (!passage) continue;
    const button = node('button', `[${index}] ${passage.citation}`, 'citation-button');
    button.type = 'button';
    button.addEventListener('click', () => showSource(passage));
    citations.append(button);
  }
  renderTrace(data.trace || {});
}

form.addEventListener('submit', async event => {
  event.preventDefault();
  const value = question.value.trim();
  if (!value) { question.focus(); return; }
  error.hidden = true;
  submit.disabled = true;
  submit.textContent = 'Đang tra cứu';
  try {
    const cost = await request('/api/estimate', {question: value});
    if (cost.estimated_usd > 3) throw new Error('Dự toán vượt 3 USD. Cần học viên phê duyệt trước khi chạy.');
    estimate.textContent = `Ước ${cost.llm_calls} lượt LLM (${cost.llm_input_tokens} vào / ${cost.llm_output_tokens} ra), ${cost.embedding_calls} lượt embedding (${cost.embedding_input_tokens} token) · ${cost.estimated_usd.toFixed(3)} USD`;
    const result = await request('/api/ask', {question: value});
    render(result);
  } catch (exception) {
    error.textContent = `${exception.message} Câu hỏi vẫn được giữ lại.`;
    error.hidden = false;
  } finally {
    submit.disabled = false;
    submit.textContent = 'Tra cứu câu hỏi';
  }
});
