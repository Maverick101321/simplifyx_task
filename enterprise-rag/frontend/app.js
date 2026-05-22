const API = 'http://localhost:8000';

let authToken = null;
let currentUser = null;

// Sample queries per role
const SAMPLE_QUERIES = {
  admin: [
    "What are the security incidents in Q1 2024?",
    "Show me employee salary bands",
    "What is the IT infrastructure uptime?",
    "What are the GDPR compliance requirements?"
  ],
  hr_manager: [
    "What is the parental leave policy?",
    "How does the performance review process work?",
    "What are the salary bands for each level?",
    "What is the termination procedure?"
  ],
  finance_analyst: [
    "What was Engineering's budget variance in Q1?",
    "Which department overspent in Q4 2024?",
    "What is the total IT spend for 2024?",
    "Show me finance department headcount costs"
  ],
  it_support: [
    "Were there any critical security incidents this year?",
    "What is the system uptime for SAP ERP?",
    "Show recent audit log events",
    "What alerts are currently unresolved?"
  ],
  employee: [
    "How do I request time off?",
    "What is the expense reimbursement process?",
    "How do I contact IT help desk?",
    "What benefits does the company offer?"
  ]
};

// ── Screens ──────────────────────────────────────────────────────────────────

function showScreen(id) {
  document.querySelectorAll('.screen').forEach(s => s.classList.remove('active'));
  document.getElementById(id).style.display = 'flex';
  document.getElementById(id).classList.add('active');
}

// ── Login ─────────────────────────────────────────────────────────────────────

document.querySelectorAll('.user-btn').forEach(btn => {
  btn.addEventListener('click', async () => {
    const username = btn.dataset.user;
    const role = btn.dataset.role;
    const errEl = document.getElementById('login-error');
    errEl.style.display = 'none';
    btn.disabled = true;
    btn.style.opacity = '0.6';

    try {
      const res = await fetch(`${API}/login`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ username, role })
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || 'Login failed');

      authToken = data.token;
      currentUser = data;
      setupChat(data);
      showScreen('chat-screen');
    } catch (e) {
      errEl.textContent = e.message;
      errEl.style.display = 'block';
      btn.disabled = false;
      btn.style.opacity = '1';
    }
  });
});

function setupChat(user) {
  document.getElementById('header-username').textContent = user.name;
  const rb = document.getElementById('header-role-badge');
  rb.textContent = user.role.replace('_', ' ').toUpperCase();
  rb.className = `role-badge ${user.role}`;

  document.getElementById('welcome-text').textContent =
    `Hello ${user.name}! You have ${user.role.replace('_',' ')} access. Ask me anything within your permissions.`;

  const sq = document.getElementById('sample-queries');
  sq.innerHTML = '';
  (SAMPLE_QUERIES[user.role] || []).forEach(q => {
    const btn = document.createElement('button');
    btn.className = 'sample-q';
    btn.textContent = q;
    btn.addEventListener('click', () => {
      document.getElementById('query-input').value = q;
      sendQuery();
    });
    sq.appendChild(btn);
  });
}

// ── Logout ────────────────────────────────────────────────────────────────────

document.getElementById('logout-btn').addEventListener('click', () => {
  authToken = null; currentUser = null;
  document.getElementById('messages').innerHTML = `
    <div class="welcome-msg">
      <div class="welcome-icon">🔍</div>
      <h3>Welcome to Enterprise Intelligence</h3>
      <p id="welcome-text">Ask me anything about company data, policies, systems, or records.</p>
      <div class="sample-queries" id="sample-queries"></div>
    </div>`;
  closeSidebar();
  showScreen('login-screen');
});

// ── Input ─────────────────────────────────────────────────────────────────────

const input = document.getElementById('query-input');
const charCount = document.getElementById('char-count');

input.addEventListener('input', () => {
  charCount.textContent = `${input.value.length} / 500`;
  // auto-grow
  input.style.height = 'auto';
  input.style.height = Math.min(input.scrollHeight, 150) + 'px';
});

input.addEventListener('keydown', e => {
  if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); sendQuery(); }
});
document.getElementById('send-btn').addEventListener('click', sendQuery);

// ── Send Query ────────────────────────────────────────────────────────────────

async function sendQuery() {
  const q = input.value.trim();
  if (!q || !authToken) return;

  input.value = '';
  input.style.height = 'auto';
  charCount.textContent = '0 / 500';
  document.getElementById('send-btn').disabled = true;

  // Remove welcome message if present
  const welcome = document.querySelector('.welcome-msg');
  if (welcome) welcome.remove();

  // Append user message
  appendMessage('user', q);

  // Typing indicator
  const typingId = appendTyping();

  try {
    const res = await fetch(`${API}/query`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ question: q, token: authToken })
    });
    const data = await res.json();
    removeTyping(typingId);
    appendAssistantMessage(data);
  } catch (e) {
    removeTyping(typingId);
    appendMessage('assistant', `⚠️ Connection error: ${e.message}. Is the backend running?`);
  }

  document.getElementById('send-btn').disabled = false;
  input.focus();
}

// ── Message Rendering ─────────────────────────────────────────────────────────

function appendMessage(role, text) {
  const msgs = document.getElementById('messages');
  const div = document.createElement('div');
  div.className = `msg ${role}`;
  div.innerHTML = `
    <div class="msg-meta">${role === 'user' ? 'You' : 'Assistant'} · ${timestamp()}</div>
    <div class="msg-bubble"><div class="answer-text">${escHtml(text)}</div></div>`;
  msgs.appendChild(div);
  scrollToBottom();
}

function appendAssistantMessage(data) {
  const msgs = document.getElementById('messages');
  const div = document.createElement('div');
  const denied = data.access_denied;
  div.className = `msg assistant${denied ? ' denied' : ''}`;

  const confClass = data.confidence === 'n/a' ? 'na' : (data.confidence || 'low');
  const confLabel = denied ? 'BLOCKED' : (data.confidence || 'low').toUpperCase();

  const sourcesBtn = (!denied && data.sources && data.sources.length > 0)
    ? `<button class="view-sources-btn" onclick="showSources(this)">📎 ${data.sources.length} source${data.sources.length>1?'s':''}</button>`
    : '';

  div.innerHTML = `
    <div class="msg-meta">Assistant · ${timestamp()}</div>
    <div class="msg-bubble">
      <div class="answer-text">${escHtml(data.answer)}</div>
      <div class="msg-footer">
        <span class="conf-badge ${confClass}">${confLabel}</span>
        <span class="intent-tag">intent: ${data.intent || 'unknown'} · ${data.chunks_retrieved || 0} chunks</span>
        ${sourcesBtn}
      </div>
    </div>`;

  // Attach source data
  if (data.sources) div.dataset.sources = JSON.stringify(data.sources);
  msgs.appendChild(div);
  scrollToBottom();
}

function showSources(btn) {
  const msgEl = btn.closest('.msg');
  const sources = JSON.parse(msgEl.dataset.sources || '[]');
  renderSidebar(sources);
}

// ── Typing Indicator ──────────────────────────────────────────────────────────

let typingCounter = 0;
function appendTyping() {
  const id = `typing-${typingCounter++}`;
  const msgs = document.getElementById('messages');
  const div = document.createElement('div');
  div.className = 'msg assistant'; div.id = id;
  div.innerHTML = `
    <div class="msg-meta">Assistant</div>
    <div class="msg-bubble"><div class="typing-indicator"><span></span><span></span><span></span></div></div>`;
  msgs.appendChild(div);
  scrollToBottom();
  return id;
}
function removeTyping(id) {
  const el = document.getElementById(id);
  if (el) el.remove();
}

// ── Sidebar ───────────────────────────────────────────────────────────────────

function renderSidebar(sources) {
  const panel = document.getElementById('sources-panel');
  panel.innerHTML = '';

  if (!sources || sources.length === 0) {
    panel.innerHTML = '<p class="no-sources">No sources available.</p>';
    openSidebar();
    return;
  }

  sources.forEach(src => {
    const relevance = Number(src.relevance_score || 0);
    const score = (relevance * 100).toFixed(0);
    const card = document.createElement('div');
    card.className = 'source-card';
    card.innerHTML = `
      <div class="source-card-header">
        <span class="source-filename">${escHtml(src.filename)}</span>
        <span class="source-score">${score}% match</span>
      </div>
      <div class="source-tags">
        <span class="source-tag">${src.doc_type}</span>
        <span class="source-tag">${src.collection}</span>
      </div>
      <div class="source-excerpt">${escHtml(src.excerpt || '')}</div>`;
    panel.appendChild(card);
  });

  openSidebar();
}

function openSidebar() { document.getElementById('sidebar').classList.add('open'); }
function closeSidebar() { document.getElementById('sidebar').classList.remove('open'); }
document.getElementById('close-sidebar').addEventListener('click', closeSidebar);

// ── Helpers ───────────────────────────────────────────────────────────────────

function escHtml(str) {
  return String(str)
    .replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;')
    .replace(/"/g,'&quot;').replace(/\n/g,'<br>');
}

function timestamp() {
  return new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
}

function scrollToBottom() {
  const msgs = document.getElementById('messages');
  msgs.scrollTop = msgs.scrollHeight;
}
