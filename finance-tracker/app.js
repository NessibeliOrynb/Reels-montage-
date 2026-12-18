'use strict';
/* =========================================================
   Жеке қаржы — Personal Finance Tracker
   Деректер браузердің localStorage-інде сақталады.
   ========================================================= */

const STORE_KEY = 'jeke-qarjy-v1';

/* ---------- Анықтамалықтар ---------- */
const INCOME_CATS = [
  { id: 'salary',   name: 'Жалақы',                 icon: '💼', color: '#5E9C76' },
  { id: 'business', name: 'Бизнестен түскен пайда', icon: '📈', color: '#4F8FA8' },
  { id: 'client',   name: 'Клиенттен түскен ақша',  icon: '🤝', color: '#8FB86A' },
  { id: 'side',     name: 'Қосымша табыс',          icon: '✨', color: '#C9A96E' },
  { id: 'bonus',    name: 'Сыйақы',                 icon: '🎁', color: '#D98E6A' },
  { id: 'other_in', name: 'Басқа кірістер',         icon: '➕', color: '#9C9184' },
];
const EXPENSE_CATS = [
  { id: 'food',      name: 'Азық-түлік',        icon: '🛒', color: '#5E9C76' },
  { id: 'clothes',   name: 'Киім-кешек',        icon: '👕', color: '#A68BC1' },
  { id: 'rent',      name: 'Пәтерақы',          icon: '🏠', color: '#D98E6A' },
  { id: 'loan',      name: 'Несие',             icon: '💳', color: '#C9705A' },
  { id: 'utilities', name: 'Коммуналдық төлем', icon: '💡', color: '#E0B04F' },
  { id: 'transport', name: 'Жол ақысы',         icon: '🚌', color: '#7A9CC6' },
  { id: 'health',    name: 'Денсаулық',         icon: '🩺', color: '#6FB3B0' },
  { id: 'beauty',    name: 'Сұлулық',           icon: '💅', color: '#D47F9B' },
  { id: 'leisure',   name: 'Демалыс',           icon: '🌴', color: '#8FB86A' },
  { id: 'education', name: 'Оқу',               icon: '📚', color: '#B07D62' },
  { id: 'biz_exp',   name: 'Бизнес шығындары',  icon: '🧾', color: '#7D8A99' },
  { id: 'other_out', name: 'Басқа шығындар',    icon: '📦', color: '#BFAF98' },
];
const ALL_CATS = Object.fromEntries([...INCOME_CATS, ...EXPENSE_CATS].map(c => [c.id, c]));
const GOAL_ICONS = ['🏠', '✈️', '🚗', '🎓', '💍', '💻', '🛡️', '🎯'];

const MONTHS = ['Қаңтар', 'Ақпан', 'Наурыз', 'Сәуір', 'Мамыр', 'Маусым', 'Шілде', 'Тамыз', 'Қыркүйек', 'Қазан', 'Қараша', 'Желтоқсан'];
const MONTHS_SHORT = ['Қаң', 'Ақп', 'Нау', 'Сәу', 'Мам', 'Мау', 'Шіл', 'Там', 'Қыр', 'Қаз', 'Қар', 'Жел'];
const WEEKDAYS = ['Дс', 'Сс', 'Ср', 'Бс', 'Жм', 'Сб', 'Жс'];
const WEEKDAYS_FULL = ['жексенбі', 'дүйсенбі', 'сейсенбі', 'сәрсенбі', 'бейсенбі', 'жұма', 'сенбі'];

const MAX_AMOUNT = 1e12;

/* ---------- Иконкалар ---------- */
const svg = p => `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">${p}</svg>`;
const ICON = {
  home: svg('<path d="M3 10.5 12 3l9 7.5"/><path d="M5 9.5V20a1 1 0 0 0 1 1h4v-6h4v6h4a1 1 0 0 0 1-1V9.5"/>'),
  income: svg('<path d="M12 19V5"/><path d="m5 12 7 7 7-7"/>'),
  expense: svg('<path d="M12 5v14"/><path d="m5 12 7-7 7 7"/>'),
  chart: svg('<path d="M3 3v18h18"/><rect x="7" y="11" width="3" height="6" rx="1"/><rect x="12" y="7" width="3" height="10" rx="1"/><rect x="17" y="13" width="3" height="4" rx="1"/>'),
  card: svg('<rect x="2.5" y="5" width="19" height="14" rx="2.5"/><path d="M2.5 10h19"/><path d="M6.5 15h4"/>'),
  piggy: svg('<path d="M19 9.5c1.2.4 2 1.3 2 2.5"/><path d="M4 11c0-3.3 3.6-6 8-6 1.4 0 2.8.3 4 .8L18.5 4v3.4c.9.9 1.5 2 1.5 3.1v.5h1.5v3H19c-.6 1.1-1.5 2-2.6 2.6V20h-3v-2.6c-.5.1-.9.1-1.4.1s-1 0-1.5-.1V20h-3v-3C5.4 15.9 4 13.6 4 11Z"/><circle cx="15.5" cy="10" r=".6" fill="currentColor"/>'),
  calendar: svg('<rect x="3" y="4.5" width="18" height="16.5" rx="2.5"/><path d="M3 9.5h18M8 2.5v4M16 2.5v4"/><circle cx="8" cy="14" r=".8" fill="currentColor"/><circle cx="12" cy="14" r=".8" fill="currentColor"/><circle cx="16" cy="14" r=".8" fill="currentColor"/>'),
  edit: svg('<path d="M4 20h4L19 9a2.8 2.8 0 0 0-4-4L4 16v4Z"/><path d="m13.5 6.5 4 4"/>'),
  trash: svg('<path d="M4 7h16"/><path d="M10 11v6M14 11v6"/><path d="M6 7l1 12a2 2 0 0 0 2 2h6a2 2 0 0 0 2-2l1-12"/><path d="M9 7V4h6v3"/>'),
  left: svg('<path d="m15 18-6-6 6-6"/>'),
  right: svg('<path d="m9 18 6-6-6-6"/>'),
  wallet: svg('<path d="M20 7V5.5A1.5 1.5 0 0 0 18.5 4H5a2 2 0 0 0 0 4h15v12H5a2 2 0 0 1-2-2V6"/><circle cx="16" cy="14" r="1.2" fill="currentColor"/>'),
  scale: svg('<path d="M12 3v18M5 21h14"/><path d="m5 7 14-2"/><path d="M5 7 2 14a3 3 0 0 0 6 0L5 7ZM19 5l-3 7a3 3 0 0 0 6 0l-3-7Z"/>'),
};

/* ---------- Көмекші функциялар ---------- */
const $ = (s, r = document) => r.querySelector(s);
const pad = n => String(n).padStart(2, '0');
const uid = () => Date.now().toString(36) + Math.random().toString(36).slice(2, 8);
const toDateStr = d => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
const todayStr = () => toDateStr(new Date());
const curMonth = () => todayStr().slice(0, 7);
const round2 = n => Math.round(n * 100) / 100;

function esc(s) {
  return String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
}
function isValidDate(s) {
  if (typeof s !== 'string' || !/^\d{4}-\d{2}-\d{2}$/.test(s)) return false;
  const [y, m, d] = s.split('-').map(Number);
  const dt = new Date(y, m - 1, d);
  return dt.getFullYear() === y && dt.getMonth() === m - 1 && dt.getDate() === d;
}
const isValidMonth = s => typeof s === 'string' && /^\d{4}-(0[1-9]|1[0-2])$/.test(s);
function shiftMonth(mk, delta) {
  let [y, m] = mk.split('-').map(Number);
  m += delta;
  while (m < 1) { m += 12; y--; }
  while (m > 12) { m -= 12; y++; }
  return `${y}-${pad(m)}`;
}
function addMonthsToDate(ds, n) {
  const [y, m, d] = ds.split('-').map(Number);
  const target = new Date(y, m - 1 + n, 1);
  const last = new Date(target.getFullYear(), target.getMonth() + 1, 0).getDate();
  target.setDate(Math.min(d, last));
  return toDateStr(target);
}
function daysBetween(a, b) {
  const [y1, m1, d1] = a.split('-').map(Number);
  const [y2, m2, d2] = b.split('-').map(Number);
  return Math.round((Date.UTC(y2, m2 - 1, d2) - Date.UTC(y1, m1 - 1, d1)) / 86400000);
}
const monthLabel = mk => { const [y, m] = mk.split('-').map(Number); return `${MONTHS[m - 1]} ${y}`; };
const monthShort = mk => { const [y, m] = mk.split('-').map(Number); return `${MONTHS_SHORT[m - 1]} ’${String(y).slice(2)}`; };
const dateLabel = ds => { const [y, m, d] = ds.split('-').map(Number); return `${d} ${MONTHS[m - 1].toLowerCase()} ${y}`; };
const dateLabelShort = ds => { const [, m, d] = ds.split('-').map(Number); return `${d} ${MONTHS[m - 1].toLowerCase()}`; };

/** Теңге форматы: 1 250 000 ₸ */
function fmtNum(n) {
  const r = round2(Math.abs(n));
  let [i, f] = r.toFixed(2).split('.');
  i = i.replace(/\B(?=(\d{3})+(?!\d))/g, '\u00A0');
  return i + (f !== '00' ? ',' + f : '');
}
function fmt(n, sign = false) {
  const prefix = n < 0 ? '−' : (sign && n > 0 ? '+' : '');
  return `${prefix}${fmtNum(n)}\u00A0₸`;
}
function compact(n) {
  const a = Math.abs(n);
  if (a >= 1e9) return (n / 1e9).toFixed(1).replace('.0', '') + ' млрд';
  if (a >= 1e6) return (n / 1e6).toFixed(1).replace('.0', '') + ' млн';
  if (a >= 1e3) return Math.round(n / 1e3) + ' мың';
  return String(Math.round(n));
}
/** Енгізілген соманы тексеру: "125 000", "1250,50" т.б. */
function parseAmount(raw) {
  const s = String(raw ?? '').replace(/[\s\u00A0₸]/g, '').replace(',', '.');
  if (!s) return { error: 'Соманы енгізіңіз' };
  if (!/^\d+(\.\d{1,2})?$/.test(s)) return { error: 'Тек сан енгізіңіз (мысалы: 15 000 немесе 1500,50)' };
  const v = Number(s);
  if (!(v > 0)) return { error: 'Сома 0-ден үлкен болуы керек' };
  if (v > MAX_AMOUNT) return { error: 'Сома тым үлкен' };
  return { value: round2(v) };
}
function parseAmountAllowZero(raw) {
  const s = String(raw ?? '').replace(/[\s\u00A0₸]/g, '').replace(',', '.');
  if (!s) return { value: 0 };
  if (!/^\d+(\.\d{1,2})?$/.test(s)) return { error: 'Тек сан енгізіңіз' };
  const v = Number(s);
  if (v > MAX_AMOUNT) return { error: 'Сома тым үлкен' };
  return { value: round2(v) };
}
const amountInputValue = v => (v == null || v === '' ? '' : fmtNum(v));

/* ---------- Деректер қоймасы ---------- */
let storageOk = true;
function emptyState() { return { transactions: [], debts: [], goals: [] }; }

function sanitize(raw) {
  const st = emptyState();
  if (!raw || typeof raw !== 'object') return st;
  (Array.isArray(raw.transactions) ? raw.transactions : []).forEach(t => {
    if (!t || (t.type !== 'income' && t.type !== 'expense')) return;
    const amount = Number(t.amount);
    if (!(amount > 0) || amount > MAX_AMOUNT || !isValidDate(t.date) || !ALL_CATS[t.category]) return;
    st.transactions.push({ id: String(t.id || uid()), type: t.type, amount: round2(amount), date: t.date, category: t.category, note: String(t.note || '').slice(0, 200), createdAt: Number(t.createdAt) || Date.now() });
  });
  (Array.isArray(raw.debts) ? raw.debts : []).forEach(d => {
    const total = Number(d?.total);
    if (!d || !d.name || !(total > 0)) return;
    st.debts.push({ id: String(d.id || uid()), name: String(d.name).slice(0, 60), total: round2(total), monthly: round2(Math.max(0, Number(d.monthly) || 0)), paid: round2(Math.min(total, Math.max(0, Number(d.paid) || 0))), dueDate: isValidDate(d.dueDate) ? d.dueDate : '', note: String(d.note || '').slice(0, 200), createdAt: Number(d.createdAt) || Date.now() });
  });
  (Array.isArray(raw.goals) ? raw.goals : []).forEach(g => {
    const target = Number(g?.target);
    if (!g || !g.name || !(target > 0)) return;
    st.goals.push({ id: String(g.id || uid()), name: String(g.name).slice(0, 60), icon: GOAL_ICONS.includes(g.icon) ? g.icon : '🎯', target: round2(target), saved: round2(Math.max(0, Number(g.saved) || 0)), deadline: isValidDate(g.deadline) ? g.deadline : '', createdAt: Number(g.createdAt) || Date.now() });
  });
  return st;
}
function load() {
  try {
    const raw = localStorage.getItem(STORE_KEY);
    return raw ? sanitize(JSON.parse(raw)) : emptyState();
  } catch (e) {
    storageOk = false;
    return emptyState();
  }
}
function save() {
  try {
    localStorage.setItem(STORE_KEY, JSON.stringify(state));
    storageOk = true;
  } catch (e) {
    storageOk = false;
    toast('Деректерді сақтау мүмкін болмады. Браузердің жеке (private) режимін өшіріп көріңіз.', 'err');
  }
}

let state = load();

/* ---------- Есептеулер ---------- */
const sum = (list, type) => list.reduce((s, t) => s + (!type || t.type === type ? t.amount : 0), 0);
const txOfMonth = mk => state.transactions.filter(t => t.date.startsWith(mk));
const sortTx = list => [...list].sort((a, b) => (b.date.localeCompare(a.date)) || (b.createdAt - a.createdAt));
function totals() {
  const income = sum(state.transactions, 'income');
  const expense = sum(state.transactions, 'expense');
  const balance = round2(income - expense);
  const savings = state.goals.reduce((s, g) => s + g.saved, 0);
  return { income, expense, balance, savings, free: round2(balance - savings) };
}
function monthStats(mk) {
  const list = txOfMonth(mk);
  const income = sum(list, 'income'), expense = sum(list, 'expense');
  return { mk, list, income, expense, diff: round2(income - expense), rate: income > 0 ? (income - expense) / income * 100 : null };
}
function byCategory(list, type) {
  const map = {};
  list.filter(t => t.type === type).forEach(t => { map[t.category] = (map[t.category] || 0) + t.amount; });
  const total = Object.values(map).reduce((a, b) => a + b, 0);
  return Object.entries(map).map(([id, value]) => ({ ...ALL_CATS[id], id, value, pct: total ? value / total * 100 : 0 }))
    .sort((a, b) => b.value - a.value);
}

/* ---------- UI күйі ---------- */
const ui = {
  view: 'dashboard',
  month: { income: curMonth(), expense: curMonth(), analytics: curMonth(), history: curMonth() },
  calDay: todayStr(),
  calAll: false,
  histType: 'all',
  histCat: 'all',
  histSearch: '',
};

/* ---------- Навигация ---------- */
const VIEWS = {
  dashboard: { title: 'Басты бет',            nav: 'Басты',  icon: 'home',     render: renderDashboard },
  income:    { title: 'Кірістер',             nav: 'Кіріс',  icon: 'income',   render: () => renderTxSection('income') },
  expense:   { title: 'Шығыстар',             nav: 'Шығыс',  icon: 'expense',  render: () => renderTxSection('expense') },
  analytics: { title: 'Қаржылық аналитика',   nav: 'Талдау', icon: 'chart',    render: renderAnalytics },
  debts:     { title: 'Несие және қарыздар',  nav: 'Несие',  icon: 'card',     render: renderDebts },
  savings:   { title: 'Жинақтар',             nav: 'Жинақ',  icon: 'piggy',    render: renderSavings },
  history:   { title: 'Күнтізбе және тарих',  nav: 'Тарих',  icon: 'calendar', render: renderHistory },
};
const SIDE_LABELS = { dashboard: 'Басты бет', income: 'Кіріс', expense: 'Шығыс', analytics: 'Аналитика', debts: 'Несие және қарыз', savings: 'Жинақ', history: 'Күнтізбе және тарих' };

function buildNav() {
  $('#side-nav').innerHTML = Object.entries(VIEWS).map(([k, v]) =>
    `<a href="#${k}" class="nav-link" data-view="${k}">${ICON[v.icon]}<span>${SIDE_LABELS[k]}</span></a>`).join('');
  $('#bottom-nav').innerHTML = Object.entries(VIEWS).map(([k, v]) =>
    `<a href="#${k}" data-view="${k}">${ICON[v.icon]}<span>${v.nav}</span></a>`).join('');
  const d = new Date();
  $('#today-label').textContent = `Бүгін: ${dateLabel(todayStr())}, ${WEEKDAYS_FULL[d.getDay()]}`;
}

function go(view) {
  ui.view = VIEWS[view] ? view : 'dashboard';
  render();
  window.scrollTo({ top: 0 });
}

function render() {
  const v = VIEWS[ui.view];
  $('#page-title').textContent = v.title;
  document.title = `${v.title} — Жеке қаржы`;
  document.querySelectorAll('[data-view]').forEach(a => a.classList.toggle('active', a.dataset.view === ui.view));
  $('#view').innerHTML = v.render();
}

/* ---------- Ортақ компоненттер ---------- */
function monthNav(key) {
  const mk = ui.month[key];
  return `<div class="month-nav">
    <button class="icon-btn" data-action="month-shift" data-key="${key}" data-delta="-1" aria-label="Алдыңғы ай">${ICON.left}</button>
    <div class="month-nav-label">${monthLabel(mk)}<input type="month" value="${mk}" data-bind="month" data-key="${key}" aria-label="Айды таңдау"></div>
    <button class="icon-btn" data-action="month-shift" data-key="${key}" data-delta="1" aria-label="Келесі ай">${ICON.right}</button>
  </div>`;
}

function txRow(t, showDate = true) {
  const c = ALL_CATS[t.category];
  const sub = [showDate ? dateLabel(t.date) : '', t.note ? esc(t.note) : ''].filter(Boolean).join(' · ') || (t.type === 'income' ? 'Кіріс' : 'Шығыс');
  return `<div class="tx">
    <div class="tx-ic" style="background:${c.color}1f">${c.icon}</div>
    <div class="tx-main"><div class="tx-title">${c.name}</div><div class="tx-sub">${sub}</div></div>
    <div class="tx-amt ${t.type}">${t.type === 'income' ? '+' : '−'}${fmtNum(t.amount)}&nbsp;₸</div>
    <div class="tx-act">
      <button class="icon-btn" data-action="edit-tx" data-id="${t.id}" title="Өзгерту" aria-label="Өзгерту">${ICON.edit}</button>
      <button class="icon-btn del" data-action="del-tx" data-id="${t.id}" title="Өшіру" aria-label="Өшіру">${ICON.trash}</button>
    </div>
  </div>`;
}
const emptyBox = (icon, text, extra = '') => `<div class="empty"><div class="empty-ic">${icon}</div><div>${text}</div>${extra}</div>`;

function statCard(label, value, icon, tone, note = '', valueClass = '') {
  return `<div class="card stat">
    <div class="stat-top"><div class="stat-ic ${tone}">${ICON[icon]}</div>${label}</div>
    <div class="stat-value num ${valueClass}">${value}</div>
    ${note ? `<div class="stat-note">${note}</div>` : ''}
  </div>`;
}

function catBars(items, limit = 99) {
  if (!items.length) return emptyBox('🌿', 'Бұл айда дерек жоқ');
  return `<div class="cat-bars">${items.slice(0, limit).map(c => `
    <div>
      <div class="cat-bar-top"><span class="name"><span class="dot" style="background:${c.color}"></span><span>${c.icon} ${c.name}</span></span>
      <span class="val">${fmt(c.value)}<small>${c.pct.toFixed(1)}%</small></span></div>
      <div class="progress thin"><div style="width:${c.pct.toFixed(2)}%;background:${c.color}"></div></div>
    </div>`).join('')}</div>`;
}

/* ================= 1. Басты бет ================= */
function renderDashboard() {
  const T = totals();
  const M = monthStats(curMonth());
  const recent = sortTx(state.transactions).slice(0, 8);
  const topExp = byCategory(M.list, 'expense');
  const debtLeft = state.debts.reduce((s, d) => s + Math.max(0, d.total - d.paid), 0);
  const goalTarget = state.goals.reduce((s, g) => s + g.target, 0);
  const isEmpty = !state.transactions.length && !state.debts.length && !state.goals.length;

  return `
  <div class="grid" style="grid-template-columns:minmax(0,1fr)">
    <div class="card hero">
      <div class="hero-label">Жалпы баланс</div>
      <div class="hero-value num ${T.balance < 0 ? 'neg' : ''}">${fmt(T.balance)}</div>
      <div class="hero-note">Барлық уақыттағы кіріс: <b class="num">${fmt(T.income)}</b> · шығыс: <b class="num">${fmt(T.expense)}</b></div>
      <div class="hero-actions">
        <button class="btn primary" data-action="add-income">+ Кіріс қосу</button>
        <button class="btn ghost" data-action="add-expense">− Шығыс қосу</button>
        ${isEmpty ? '<button class="btn ghost" data-action="demo">Демо деректерді жүктеу</button>' : ''}
      </div>
    </div>
  </div>

  <div class="grid grid-4 mt">
    ${statCard('Осы айдағы кіріс', fmt(M.income), 'income', 'green', `${monthLabel(curMonth())} · ${M.list.filter(t => t.type === 'income').length} операция`, 'pos')}
    ${statCard('Осы айдағы шығыс', fmt(M.expense), 'expense', 'red', `${M.list.filter(t => t.type === 'expense').length} операция`)}
    ${statCard('Қалған ақша', fmt(T.free), 'wallet', 'beige', `Баланс − жинақтағы ақша (${fmt(T.savings)})`, T.free < 0 ? 'neg' : '')}
    ${statCard('Кіріс пен шығыс айырмасы', fmt(M.diff, true), 'scale', M.diff >= 0 ? 'green' : 'red', M.rate == null ? 'Осы айда кіріс жоқ' : `Үнемдеу деңгейі: ${M.rate.toFixed(1)}%`, M.diff >= 0 ? 'pos' : 'neg')}
  </div>

  <div class="split mt">
    <div class="card">
      <div class="card-head"><h2 class="card-title">Соңғы енгізілген операциялар</h2><a href="#history" class="btn small ghost">Барлығы</a></div>
      ${recent.length ? `<div class="tx-list">${recent.map(t => txRow(t)).join('')}</div>`
        : emptyBox('🧾', 'Әзірге операция жоқ. Алғашқы кірісіңізді немесе шығысыңызды қосыңыз.')}
    </div>
    <div class="stack">
      <div class="card">
        <div class="card-head"><h2 class="card-title">Осы айдың шығыстары</h2><a href="#analytics" class="btn small ghost">Талдау</a></div>
        ${catBars(topExp, 5)}
      </div>
      <div class="card">
        <div class="card-head"><h2 class="card-title">Қысқаша</h2></div>
        <div class="kv" style="margin:0">
          <div class="kv-item"><div class="k">Жинақта</div><div class="v num pos">${fmt(T.savings)}</div></div>
          <div class="kv-item"><div class="k">Жинақ мақсаты</div><div class="v num">${fmt(goalTarget)}</div></div>
          <div class="kv-item"><div class="k">Қалған қарыз</div><div class="v num ${debtLeft > 0 ? 'neg' : ''}">${fmt(debtLeft)}</div></div>
          <div class="kv-item"><div class="k">Белсенді несие</div><div class="v">${state.debts.filter(d => d.paid < d.total).length}</div></div>
        </div>
      </div>
    </div>
  </div>`;
}

/* ================= 2–3. Кіріс / Шығыс ================= */
function txFields(type, tx = {}) {
  const cats = type === 'income' ? INCOME_CATS : EXPENSE_CATS;
  const p = type; // id префиксі
  return `
  <div class="field" data-field="amount">
    <label for="${p}-amount">Сомасы</label>
    <div class="amount-input"><input id="${p}-amount" name="amount" inputmode="decimal" placeholder="0" autocomplete="off" value="${amountInputValue(tx.amount)}" data-bind="amount"><span>₸</span></div>
    <small class="err" data-err="amount"></small>
  </div>
  <div class="field" data-field="date">
    <label for="${p}-date">Күні</label>
    <input id="${p}-date" type="date" name="date" value="${tx.date || todayStr()}">
    <small class="err" data-err="date"></small>
  </div>
  <div class="field" data-field="category">
    <span class="field-label">${type === 'income' ? 'Кіріс түрі' : 'Шығыс категориясы'}</span>
    <div class="chips" role="radiogroup">${cats.map(c => `
      <label class="chip"><input type="radio" name="category" value="${c.id}" ${tx.category === c.id ? 'checked' : ''}><span><span class="chip-ic">${c.icon}</span>${c.name}</span></label>`).join('')}
    </div>
    <small class="err" data-err="category"></small>
  </div>
  <div class="field" data-field="note">
    <label for="${p}-note">Түсініктеме <span class="hint">(міндетті емес)</span></label>
    <input id="${p}-note" type="text" name="note" maxlength="200" placeholder="${type === 'income' ? 'Мысалы: желтоқсан айының жалақысы' : 'Мысалы: Magnum, апталық азық-түлік'}" value="${esc(tx.note || '')}">
    <small class="err" data-err="note"></small>
  </div>`;
}

function validateTx(form, type) {
  const fd = new FormData(form);
  const errors = {};
  const a = parseAmount(fd.get('amount'));
  if (a.error) errors.amount = a.error;
  const date = String(fd.get('date') || '');
  if (!date) errors.date = 'Күнді таңдаңыз';
  else if (!isValidDate(date)) errors.date = 'Күн дұрыс емес';
  else if (date < '2000-01-01') errors.date = '2000 жылдан бұрынғы күнді енгізуге болмайды';
  else if (daysBetween(todayStr(), date) > 366) errors.date = 'Бір жылдан артық алдағы күнді енгізуге болмайды';
  const category = fd.get('category');
  const cats = type === 'income' ? INCOME_CATS : EXPENSE_CATS;
  if (!category || !cats.some(c => c.id === category)) errors.category = 'Категорияны таңдаңыз';
  const note = String(fd.get('note') || '').trim();
  if (note.length > 200) errors.note = 'Түсініктеме 200 таңбадан аспауы керек';
  return { errors, data: { amount: a.value, date, category, note } };
}

function showErrors(form, errors) {
  form.querySelectorAll('[data-err]').forEach(el => { el.textContent = ''; });
  form.querySelectorAll('.field.invalid').forEach(el => el.classList.remove('invalid'));
  const keys = Object.keys(errors);
  keys.forEach(k => {
    const el = form.querySelector(`[data-err="${k}"]`);
    if (el) el.textContent = errors[k];
    form.querySelector(`[data-field="${k}"]`)?.classList.add('invalid');
  });
  if (keys.length) {
    const first = form.querySelector(`[data-field="${keys[0]}"] input`);
    first?.focus({ preventScroll: true });
    form.querySelector(`[data-field="${keys[0]}"]`)?.scrollIntoView({ block: 'center', behavior: 'smooth' });
    return false;
  }
  return true;
}

function addTx(type, data) {
  state.transactions.push({ id: uid(), type, ...data, createdAt: Date.now() });
  save();
}

function renderTxSection(type) {
  const mk = ui.month[type];
  const list = sortTx(txOfMonth(mk).filter(t => t.type === type));
  const total = sum(list);
  const cats = byCategory(list, type);
  const prev = sum(txOfMonth(shiftMonth(mk, -1)), type);
  const change = prev > 0 ? (total - prev) / prev * 100 : null;
  const isInc = type === 'income';

  return `
  <div class="split-form">
    <div class="card">
      <div class="card-head"><h2 class="card-title">${isInc ? 'Жаңа кіріс қосу' : 'Жаңа шығыс қосу'}</h2></div>
      <form class="form" data-form="tx" data-type="${type}" novalidate>
        ${txFields(type)}
        <button class="btn primary block" type="submit">${isInc ? 'Кірісті сақтау' : 'Шығысты сақтау'}</button>
      </form>
    </div>
    <div class="stack">
      <div class="card">
        <div class="card-head"><h2 class="card-title">${isInc ? 'Айлық кіріс' : 'Айлық шығыс'}</h2>${monthNav(type)}</div>
        <div class="stat-value num ${isInc ? 'pos' : ''}" style="font-size:30px">${fmt(total)}</div>
        <div class="stat-note" style="margin-bottom:18px">${list.length} операция${change == null ? '' : ` · өткен аймен салыстырғанда <b class="${(change >= 0) === isInc ? 'pos' : 'neg'}">${change >= 0 ? '+' : ''}${change.toFixed(1)}%</b>`}</div>
        ${catBars(cats)}
      </div>
      <div class="card">
        <div class="card-head"><h2 class="card-title">${monthLabel(mk)} — операциялар</h2></div>
        ${list.length ? `<div class="tx-list">${list.map(t => txRow(t)).join('')}</div>` : emptyBox(isInc ? '💰' : '🧾', 'Бұл айда операция жоқ')}
      </div>
    </div>
  </div>`;
}

/* ================= 4. Аналитика ================= */
function niceMax(v) {
  if (v <= 0) return 1000;
  const p = 10 ** Math.floor(Math.log10(v));
  const n = v / p;
  return (n <= 1 ? 1 : n <= 2 ? 2 : n <= 2.5 ? 2.5 : n <= 5 ? 5 : 10) * p;
}
function barChart(months) {
  const W = 680, H = 280, pl = 58, pr = 10, pt = 14, pb = 38;
  const max = niceMax(Math.max(0, ...months.flatMap(m => [m.income, m.expense])));
  const ch = H - pt - pb, cw = (W - pl - pr) / months.length;
  const bw = Math.min(26, cw * 0.3);
  let g = '';
  for (let i = 0; i <= 4; i++) {
    const y = pt + ch * (1 - i / 4);
    g += `<line class="grid-line" x1="${pl}" x2="${W - pr}" y1="${y}" y2="${y}"/><text class="axis" x="${pl - 8}" y="${y + 4}" text-anchor="end">${compact(max * i / 4)}</text>`;
  }
  months.forEach((m, i) => {
    const cx = pl + cw * i + cw / 2, base = pt + ch;
    const hI = ch * m.income / max, hE = ch * m.expense / max;
    const r = (h) => Math.min(6, h / 2);
    g += `<rect class="bar" x="${cx - bw - 3}" y="${base - hI}" width="${bw}" height="${Math.max(hI, 0)}" rx="${r(hI)}" fill="#5E9C76"><title>${monthLabel(m.mk)} — кіріс: ${fmt(m.income)}</title></rect>`;
    g += `<rect class="bar" x="${cx + 3}" y="${base - hE}" width="${bw}" height="${Math.max(hE, 0)}" rx="${r(hE)}" fill="#D9937D"><title>${monthLabel(m.mk)} — шығыс: ${fmt(m.expense)}</title></rect>`;
    g += `<text class="axis-x" x="${cx}" y="${H - 12}" text-anchor="middle">${monthShort(m.mk)}</text>`;
  });
  return `<svg class="chart" viewBox="0 0 ${W} ${H}" role="img" aria-label="Айлық кіріс пен шығыс графигі">${g}</svg>`;
}
function lineChart(months) {
  const W = 1000, H = 250, pl = 62, pr = 20, pt = 18, pb = 34;
  const vals = months.map(m => m.diff);
  const lo = Math.min(0, ...vals), hi = Math.max(0, ...vals);
  const span = niceMax(Math.max(hi - lo, 1));
  const min = lo < 0 ? -niceMax(-lo) : 0;
  const max = Math.max(hi > 0 ? niceMax(hi) : 0, min + span * (lo < 0 && hi <= 0 ? 0.25 : 0));
  const ch = H - pt - pb, cw = (W - pl - pr) / (months.length - 1 || 1);
  const y = v => pt + ch * (1 - (v - min) / ((max - min) || 1));
  let g = '';
  [min, (min + max) / 2, max].forEach(v => {
    g += `<line class="grid-line" x1="${pl}" x2="${W - pr}" y1="${y(v)}" y2="${y(v)}"/><text class="axis" x="${pl - 8}" y="${y(v) + 4}" text-anchor="end">${compact(v)}</text>`;
  });
  if (min < 0 && max > 0) g += `<line x1="${pl}" x2="${W - pr}" y1="${y(0)}" y2="${y(0)}" stroke="#C9BFAE" stroke-dasharray="4 4"/>`;
  const pts = months.map((m, i) => [pl + cw * i, y(m.diff)]);
  const path = pts.map((p, i) => `${i ? 'L' : 'M'}${p[0].toFixed(1)} ${p[1].toFixed(1)}`).join(' ');
  const area = `${path} L${pts[pts.length - 1][0]} ${y(Math.max(min, 0))} L${pts[0][0]} ${y(Math.max(min, 0))} Z`;
  g += `<defs><linearGradient id="lg" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stop-color="#5E9C76" stop-opacity=".22"/><stop offset="1" stop-color="#5E9C76" stop-opacity="0"/></linearGradient></defs>`;
  g += `<path d="${area}" fill="url(#lg)"/><path d="${path}" fill="none" stroke="#5E9C76" stroke-width="2.5" stroke-linejoin="round"/>`;
  pts.forEach((p, i) => {
    const m = months[i];
    g += `<circle cx="${p[0]}" cy="${p[1]}" r="5" fill="#fff" stroke="${m.diff >= 0 ? '#5E9C76' : '#C9705A'}" stroke-width="2.5"><title>${monthLabel(m.mk)}: ${fmt(m.diff, true)}</title></circle>`;
    g += `<text class="axis-x" x="${p[0]}" y="${H - 10}" text-anchor="middle">${monthShort(m.mk)}</text>`;
  });
  return `<svg class="chart" viewBox="0 0 ${W} ${H}" role="img" aria-label="Айлық айырма динамикасы">${g}</svg>`;
}
function donut(items, total) {
  const r = 70, C = 2 * Math.PI * r;
  let off = 0;
  const segs = items.map(it => {
    const len = C * it.value / total;
    const vis = items.length > 1 ? Math.max(len - 2, 0.5) : len;
    const s = `<circle class="seg" r="${r}" cx="100" cy="100" fill="none" stroke="${it.color}" stroke-width="26" stroke-dasharray="${vis} ${C - vis}" stroke-dashoffset="${-off}" transform="rotate(-90 100 100)"><title>${it.name}: ${fmt(it.value)} (${it.pct.toFixed(1)}%)</title></circle>`;
    off += len;
    return s;
  }).join('');
  return `<svg class="donut" viewBox="0 0 200 200" role="img" aria-label="Шығындар диаграммасы">
    <circle r="${r}" cx="100" cy="100" fill="none" stroke="#F4EEE4" stroke-width="26"/>${segs}
    <text x="100" y="94" text-anchor="middle" class="donut-label">Барлық шығыс</text>
    <text x="100" y="117" text-anchor="middle" class="donut-val">${compact(total)} ₸</text></svg>`;
}

function renderAnalytics() {
  const mk = ui.month.analytics;
  const M = monthStats(mk);
  const months = Array.from({ length: 6 }, (_, i) => monthStats(shiftMonth(mk, i - 5)));
  const exp = byCategory(M.list, 'expense');
  const inc = byCategory(M.list, 'income');
  const top = exp[0];
  const sixAll = months.flatMap(m => m.list);
  const top6 = byCategory(sixAll, 'expense')[0];
  const tot6 = { income: sum(sixAll, 'income'), expense: sum(sixAll, 'expense') };
  const avgExp = tot6.expense / 6;
  const daysInMonth = new Date(+mk.slice(0, 4), +mk.slice(5, 7), 0).getDate();
  const daysPassed = mk === curMonth() ? new Date().getDate() : daysInMonth;

  return `
  <div class="card-head" style="margin-bottom:18px">
    <div class="card-sub">Таңдалған ай және оған дейінгі 6 ай бойынша талдау</div>
    ${monthNav('analytics')}
  </div>

  <div class="grid grid-4">
    ${statCard('Айдағы кіріс', fmt(M.income), 'income', 'green', '', 'pos')}
    ${statCard('Айдағы шығыс', fmt(M.expense), 'expense', 'red', `Күніне орташа: ${fmt(round2(M.expense / daysPassed))}`)}
    ${statCard('Айырмашылық', fmt(M.diff, true), 'scale', M.diff >= 0 ? 'green' : 'red', M.rate == null ? '—' : `Үнемдеу: ${M.rate.toFixed(1)}%`, M.diff >= 0 ? 'pos' : 'neg')}
    ${statCard('6 айлық орташа шығыс', fmt(round2(avgExp)), 'chart', 'beige', `6 айда барлығы: ${fmt(tot6.expense)}`)}
  </div>

  <div class="split mt">
    <div class="card">
      <div class="card-head"><h2 class="card-title">Айлық кіріс пен шығыс</h2>
        <div class="legend"><span><i class="dot" style="background:#5E9C76"></i>Кіріс</span><span><i class="dot" style="background:#D9937D"></i>Шығыс</span></div></div>
      ${barChart(months)}
    </div>
    <div class="card">
      <div class="card-head"><h2 class="card-title">Ең көп ақша жұмсалған категория</h2></div>
      ${top ? `<div class="top-cat">
          <div class="top-cat-ic" style="background:${top.color}22">${top.icon}</div>
          <div><div class="card-sub">${monthLabel(mk)}</div><div class="top-cat-name">${top.name}</div>
          <div class="top-cat-val num">${fmt(top.value)}</div><div class="card-sub">Барлық шығыстың ${top.pct.toFixed(1)}%-ы</div></div>
        </div>` : emptyBox('🌿', 'Бұл айда шығыс жоқ')}
      ${top6 ? `<div style="border-top:1px solid var(--border);margin-top:18px;padding-top:16px">
          <div class="card-sub">Соңғы 6 айда ең көп:</div>
          <div style="font-weight:650;margin-top:4px">${top6.icon} ${top6.name} — <span class="num">${fmt(top6.value)}</span> <span class="card-sub">(${top6.pct.toFixed(1)}%)</span></div>
        </div>` : ''}
    </div>
  </div>

  <div class="grid grid-2 mt">
    <div class="card">
      <div class="card-head"><h2 class="card-title">Шығындар категория бойынша</h2><span class="card-sub">${monthLabel(mk)}</span></div>
      ${exp.length ? `<div class="donut-wrap">${donut(exp, M.expense)}${catBars(exp)}</div>` : emptyBox('🌿', 'Бұл айда шығыс жоқ')}
    </div>
    <div class="card">
      <div class="card-head"><h2 class="card-title">Кірістер көзі бойынша</h2><span class="card-sub">${monthLabel(mk)}</span></div>
      ${inc.length ? `<div class="donut-wrap">${donut(inc, M.income).replace('Барлық шығыс', 'Барлық кіріс').replace('Шығындар диаграммасы', 'Кірістер диаграммасы')}${catBars(inc)}</div>` : emptyBox('💰', 'Бұл айда кіріс жоқ')}
    </div>
  </div>

  <div class="card mt">
    <div class="card-head"><h2 class="card-title">Кіріс пен шығыс айырмасының динамикасы</h2><span class="card-sub">Соңғы 6 ай</span></div>
    ${lineChart(months)}
  </div>

  <div class="card mt">
    <div class="card-head"><h2 class="card-title">Соңғы 6 айдың қаржылық статистикасы</h2></div>
    <div class="table-wrap"><table class="stats">
      <thead><tr><th>Ай</th><th>Кіріс</th><th>Шығыс</th><th>Айырма</th><th>Үнемдеу</th></tr></thead>
      <tbody>${months.slice().reverse().map(m => `<tr>
        <td><b>${monthLabel(m.mk)}</b></td><td class="pos">${fmt(m.income)}</td><td>${fmt(m.expense)}</td>
        <td class="${m.diff >= 0 ? 'pos' : 'neg'}">${fmt(m.diff, true)}</td>
        <td>${m.rate == null ? '—' : `<span class="badge ${m.rate >= 0 ? 'green' : 'red'}">${m.rate.toFixed(1)}%</span>`}</td></tr>`).join('')}</tbody>
      <tfoot><tr><td>Барлығы</td><td class="pos">${fmt(tot6.income)}</td><td>${fmt(tot6.expense)}</td>
        <td class="${tot6.income - tot6.expense >= 0 ? 'pos' : 'neg'}">${fmt(round2(tot6.income - tot6.expense), true)}</td>
        <td>${tot6.income > 0 ? ((tot6.income - tot6.expense) / tot6.income * 100).toFixed(1) + '%' : '—'}</td></tr></tfoot>
    </table></div>
  </div>`;
}

/* ================= 5. Несие және қарыздар ================= */
function renderDebts() {
  const totalDebt = state.debts.reduce((s, d) => s + d.total, 0);
  const paid = state.debts.reduce((s, d) => s + d.paid, 0);
  const monthly = state.debts.filter(d => d.paid < d.total).reduce((s, d) => s + d.monthly, 0);
  const pct = totalDebt ? paid / totalDebt * 100 : 0;
  const list = [...state.debts].sort((a, b) => ((a.paid >= a.total) - (b.paid >= b.total)) || (a.dueDate || '9').localeCompare(b.dueDate || '9'));

  return `
  <div class="grid grid-4">
    ${statCard('Жалпы қарыз', fmt(totalDebt), 'card', 'beige')}
    ${statCard('Төленген', fmt(paid), 'income', 'green', `${pct.toFixed(1)}% төленді`, 'pos')}
    ${statCard('Қалған қарыз', fmt(round2(totalDebt - paid)), 'expense', 'red', '', totalDebt - paid > 0 ? 'neg' : '')}
    ${statCard('Ай сайынғы төлем', fmt(monthly), 'calendar', 'beige', 'Белсенді несиелер бойынша')}
  </div>
  <div class="card-head mt" style="margin-bottom:14px">
    <h2 class="card-title">Несиелер мен қарыздар тізімі</h2>
    <button class="btn primary" data-action="debt-add">+ Несие қосу</button>
  </div>
  ${list.length ? `<div class="grid grid-3">${list.map(debtCard).join('')}</div>`
    : `<div class="card">${emptyBox('💳', 'Несие немесе қарыз әлі қосылмаған', '<button class="btn primary" data-action="debt-add">+ Бірінші несиені қосу</button>')}</div>`}`;
}
function debtCard(d) {
  const left = round2(Math.max(0, d.total - d.paid));
  const pct = d.total ? Math.min(100, d.paid / d.total * 100) : 0;
  const done = left <= 0;
  let badge = '';
  if (done) badge = '<span class="badge green">Толық төленді ✓</span>';
  else if (d.dueDate) {
    const n = daysBetween(todayStr(), d.dueDate);
    badge = n < 0 ? `<span class="badge red">Мерзімі ${-n} күн өтті</span>` : n === 0 ? '<span class="badge red">Бүгін төлеу керек</span>' : `<span class="badge ${n <= 5 ? 'red' : 'beige'}">${n} күн қалды</span>`;
  }
  const monthsLeft = !done && d.monthly > 0 ? Math.ceil(left / d.monthly) : 0;
  return `<div class="card item-card">
    <div class="item-head">
      <div class="item-ic">${done ? '✅' : '💳'}</div>
      <div style="flex:1;min-width:0"><div class="item-name">${esc(d.name)}</div><div class="card-sub">${d.note ? esc(d.note) : (monthsLeft ? `Шамамен ${monthsLeft} ай қалды` : '')}</div></div>
      ${badge}
    </div>
    <div class="kv">
      <div class="kv-item"><div class="k">Жалпы қарыз</div><div class="v num">${fmt(d.total)}</div></div>
      <div class="kv-item"><div class="k">Ай сайынғы төлем</div><div class="v num">${fmt(d.monthly)}</div></div>
      <div class="kv-item"><div class="k">Төленген сома</div><div class="v num pos">${fmt(d.paid)}</div></div>
      <div class="kv-item"><div class="k">Қалған қарыз</div><div class="v num ${done ? '' : 'neg'}">${fmt(left)}</div></div>
      <div class="kv-item"><div class="k">Төлем күні</div><div class="v">${d.dueDate ? dateLabel(d.dueDate) : '—'}</div></div>
    </div>
    <div class="pct-row"><span>Төленді</span><b>${pct.toFixed(1)}%</b></div>
    <div class="progress"><div style="width:${pct.toFixed(2)}%"></div></div>
    <div class="item-actions" style="margin-top:16px">
      ${done ? '' : `<button class="btn small primary" data-action="debt-pay" data-id="${d.id}">Төлем жасау</button>`}
      <button class="btn small ghost" data-action="debt-edit" data-id="${d.id}">Өзгерту</button>
      <button class="btn small ghost" data-action="debt-del" data-id="${d.id}" style="color:var(--red-d)">Өшіру</button>
    </div>
  </div>`;
}
function debtFields(d = {}) {
  return `
  <div class="field" data-field="name"><label>Несие атауы</label><input type="text" name="name" maxlength="60" placeholder="Мысалы: Автонесие" value="${esc(d.name || '')}"><small class="err" data-err="name"></small></div>
  <div class="field" data-field="total"><label>Жалпы қарыз сомасы</label><div class="amount-input"><input name="total" inputmode="decimal" placeholder="0" value="${amountInputValue(d.total)}" data-bind="amount"><span>₸</span></div><small class="err" data-err="total"></small></div>
  <div class="field" data-field="monthly"><label>Ай сайынғы төлем</label><div class="amount-input"><input name="monthly" inputmode="decimal" placeholder="0" value="${amountInputValue(d.monthly)}" data-bind="amount"><span>₸</span></div><small class="err" data-err="monthly"></small></div>
  <div class="field" data-field="paid"><label>Төленген сома</label><div class="amount-input"><input name="paid" inputmode="decimal" placeholder="0" value="${amountInputValue(d.paid ?? 0)}" data-bind="amount"><span>₸</span></div><small class="err" data-err="paid"></small></div>
  <div class="field" data-field="dueDate"><label>Келесі төлем күні</label><input type="date" name="dueDate" value="${d.dueDate || ''}"><small class="err" data-err="dueDate"></small></div>
  <div class="field" data-field="note"><label>Түсініктеме <span class="hint">(міндетті емес)</span></label><input type="text" name="note" maxlength="200" placeholder="Банк, пайыздық мөлшерлеме т.б." value="${esc(d.note || '')}"></div>`;
}
function validateDebt(form) {
  const fd = new FormData(form);
  const errors = {};
  const name = String(fd.get('name') || '').trim();
  if (!name) errors.name = 'Атауын енгізіңіз';
  const total = parseAmount(fd.get('total'));
  if (total.error) errors.total = total.error;
  const monthly = parseAmount(fd.get('monthly'));
  if (monthly.error) errors.monthly = monthly.error;
  else if (!total.error && monthly.value > total.value) errors.monthly = 'Ай сайынғы төлем жалпы сомадан аспауы керек';
  const paid = parseAmountAllowZero(fd.get('paid'));
  if (paid.error) errors.paid = paid.error;
  else if (!total.error && paid.value > total.value) errors.paid = 'Төленген сома жалпы қарыздан аспауы керек';
  const dueDate = String(fd.get('dueDate') || '');
  if (dueDate && !isValidDate(dueDate)) errors.dueDate = 'Күн дұрыс емес';
  return { errors, data: { name, total: total.value, monthly: monthly.value, paid: paid.value, dueDate, note: String(fd.get('note') || '').trim() } };
}

/* ================= 6. Жинақ ================= */
function renderSavings() {
  const saved = state.goals.reduce((s, g) => s + g.saved, 0);
  const target = state.goals.reduce((s, g) => s + g.target, 0);
  const pct = target ? Math.min(100, saved / target * 100) : 0;
  return `
  <div class="grid grid-3">
    ${statCard('Барлық жинақ', fmt(saved), 'piggy', 'green', '', 'pos')}
    ${statCard('Мақсатты сома', fmt(target), 'chart', 'beige')}
    ${statCard('Жалпы прогресс', pct.toFixed(1) + '%', 'income', 'green', `Тағы ${fmt(Math.max(0, round2(target - saved)))} жинау керек`)}
  </div>
  <div class="card-head mt" style="margin-bottom:14px">
    <h2 class="card-title">Жинақ мақсаттары</h2>
    <button class="btn primary" data-action="goal-add">+ Мақсат қосу</button>
  </div>
  ${state.goals.length ? `<div class="grid grid-3">${state.goals.map(goalCard).join('')}</div>`
    : `<div class="card">${emptyBox('🐷', 'Әзірге жинақ мақсаты жоқ. Мысалы: үй алуға, демалысқа жинақ.', '<button class="btn primary" data-action="goal-add">+ Бірінші мақсатты қосу</button>')}</div>`}`;
}
function goalCard(g) {
  const pct = Math.min(100, g.saved / g.target * 100);
  const left = Math.max(0, round2(g.target - g.saved));
  const done = left <= 0;
  let plan = '';
  if (!done && g.deadline) {
    const days = daysBetween(todayStr(), g.deadline);
    if (days < 0) plan = '<span class="badge red">Мерзімі өтті</span>';
    else {
      const months = Math.max(1, Math.ceil(days / 30.44));
      plan = `<div class="hint" style="margin-top:10px">Мерзімге дейін ${months} ай. Айына <b class="num" style="color:var(--text)">${fmt(Math.ceil(left / months))}</b> салу керек.</div>`;
    }
  }
  return `<div class="card item-card">
    <div class="item-head">
      <div class="item-ic" style="background:var(--green-l)">${g.icon}</div>
      <div style="flex:1;min-width:0"><div class="item-name">${esc(g.name)}</div><div class="card-sub">${g.deadline ? 'Мерзімі: ' + dateLabel(g.deadline) : 'Мерзімсіз'}</div></div>
      ${done ? '<span class="badge green">Мақсат орындалды 🎉</span>' : ''}
    </div>
    <div class="kv">
      <div class="kv-item"><div class="k">Жиналған</div><div class="v num pos">${fmt(g.saved)}</div></div>
      <div class="kv-item"><div class="k">Мақсат</div><div class="v num">${fmt(g.target)}</div></div>
      <div class="kv-item"><div class="k">Қалғаны</div><div class="v num">${fmt(left)}</div></div>
    </div>
    <div class="pct-row"><span>Прогресс</span><b>${pct.toFixed(1)}%</b></div>
    <div class="progress ${done ? '' : 'warm'}"><div style="width:${pct.toFixed(2)}%"></div></div>
    ${plan}
    <div class="item-actions" style="margin-top:16px">
      <button class="btn small primary" data-action="goal-deposit" data-id="${g.id}">Ақша салу / алу</button>
      <button class="btn small ghost" data-action="goal-edit" data-id="${g.id}">Өзгерту</button>
      <button class="btn small ghost" data-action="goal-del" data-id="${g.id}" style="color:var(--red-d)">Өшіру</button>
    </div>
  </div>`;
}
function goalFields(g = {}) {
  const icon = g.icon || '🎯';
  return `
  <div class="field" data-field="name"><label>Мақсат атауы</label><input type="text" name="name" maxlength="60" placeholder="Мысалы: Үй алуға жинақ" value="${esc(g.name || '')}"><small class="err" data-err="name"></small></div>
  <div class="field"><span class="field-label">Белгіше</span><div class="chips" style="grid-template-columns:repeat(8,1fr)">${GOAL_ICONS.map(i => `<label class="chip"><input type="radio" name="icon" value="${i}" ${i === icon ? 'checked' : ''}><span style="justify-content:center;font-size:20px;padding:8px 0">${i}</span></label>`).join('')}</div></div>
  <div class="field" data-field="target"><label>Мақсатты сома</label><div class="amount-input"><input name="target" inputmode="decimal" placeholder="0" value="${amountInputValue(g.target)}" data-bind="amount"><span>₸</span></div><small class="err" data-err="target"></small></div>
  <div class="field" data-field="saved"><label>Жиналған сома</label><div class="amount-input"><input name="saved" inputmode="decimal" placeholder="0" value="${amountInputValue(g.saved ?? 0)}" data-bind="amount"><span>₸</span></div><small class="err" data-err="saved"></small></div>
  <div class="field" data-field="deadline"><label>Мерзімі <span class="hint">(міндетті емес)</span></label><input type="date" name="deadline" value="${g.deadline || ''}"><small class="err" data-err="deadline"></small></div>`;
}
function validateGoal(form) {
  const fd = new FormData(form);
  const errors = {};
  const name = String(fd.get('name') || '').trim();
  if (!name) errors.name = 'Атауын енгізіңіз';
  const target = parseAmount(fd.get('target'));
  if (target.error) errors.target = target.error;
  const saved = parseAmountAllowZero(fd.get('saved'));
  if (saved.error) errors.saved = saved.error;
  const deadline = String(fd.get('deadline') || '');
  if (deadline && !isValidDate(deadline)) errors.deadline = 'Күн дұрыс емес';
  const icon = GOAL_ICONS.includes(fd.get('icon')) ? fd.get('icon') : '🎯';
  return { errors, data: { name, icon, target: target.value, saved: saved.value, deadline } };
}

/* ================= 7. Күнтізбе және тарих ================= */
function histFiltered(list) {
  const q = ui.histSearch.trim().toLowerCase();
  return list.filter(t =>
    (ui.histType === 'all' || t.type === ui.histType) &&
    (ui.histCat === 'all' || t.category === ui.histCat) &&
    (!q || t.note.toLowerCase().includes(q) || ALL_CATS[t.category].name.toLowerCase().includes(q) || String(t.amount).includes(q.replace(/\s/g, ''))));
}
function renderHistory() {
  const mk = ui.month.history;
  if (!ui.calDay.startsWith(mk)) ui.calDay = mk === curMonth() ? todayStr() : `${mk}-01`;
  const [y, m] = mk.split('-').map(Number);
  const startDow = (new Date(y, m - 1, 1).getDay() + 6) % 7;
  const days = new Date(y, m, 0).getDate();
  const monthTx = histFiltered(txOfMonth(mk));
  const per = {};
  monthTx.forEach(t => { (per[t.date] ||= { income: 0, expense: 0 })[t.type] += t.amount; });
  const today = todayStr();

  let cells = '';
  for (let i = 0; i < startDow; i++) cells += '<div class="cal-day blank"></div>';
  for (let d = 1; d <= days; d++) {
    const ds = `${mk}-${pad(d)}`;
    const p = per[ds];
    cells += `<button class="cal-day ${ds === today ? 'today' : ''} ${!ui.calAll && ds === ui.calDay ? 'sel' : ''}" data-action="cal-day" data-date="${ds}" aria-label="${dateLabel(ds)}">
      <span class="d">${d}</span>
      ${p?.income ? `<span class="ci">+${compact(p.income)}</span>` : ''}
      ${p?.expense ? `<span class="ce">−${compact(p.expense)}</span>` : ''}
      <span class="cal-dots">${p?.income ? '<i style="background:var(--green)"></i>' : ''}${p?.expense ? '<i style="background:var(--red)"></i>' : ''}</span>
    </button>`;
  }

  return `
  <div class="split">
    <div class="card">
      <div class="card-head">
        <h2 class="card-title">Күнтізбе</h2>
        ${monthNav('history')}
      </div>
      <div class="cal-head">${WEEKDAYS.map(w => `<div>${w}</div>`).join('')}</div>
      <div class="cal-grid">${cells}</div>
      <div class="legend" style="margin-top:14px"><span><i class="dot" style="background:var(--green)"></i>Кіріс</span><span><i class="dot" style="background:var(--red)"></i>Шығыс</span></div>
    </div>
    <div class="stack">
      <div class="card">
        <div class="card-head"><h2 class="card-title">Кез келген күнге өту</h2></div>
        <div class="filters">
          <input class="input" type="date" value="${ui.calDay}" data-bind="jump-date" aria-label="Күнді таңдау">
          <button class="btn small ${ui.calAll ? 'primary' : 'ghost'}" data-action="cal-all">Бүкіл ай</button>
          <button class="btn small ghost" data-action="cal-today">Бүгін</button>
        </div>
      </div>
      <div class="card">
        <div class="card-head"><h2 class="card-title">Сүзгі</h2></div>
        <div class="filters">
          <select class="input" data-bind="hist-type" aria-label="Түрі">
            <option value="all" ${ui.histType === 'all' ? 'selected' : ''}>Барлығы</option>
            <option value="income" ${ui.histType === 'income' ? 'selected' : ''}>Тек кіріс</option>
            <option value="expense" ${ui.histType === 'expense' ? 'selected' : ''}>Тек шығыс</option>
          </select>
          <select class="input" data-bind="hist-cat" aria-label="Категория">
            <option value="all">Барлық категория</option>
            <optgroup label="Кіріс">${INCOME_CATS.map(c => `<option value="${c.id}" ${ui.histCat === c.id ? 'selected' : ''}>${c.name}</option>`).join('')}</optgroup>
            <optgroup label="Шығыс">${EXPENSE_CATS.map(c => `<option value="${c.id}" ${ui.histCat === c.id ? 'selected' : ''}>${c.name}</option>`).join('')}</optgroup>
          </select>
          <input class="input search" type="search" placeholder="Іздеу: түсініктеме, категория, сома" value="${esc(ui.histSearch)}" data-bind="hist-search">
        </div>
      </div>
    </div>
  </div>
  <div class="card mt" id="hist-list">${histListHTML()}</div>`;
}
function histListHTML() {
  const mk = ui.month.history;
  const base = ui.calAll ? txOfMonth(mk) : state.transactions.filter(t => t.date === ui.calDay);
  const list = sortTx(histFiltered(base));
  const inc = sum(list, 'income'), exp = sum(list, 'expense');
  const title = ui.calAll ? `${monthLabel(mk)} — барлық операциялар` : `${dateLabel(ui.calDay)} — операциялар`;
  return `<div class="card-head"><h2 class="card-title">${title}</h2>
      <button class="btn small soft-green" data-action="add-income" data-date="${ui.calAll ? '' : ui.calDay}">+ Кіріс</button></div>
    <div class="list-summary"><span>Кіріс: <b class="pos">${fmt(inc)}</b></span><span>Шығыс: <b>${fmt(exp)}</b></span><span>Айырма: <b class="${inc - exp >= 0 ? 'pos' : 'neg'}">${fmt(round2(inc - exp), true)}</b></span><span>${list.length} операция</span></div>
    ${list.length ? `<div class="tx-list">${list.map(t => txRow(t, ui.calAll)).join('')}</div>` : emptyBox('📅', 'Бұл кезеңде операция табылмады', `<button class="btn soft-red small" data-action="add-expense" data-date="${ui.calAll ? '' : ui.calDay}">− Шығыс қосу</button>`)}`;
}

/* ---------- Модаль ---------- */
let modalSubmit = null;
let lastFocus = null;
function openModal({ title, body, submitText = 'Сақтау', danger = false, onSubmit }) {
  lastFocus = document.activeElement;
  const root = $('#modal-root');
  root.innerHTML = `<div class="modal-backdrop" data-action="close-modal"></div>
    <div class="modal" role="dialog" aria-modal="true" aria-labelledby="modal-title">
      <div class="modal-head"><h3 id="modal-title">${title}</h3><button class="icon-btn" data-action="close-modal" aria-label="Жабу">×</button></div>
      <form class="modal-body" data-form="modal" novalidate>${body}
        <div class="modal-actions"><button type="button" class="btn ghost" data-action="close-modal">Болдырмау</button><button type="submit" class="btn ${danger ? 'danger' : 'primary'}">${submitText}</button></div>
      </form>
    </div>`;
  root.classList.add('open');
  document.body.style.overflow = 'hidden';
  modalSubmit = onSubmit;
  const first = root.querySelector('input:not([type=radio]):not([type=checkbox]), select');
  if (first && window.matchMedia('(min-width: 861px)').matches) first.focus();
}
function closeModal() {
  $('#modal-root').classList.remove('open');
  $('#modal-root').innerHTML = '';
  document.body.style.overflow = '';
  modalSubmit = null;
  lastFocus?.focus?.({ preventScroll: true });
}
function confirmModal(title, text, onYes, yesText = 'Өшіру') {
  openModal({ title, body: `<p class="confirm-text">${text}</p>`, submitText: yesText, danger: true, onSubmit: () => { onYes(); return true; } });
}

/* ---------- Хабарлама ---------- */
function toast(msg, type = 'ok') {
  const el = document.createElement('div');
  el.className = `toast ${type}`;
  el.textContent = msg;
  $('#toast-root').appendChild(el);
  setTimeout(() => { el.classList.add('hide'); setTimeout(() => el.remove(), 300); }, 2600);
}

/* ---------- Әрекеттер ---------- */
function openTxModal(type, tx = null, presetDate = '') {
  const isInc = type === 'income';
  openModal({
    title: tx ? (isInc ? 'Кірісті өзгерту' : 'Шығысты өзгерту') : (isInc ? 'Жаңа кіріс' : 'Жаңа шығыс'),
    body: txFields(type, tx || { date: presetDate || todayStr() }),
    submitText: tx ? 'Өзгерісті сақтау' : 'Қосу',
    onSubmit: form => {
      const { errors, data } = validateTx(form, type);
      if (!showErrors(form, errors)) return false;
      if (tx) {
        Object.assign(state.transactions.find(t => t.id === tx.id) || {}, data);
        save(); toast('Операция өзгертілді');
      } else {
        addTx(type, data); toast(isInc ? 'Кіріс қосылды' : 'Шығыс қосылды');
      }
      return true;
    },
  });
}

const actions = {
  'add-income': el => openTxModal('income', null, el.dataset.date),
  'add-expense': el => openTxModal('expense', null, el.dataset.date),
  'edit-tx': el => { const t = state.transactions.find(x => x.id === el.dataset.id); if (t) openTxModal(t.type, t); },
  'del-tx': el => {
    const t = state.transactions.find(x => x.id === el.dataset.id);
    if (!t) return;
    confirmModal('Операцияны өшіру', `<b>${ALL_CATS[t.category].name}</b> — ${fmt(t.amount)} (${dateLabel(t.date)}) операциясын өшіресіз бе? Бұл әрекетті қайтару мүмкін емес.`, () => {
      state.transactions = state.transactions.filter(x => x.id !== t.id); save(); toast('Операция өшірілді');
    });
  },
  'close-modal': () => closeModal(),
  'month-shift': el => { const k = el.dataset.key; ui.month[k] = shiftMonth(ui.month[k], Number(el.dataset.delta)); render(); },

  'debt-add': () => openModal({ title: 'Жаңа несие / қарыз', body: debtFields(), submitText: 'Қосу', onSubmit: form => {
    const { errors, data } = validateDebt(form);
    if (!showErrors(form, errors)) return false;
    state.debts.push({ id: uid(), ...data, createdAt: Date.now() }); save(); toast('Несие қосылды'); return true;
  } }),
  'debt-edit': el => {
    const d = state.debts.find(x => x.id === el.dataset.id); if (!d) return;
    openModal({ title: 'Несиені өзгерту', body: debtFields(d), onSubmit: form => {
      const { errors, data } = validateDebt(form);
      if (!showErrors(form, errors)) return false;
      Object.assign(d, data); save(); toast('Несие жаңартылды'); return true;
    } });
  },
  'debt-del': el => {
    const d = state.debts.find(x => x.id === el.dataset.id); if (!d) return;
    confirmModal('Несиені өшіру', `«${esc(d.name)}» несиесін өшіресіз бе? Шығыс ретінде тіркелген төлемдер тарихта қалады.`, () => {
      state.debts = state.debts.filter(x => x.id !== d.id); save(); toast('Несие өшірілді');
    });
  },
  'debt-pay': el => {
    const d = state.debts.find(x => x.id === el.dataset.id); if (!d) return;
    const left = round2(d.total - d.paid);
    openModal({
      title: `Төлем: ${esc(d.name)}`,
      body: `<div class="hint">Қалған қарыз: <b class="num">${fmt(left)}</b></div>
        <div class="field" data-field="amount"><label>Төлем сомасы</label><div class="amount-input"><input name="amount" inputmode="decimal" value="${amountInputValue(Math.min(d.monthly || left, left))}" data-bind="amount"><span>₸</span></div><small class="err" data-err="amount"></small></div>
        <div class="field" data-field="date"><label>Төлем күні</label><input type="date" name="date" value="${todayStr()}"><small class="err" data-err="date"></small></div>
        <label class="check"><input type="checkbox" name="asExpense" checked> Шығыс ретінде тіркеу («Несие» категориясы)</label>
        ${d.dueDate ? '<label class="check"><input type="checkbox" name="shiftDue" checked> Келесі төлем күнін бір айға жылжыту</label>' : ''}`,
      submitText: 'Төлеу',
      onSubmit: form => {
        const fd = new FormData(form);
        const errors = {};
        const a = parseAmount(fd.get('amount'));
        if (a.error) errors.amount = a.error;
        else if (a.value > left) errors.amount = `Сома қалған қарыздан (${fmt(left)}) аспауы керек`;
        const date = String(fd.get('date') || '');
        if (!isValidDate(date)) errors.date = 'Күнді дұрыс таңдаңыз';
        if (!showErrors(form, errors)) return false;
        d.paid = round2(d.paid + a.value);
        if (fd.get('shiftDue') && d.dueDate) d.dueDate = addMonthsToDate(d.dueDate, 1);
        if (fd.get('asExpense')) state.transactions.push({ id: uid(), type: 'expense', amount: a.value, date, category: 'loan', note: `Несие төлемі: ${d.name}`.slice(0, 200), createdAt: Date.now() });
        save();
        toast(d.paid >= d.total ? 'Құттықтаймыз! Несие толық төленді 🎉' : 'Төлем тіркелді');
        return true;
      },
    });
  },

  'goal-add': () => openModal({ title: 'Жаңа жинақ мақсаты', body: goalFields(), submitText: 'Қосу', onSubmit: form => {
    const { errors, data } = validateGoal(form);
    if (!showErrors(form, errors)) return false;
    state.goals.push({ id: uid(), ...data, createdAt: Date.now() }); save(); toast('Мақсат қосылды'); return true;
  } }),
  'goal-edit': el => {
    const g = state.goals.find(x => x.id === el.dataset.id); if (!g) return;
    openModal({ title: 'Мақсатты өзгерту', body: goalFields(g), onSubmit: form => {
      const { errors, data } = validateGoal(form);
      if (!showErrors(form, errors)) return false;
      Object.assign(g, data); save(); toast('Мақсат жаңартылды'); return true;
    } });
  },
  'goal-del': el => {
    const g = state.goals.find(x => x.id === el.dataset.id); if (!g) return;
    confirmModal('Мақсатты өшіру', `«${esc(g.name)}» мақсатын өшіресіз бе? Жиналған ${fmt(g.saved)} «Қалған ақша» есебіне қайтады.`, () => {
      state.goals = state.goals.filter(x => x.id !== g.id); save(); toast('Мақсат өшірілді');
    });
  },
  'goal-deposit': el => {
    const g = state.goals.find(x => x.id === el.dataset.id); if (!g) return;
    openModal({
      title: `${g.icon} ${esc(g.name)}`,
      body: `<div class="hint">Қазір жиналған: <b class="num">${fmt(g.saved)}</b> / ${fmt(g.target)}</div>
        <div class="field"><span class="field-label">Әрекет</span><div class="chips">
          <label class="chip"><input type="radio" name="mode" value="in" checked><span>➕ Ақша салу</span></label>
          <label class="chip"><input type="radio" name="mode" value="out"><span>➖ Ақша алу</span></label></div></div>
        <div class="field" data-field="amount"><label>Сомасы</label><div class="amount-input"><input name="amount" inputmode="decimal" placeholder="0" data-bind="amount"><span>₸</span></div><small class="err" data-err="amount"></small></div>`,
      submitText: 'Растау',
      onSubmit: form => {
        const fd = new FormData(form);
        const a = parseAmount(fd.get('amount'));
        const out = fd.get('mode') === 'out';
        const errors = {};
        if (a.error) errors.amount = a.error;
        else if (out && a.value > g.saved) errors.amount = `Жинақта тек ${fmt(g.saved)} бар`;
        if (!showErrors(form, errors)) return false;
        g.saved = round2(g.saved + (out ? -a.value : a.value));
        save();
        toast(out ? 'Жинақтан ақша алынды' : (g.saved >= g.target ? 'Мақсат орындалды! 🎉' : 'Жинаққа ақша салынды'));
        return true;
      },
    });
  },

  'cal-day': el => { ui.calDay = el.dataset.date; ui.calAll = false; render(); $('#hist-list')?.scrollIntoView({ behavior: 'smooth', block: 'start' }); },
  'cal-all': () => { ui.calAll = !ui.calAll; render(); },
  'cal-today': () => { ui.calDay = todayStr(); ui.month.history = curMonth(); ui.calAll = false; render(); },

  menu: () => openModal({
    title: 'Деректер',
    body: `<div class="menu-list">
      <button type="button" class="btn ghost block" data-action="export">📤 Резервтік көшірме алу (JSON)</button>
      <button type="button" class="btn ghost block" data-action="import">📥 Көшірмеден қалпына келтіру</button>
      ${state.transactions.length ? '' : '<button type="button" class="btn ghost block" data-action="demo">🧪 Демо деректерді жүктеу</button>'}
      <button type="button" class="btn ghost block" data-action="reset" style="color:var(--red-d)">🗑 Барлық деректерді өшіру</button></div>
      <p class="hint" style="margin:0">Деректер тек осы құрылғының браузерінде сақталады. Басқа құрылғыға көшіру үшін резервтік көшірмені пайдаланыңыз.</p>`,
    submitText: 'Жабу', onSubmit: () => true,
  }),
  export: () => {
    const blob = new Blob([JSON.stringify({ app: 'jeke-qarjy', version: 1, exportedAt: new Date().toISOString(), ...state }, null, 2)], { type: 'application/json' });
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = `qarjy-backup-${todayStr()}.json`;
    document.body.appendChild(a); a.click(); a.remove();
    setTimeout(() => URL.revokeObjectURL(a.href), 1000);
    toast('Резервтік көшірме жүктелді');
  },
  import: () => $('#import-file').click(),
  reset: () => confirmModal('Барлық деректерді өшіру', 'Барлық операциялар, несиелер мен жинақтар өшіріледі. Алдымен резервтік көшірме алуды ұсынамыз. Жалғастырасыз ба?', () => {
    state = emptyState(); save(); toast('Барлық деректер өшірілді');
  }, 'Иә, өшіру'),
  demo: () => { closeModal(); loadDemo(); },
};

/* ---------- Оқиғалар ---------- */
document.addEventListener('click', e => {
  if (e.target.matches?.('input[type="month"], input[type="date"]')) { try { e.target.showPicker?.(); } catch { /* қолдау жоқ */ } }
  const el = e.target.closest('[data-action]');
  if (!el) return;
  const fn = actions[el.dataset.action];
  if (!fn) return;
  e.preventDefault();
  const inModal = !!el.closest('#modal-root');
  const closesFirst = inModal && ['export', 'import', 'reset', 'demo'].includes(el.dataset.action);
  if (closesFirst) closeModal();
  fn(el);
  if (!['close-modal', 'menu'].includes(el.dataset.action) && !$('#modal-root').classList.contains('open') && !['cal-day', 'cal-all', 'cal-today', 'month-shift', 'import', 'export'].includes(el.dataset.action)) render();
});

document.addEventListener('submit', e => {
  const form = e.target;
  if (!form.dataset.form) return;
  e.preventDefault();
  if (form.dataset.form === 'modal') {
    const ok = modalSubmit ? modalSubmit(form) : true;
    if (ok !== false) { closeModal(); render(); }
  } else if (form.dataset.form === 'tx') {
    const type = form.dataset.type;
    const { errors, data } = validateTx(form, type);
    if (!showErrors(form, errors)) { toast('Форманы дұрыс толтырыңыз', 'err'); return; }
    addTx(type, data);
    ui.month[type] = data.date.slice(0, 7);
    toast(type === 'income' ? 'Кіріс қосылды' : 'Шығыс қосылды');
    render();
  }
});

document.addEventListener('change', e => {
  const el = e.target;
  switch (el.dataset.bind) {
    case 'month':
      if (isValidMonth(el.value)) { ui.month[el.dataset.key] = el.value; render(); }
      break;
    case 'jump-date':
      if (isValidDate(el.value)) { ui.calDay = el.value; ui.month.history = el.value.slice(0, 7); ui.calAll = false; render(); }
      break;
    case 'hist-type': ui.histType = el.value; render(); break;
    case 'hist-cat': ui.histCat = el.value; render(); break;
  }
  // Қате көрсетілген өрісті түзеткенде қатені алып тастау
  const field = el.closest('.field.invalid');
  if (field) { field.classList.remove('invalid'); const er = field.querySelector('[data-err]'); if (er) er.textContent = ''; }
});

document.addEventListener('input', e => {
  const el = e.target;
  if (el.dataset.bind === 'hist-search') {
    ui.histSearch = el.value;
    const box = $('#hist-list');
    if (box) box.innerHTML = histListHTML();
  }
  if (el.dataset.bind === 'amount') {
    // Тек сандар, бос орын, үтір/нүкте рұқсат етіледі
    const cleaned = el.value.replace(/[^\d\s\u00A0.,]/g, '');
    if (cleaned !== el.value) el.value = cleaned;
    const field = el.closest('.field.invalid');
    if (field) { field.classList.remove('invalid'); field.querySelector('[data-err]').textContent = ''; }
  }
});
// Соманы фокустан шыққанда әдемі форматтау: 125000 → 125 000
document.addEventListener('focusout', e => {
  const el = e.target;
  if (el.dataset?.bind === 'amount' && el.value.trim()) {
    const p = parseAmountAllowZero(el.value);
    if (!p.error) el.value = fmtNum(p.value);
  }
});
document.addEventListener('keydown', e => { if (e.key === 'Escape' && $('#modal-root').classList.contains('open')) closeModal(); });

$('#import-file').addEventListener('change', e => {
  const file = e.target.files[0];
  e.target.value = '';
  if (!file) return;
  if (file.size > 10 * 1024 * 1024) { toast('Файл тым үлкен', 'err'); return; }
  const reader = new FileReader();
  reader.onload = () => {
    try {
      const raw = JSON.parse(reader.result);
      if (!raw || !Array.isArray(raw.transactions)) throw new Error('format');
      const next = sanitize(raw);
      confirmModal('Көшірмеден қалпына келтіру', `Файлда ${next.transactions.length} операция, ${next.debts.length} несие, ${next.goals.length} жинақ мақсаты бар. Қазіргі деректер ауыстырылады. Жалғастырасыз ба?`, () => {
        state = next; save(); toast('Деректер қалпына келтірілді');
      }, 'Қалпына келтіру');
    } catch {
      toast('Файл форматы дұрыс емес', 'err');
    }
  };
  reader.onerror = () => toast('Файлды оқу мүмкін болмады', 'err');
  reader.readAsText(file);
});

window.addEventListener('hashchange', () => go(location.hash.slice(1)));
window.addEventListener('storage', e => { if (e.key === STORE_KEY) { state = load(); render(); } });

/* ---------- Демо деректер ---------- */
function loadDemo() {
  let seed = 7;
  const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  const pick = (a, b) => Math.round((a + rnd() * (b - a)) / 100) * 100;
  const now = curMonth();
  const tx = [];
  const add = (type, amount, date, category, note = '') => { if (date <= todayStr()) tx.push({ id: uid(), type, amount, date, category, note, createdAt: Date.now() + tx.length }); };
  for (let i = 5; i >= 0; i--) {
    const mk = shiftMonth(now, -i);
    add('income', 450000, `${mk}-05`, 'salary', 'Негізгі жұмыстағы жалақы');
    add('income', pick(60000, 180000), `${mk}-${pad(10 + Math.floor(rnd() * 10))}`, 'client', 'Клиенттен төлем');
    if (rnd() > .5) add('income', pick(20000, 70000), `${mk}-${pad(15 + Math.floor(rnd() * 10))}`, 'side', 'Фриланс жоба');
    if (i === 2) add('income', 100000, `${mk}-25`, 'bonus', 'Тоқсандық сыйақы');
    add('expense', 180000, `${mk}-01`, 'rent', 'Пәтер жалдау');
    add('expense', pick(18000, 32000), `${mk}-10`, 'utilities', 'Жарық, су, интернет');
    add('expense', 95000, `${mk}-15`, 'loan', 'Несие төлемі: Автонесие');
    for (let w = 0; w < 4; w++) add('expense', pick(18000, 34000), `${mk}-${pad(3 + w * 7)}`, 'food', 'Апталық азық-түлік');
    add('expense', pick(8000, 16000), `${mk}-${pad(6 + Math.floor(rnd() * 15))}`, 'transport', 'Такси, автобус');
    if (rnd() > .4) add('expense', pick(15000, 60000), `${mk}-${pad(8 + Math.floor(rnd() * 15))}`, 'clothes', 'Киім');
    if (rnd() > .5) add('expense', pick(8000, 25000), `${mk}-${pad(12 + Math.floor(rnd() * 10))}`, 'beauty', 'Салон');
    if (rnd() > .5) add('expense', pick(10000, 40000), `${mk}-${pad(9 + Math.floor(rnd() * 15))}`, 'health', 'Дәріхана');
    add('expense', pick(15000, 45000), `${mk}-${pad(18 + Math.floor(rnd() * 8))}`, 'leisure', 'Кафе, кино');
    if (i % 2 === 0) add('expense', 35000, `${mk}-20`, 'education', 'Ағылшын тілі курсы');
  }
  state.transactions = tx;
  state.debts = [
    { id: uid(), name: 'Автонесие', total: 3000000, monthly: 95000, paid: 1140000, dueDate: addMonthsToDate(`${now}-15`, todayStr() > `${now}-15` ? 1 : 0), note: '24 ай, 18%', createdAt: Date.now() },
    { id: uid(), name: 'Смартфонға бөліп төлеу', total: 360000, monthly: 30000, paid: 240000, dueDate: addMonthsToDate(`${now}-25`, todayStr() > `${now}-25` ? 1 : 0), note: '0-0-12', createdAt: Date.now() },
  ];
  state.goals = [
    { id: uid(), name: 'Үй алуға жинақ', icon: '🏠', target: 15000000, saved: 180000, deadline: addMonthsToDate(todayStr(), 36), createdAt: Date.now() },
    { id: uid(), name: 'Демалысқа жинақ', icon: '✈️', target: 800000, saved: 95000, deadline: addMonthsToDate(todayStr(), 6), createdAt: Date.now() },
    { id: uid(), name: 'Қауіпсіздік қоры', icon: '🛡️', target: 100000, saved: 100000, deadline: '', createdAt: Date.now() },
  ];
  save();
  toast('Демо деректер жүктелді');
  render();
}

/* ---------- Іске қосу ---------- */
buildNav();
go(location.hash.slice(1) || 'dashboard');
if (!storageOk) toast('Браузер деректерді сақтауға рұқсат бермейді', 'err');
