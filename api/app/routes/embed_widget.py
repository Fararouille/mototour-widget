"""
Embed Widget route — returns a self-contained HTML page for iframe embedding.
Each program gets its own widget page via ?program_slug=xxx
"""
from fastapi import APIRouter, Query
from fastapi.responses import HTMLResponse

router = APIRouter(prefix="/embed", tags=["embed"])

WIDGET_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>IONOS MotoTour</title>
<style>
  *, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }
  body {
    font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
    background: #f8fafc; color: #111827; padding: 16px; min-height: 100vh;
  }
  .header { display:flex; justify-content:space-between; align-items:flex-start; margin-bottom:16px; gap:12px; flex-wrap:wrap; }
  .header h1 { font-size:1.3rem; font-weight:700; line-height:1.3; }
  .header p { font-size:0.85rem; color:#64748b; margin-top:2px; }
  .refresh-btn { background:#111827; color:#fff; border:none; border-radius:999px; padding:8px 16px; font-size:0.8rem; font-weight:600; cursor:pointer; white-space:nowrap; }
  .refresh-btn:hover { background:#1f2937; }
  .filters { display:flex; gap:10px; margin-bottom:16px; flex-wrap:wrap; }
  .filter { flex:1; min-width:140px; display:flex; align-items:center; gap:8px; background:#fff; border:1px solid #e2e8f0; border-radius:999px; padding:8px 14px; }
  .filter label { font-size:0.8rem; color:#64748b; }
  .filter select { flex:1; border:none; background:transparent; font-size:0.85rem; color:#111827; outline:none; cursor:pointer; }
  .heading { font-size:1rem; font-weight:600; margin-bottom:12px; }
  .loading, .empty { text-align:center; padding:32px 16px; color:#64748b; font-size:0.9rem; }
  .card { display:flex; background:#fff; border-radius:16px; overflow:hidden; border:1px solid #e2e8f0; margin-bottom:10px; box-shadow:0 1px 3px rgba(0,0,0,0.06); }
  .card-left { min-width:100px; padding:14px; text-align:center; display:flex; flex-direction:column; justify-content:center; background:#f1f5f9; border-right:1px solid #e2e8f0; }
  .card-date { font-size:0.75rem; font-weight:700; text-transform:uppercase; letter-spacing:0.05em; color:#0f172a; }
  .card-dur { font-size:0.75rem; color:#64748b; margin-top:4px; }
  .card-body { flex:1; padding:14px; }
  .card-price { font-size:1.1rem; font-weight:800; }
  .card-price small { font-size:0.65rem; font-weight:500; color:#64748b; }
  .card-moto { font-size:0.75rem; color:#475569; margin-top:4px; }
  .card-right { min-width:80px; display:flex; align-items:center; justify-content:center; padding:14px; border-left:1px solid #e2e8f0; background:#f8fafc; }
  .card-btn { background:#111827; color:#fff; border:none; border-radius:999px; padding:8px 12px; font-size:0.7rem; font-weight:600; cursor:pointer; text-decoration:none; text-align:center; white-space:nowrap; }
  .card-btn:hover { background:#1f2937; }
  .error { text-align:center; padding:32px; color:#dc2626; font-size:0.9rem; }
  .program-header { background:linear-gradient(135deg,#1e3a5f,#0f172a); color:#fff; border-radius:16px; padding:20px; margin-bottom:16px; }
  .program-header h1 { font-size:1.5rem; margin-bottom:4px; }
  .program-header p { font-size:0.85rem; opacity:0.85; }
  .program-header .dur { display:inline-block; background:rgba(255,255,255,0.2); border-radius:999px; padding:4px 12px; font-size:0.75rem; margin-top:8px; }
  .booking-form { background:#fff; border-radius:16px; border:1px solid #e2e8f0; padding:20px; margin-top:16px; }
  .booking-form h3 { font-size:1rem; margin-bottom:12px; }
  .form-row { display:flex; gap:10px; margin-bottom:10px; flex-wrap:wrap; }
  .form-group { flex:1; min-width:200px; }
  .form-group label { display:block; font-size:0.75rem; color:#64748b; margin-bottom:4px; font-weight:600; }
  .form-group input, .form-group select, .form-group textarea { width:100%; border:1px solid #e2e8f0; border-radius:10px; padding:10px 12px; font-size:0.85rem; color:#111827; outline:none; }
  .form-group input:focus, .form-group select:focus { border-color:#111827; }
  .submit-btn { background:#111827; color:#fff; border:none; border-radius:999px; padding:12px 24px; font-size:0.85rem; font-weight:700; cursor:pointer; margin-top:8px; }
  .submit-btn:hover { background:#1f2937; }
  .submit-btn:disabled { opacity:0.5; cursor:not-allowed; }
  .success-msg { background:#ecfdf5; color:#065f46; border-radius:12px; padding:16px; text-align:center; margin-top:12px; }
  .price-breakdown { background:#f8fafc; border-radius:12px; padding:12px; margin-top:8px; font-size:0.8rem; }
  .price-breakdown .row { display:flex; justify-content:space-between; padding:4px 0; }
  .price-breakdown .total { font-weight:700; border-top:1px solid #e2e8f0; padding-top:8px; margin-top:4px; }
  .itinerary { margin-bottom:16px; }
  .itin-item { display:flex; gap:12px; background:#fff; border:1px solid #e2e8f0; border-radius:12px; padding:12px; margin-bottom:8px; align-items:center; flex-wrap:wrap; }
  .itin-day { min-width:64px; text-align:center; background:#f1f5f9; border-radius:10px; padding:8px 10px; }
  .itin-day .d { font-weight:700; font-size:0.75rem; color:#0f172a; text-transform:uppercase; letter-spacing:0.03em; }
  .itin-day .j { font-size:0.7rem; color:#64748b; }
  .itin-name { flex:1; min-width:120px; font-weight:600; font-size:0.9rem; }
  .itin-hotel { flex:1; min-width:180px; }
  .itin-hotel select { width:100%; border:1px solid #e2e8f0; border-radius:10px; padding:8px 10px; font-size:0.8rem; color:#111827; outline:none; cursor:pointer; background:#fff; }
  .itin-hotel code { font-size:0.7rem; color:#64748b; }
  .act-opt { display:flex; gap:12px; align-items:flex-start; cursor:pointer; margin-bottom:8px; }
  .act-opt .act-box { margin-top:4px; width:17px; height:17px; accent-color:#1e3a5f; flex:0 0 auto; cursor:pointer; }
  .act-body { flex:1; display:flex; flex-direction:column; gap:3px; }
  .act-name { font-weight:600; font-size:0.85rem; display:flex; align-items:center; gap:8px; flex-wrap:wrap; }
  .act-badge { background:#fef3c7; color:#92400e; padding:2px 8px; border-radius:999px; font-size:0.7rem; font-weight:600; white-space:nowrap; }
  .act-desc { font-size:0.75rem; color:#64748b; }
  .cal { background:#fff; border:1px solid #e2e8f0; border-radius:16px; padding:16px; }
  .cal-head { display:flex; align-items:center; gap:10px; flex-wrap:wrap; margin-bottom:14px; }
  .cal-title { font-size:1.1rem; font-weight:800; margin-right:auto; text-transform:capitalize; }
  .cal-select { border:1px solid #e2e8f0; border-radius:10px; padding:8px 12px; font-size:0.85rem; color:#111827; background:#fff; cursor:pointer; outline:none; }
  .cal-select:focus { border-color:#1e3a5f; }
  .cal-list { display:flex; flex-direction:column; gap:8px; }
  .cal-drow { border:1px solid #e2e8f0; border-radius:12px; overflow:hidden; background:#fff; }
  .cal-drow button { width:100%; border:none; background:none; cursor:pointer; padding:11px 13px; display:flex; align-items:center; gap:12px; text-align:left; font-family:inherit; }
  .cal-drow button:hover { background:#f8fafc; }
  .cal-drow.sel { border-color:#0f766e; box-shadow:0 0 0 2px #99f6e4; }
  .cal-drow.sel button { background:#f0fdfa; }
  .d-day { min-width:52px; text-align:center; background:#1e3a5f; color:#fff; border-radius:8px; padding:7px 4px; font-size:0.68rem; font-weight:700; text-transform:uppercase; line-height:1.2; }
  .cal-drow.sel .d-day { background:#0f766e; }
  .d-date { flex:1; font-weight:600; font-size:0.9rem; }
  .d-price { font-weight:800; font-size:0.9rem; color:#111827; white-space:nowrap; }
  .d-spots { font-size:0.72rem; color:#64748b; min-width:74px; text-align:right; }
  .cal-legend { display:flex; gap:16px; flex-wrap:wrap; margin-top:12px; font-size:0.7rem; color:#64748b; align-items:center; }
  .cal-legend span { display:inline-flex; align-items:center; gap:6px; }
  .cal-legend i { width:12px; height:12px; border-radius:4px; display:inline-block; }
  .cal-legend .ix-avail { background:#1e3a5f; }
  .cal-legend .ix-sel { background:#0f766e; box-shadow:0 0 0 2px #99f6e4; }
  @media (max-width:600px) { .card { flex-direction:column; } .card-left, .card-right { border:none; } .card-left { border-bottom:1px solid #e2e8f0; } .card-right { background:transparent; padding-top:0; } .d-date { font-size:0.8rem; } .d-price { font-size:0.82rem; } }
</style>
</head>
<body>
<div id="widget-root"><div class="loading">Chargement...</div></div>

<script>
const params = new URLSearchParams(window.location.search);
const SLUG = params.get('program_slug') || params.get('package_code') || '';
const BASE = window.location.origin;

async function load() {
  const root = document.getElementById('widget-root');
  if (!SLUG) {
    root.innerHTML = '<div class="error">Aucun programme sp\u00e9cifi\u00e9. Utilisez ?program_slug=votre-slug ou ?package_code=CODE</div>';
    return;
  }
  root.innerHTML = '<div class="loading">Chargement du programme...</div>';
  try {
    const resp = await fetch(BASE + '/widget/programs/' + encodeURIComponent(SLUG));
    if (!resp.ok) throw new Error('API error ' + resp.status);
    const data = await resp.json();
    renderWidget(root, data);
  } catch(e) {
    root.innerHTML = '<div class="error">Error: ' + e.message + '</div>';
  }
}

function fmtPrice(a) {
  return new Intl.NumberFormat('fr-FR',{style:'currency',currency:'EUR',maximumFractionDigits:0}).format(a);
}
function fmtDate(d) {
  try { const dt=new Date(d); return dt.toLocaleDateString('fr-FR',{weekday:'short',day:'2-digit',month:'short'}).toUpperCase(); }
  catch(e) { return 'TBD'; }
}
function stars(n) { return '\\u2605'.repeat(n) + '\\u2606'.repeat(5-n); }

// Selected departure date id (calendar)
let _selectedDateId = null;
let _calMonths = {};           // "YYYY-M" -> { year, month, label, dates:[meta...] }
let _calKeys = [];             // sorted month keys that have departures
let _calKey = null;            // currently displayed month key
let _calById = {};             // dateId -> meta

const FR_MONTHS = ['Janvier','F\u00e9vrier','Mars','Avril','Mai','Juin','Juillet','Ao\u00fbt','Septembre','Octobre','Novembre','D\u00e9cembre'];

// Parse "YYYY-MM-DD" into local Date at noon
function parseISO(s) { const p = s.split('-'); return new Date(+p[0], +p[1]-1, +p[2], 12, 0, 0); }
// "YYYY-M" sorted month key
function mkey(y, m) { return y + '-' + m; }

function initCalendar(dates, basePrice) {
  _calById = {};
  _calMonths = {};
  dates.forEach(d => {
    const dt = parseISO(d.start_date);
    const y = dt.getFullYear(), m = dt.getMonth();
    const key = mkey(y, m);
    if (!_calMonths[key]) _calMonths[key] = { year: y, month: m, label: FR_MONTHS[m] + ' ' + y, dates: [] };
    const t = {
      id: d.id,
      day: dt.getDate(),
      weekday: dt.toLocaleDateString('fr-FR', { weekday: 'short' }).toUpperCase(),
      dateLabel: dt.toLocaleDateString('fr-FR', { day: 'numeric', month: 'long', year: 'numeric' }),
      price: (d.price_override != null && d.price_override !== 'null') ? parseFloat(d.price_override) : basePrice,
      spots: d.available_spots,
      start: d.start_date,
    };
    _calMonths[key].dates.push(t);
    _calById[d.id] = t;
  });
  // Order months chronologically, then order dates within each month by day
  _calKeys = Object.keys(_calMonths).sort((a, b) => {
    const ay = parseInt(a), am = parseInt(a.split('-')[1]);
    const by = parseInt(b), bm = parseInt(b.split('-')[1]);
    return (ay - by) || (am - bm);
  });
  _calKeys.forEach(k => _calMonths[k].dates.sort((x, y2) => x.day - y2.day));
  _calKey = _calKeys.length ? _calKeys[0] : null;
}

function calMonthOptions() {
  return _calKeys.map(k =>
    '<option value="' + k + '"' + (k === _calKey ? ' selected' : '') + '>' + esc(_calMonths[k].label) + '</option>').join('');
}

function renderCalendarGrid() {
  const listEl = document.getElementById('cal-list');
  if (!listEl) return;
  const month = _calKey ? _calMonths[_calKey] : null;
  const titleEl = document.getElementById('cal-title');
  if (titleEl) titleEl.textContent = (month ? month.label : '');
  if (!month || !month.dates.length) { listEl.innerHTML = ''; return; }
  let html = '';
  month.dates.forEach(t => {
    const sel = t.id === _selectedDateId;
    html += '<div class="cal-drow' + (sel ? ' sel' : '') + '">';
    html += '<button type="button" onclick="selectDate(' + t.id + ')" title="' + esc(t.start) + '">';
    html += '<span class="d-day">' + esc(t.weekday) + '<br>' + t.day + '</span>';
    html += '<span class="d-date">' + esc(t.dateLabel) + '</span>';
    html += '<span class="d-price">' + fmtPrice(t.price) + '</span>';
    html += '<span class="d-spots">' + t.spots + ' place' + (t.spots > 1 ? 's' : '') + '</span>';
    html += '</button></div>';
  });
  listEl.innerHTML = html;
}

// Called when the month dropdown changes
function calendarChange() {
  const sel = document.getElementById('cal-month');
  if (!sel) return;
  _calKey = sel.value;
  renderCalendarGrid();
}

function selectDate(id) {
  _selectedDateId = (_selectedDateId === id) ? null : id;
  renderCalendarGrid();
  updatePrice();
}

function renderWidget(root, data) {
  const p = data.program;
  let html = '';

  // Program header
  html += '<div class="program-header">';
  html += '<h1>' + esc(p.name) + '</h1>';
  if (p.description) html += '<p>' + esc(p.description) + '</p>';
  if (p.duration_days) html += '<span class="dur">' + p.duration_days + 'J / ' + p.duration_nights + 'N</span>';
  html += '</div>';

  // Dates - dense list of available departure dates (only months with products)
  if (data.dates.length) {
    initCalendar(data.dates, p.base_price);
    html += '<div class="heading">Dates disponibles</div>';
    html += '<div class="cal">';
    html += '<div class="cal-head">';
    html += '<span class="cal-title" id="cal-title"></span>';
    html += '<select id="cal-month" class="cal-select" onchange="calendarChange()">' + calMonthOptions() + '</select>';
    html += '</div>';
    html += '<div class="cal-list" id="cal-list"></div>';
    html += '<div class="cal-legend"><span><i class="ix-avail"></i>Disponible</span><span><i class="ix-sel"></i>S\u00e9lectionn\u00e9</span></div>';
    html += '</div>';
  }

  // Options: mandatory insurance + gear pickers (top case / valise by liters, helmet by size)
  html += '<div class="heading">Options</div>';
  html += '<label class="card act-opt"><input type="checkbox" class="act-box" id="ins-check" onchange="updatePrice()">';
  html += '<span class="act-body"><span class="act-name">Assurance <span class="act-badge" style="background:#fee2e2;color:#991b1b;">Obligatoire</span></span>';
  html += '<span class="act-desc">Assurance requise pour demander une r\u00e9servation de moto - '+fmtPrice(p.insurance_price)+'</span></span></label>';

  if (data.top_cases.length) {
    html += '<div class="filters"><div class="filter"><label>Top case</label><select id="topcase-sel" onchange="updatePrice()">';
    html += '<option value="" data-price="0">-- Sans top case --</option>';
    data.top_cases.forEach(t => {
      html += '<option value="'+t.id+'" data-price="'+t.price+'">'+t.liters+' L - '+fmtPrice(t.price)+'</option>';
    });
    html += '</select></div></div>';
  }

  if (data.valises.length) {
    html += '<div class="filters"><div class="filter"><label>Valise arri\u00e8re</label><select id="valise-sel" onchange="updatePrice()">';
    html += '<option value="" data-price="0">-- Sans valise --</option>';
    data.valises.forEach(v => {
      html += '<option value="'+v.id+'" data-price="'+v.price+'">'+v.liters+' L - '+fmtPrice(v.price)+'</option>';
    });
    html += '</select></div></div>';
  }

  if (data.helmets.length) {
    html += '<div class="filters"><div class="filter"><label>Casque</label><select id="helmet-sel" onchange="updatePrice()">';
    html += '<option value="" data-price="0">-- Sans casque --</option>';
    data.helmets.forEach(h => {
      html += '<option value="'+h.id+'" data-price="'+h.price+'">Taille '+esc(h.size)+' - '+fmtPrice(h.price)+'</option>';
    });
    html += '</select></div></div>';
  }

  html += '<div class="filters"><div class="filter"><label>Passager(s)</label><select id="pass-sel" onchange="updatePrice()">';
  html += '<option value="0">-- Aucun passager --</option>';
  for (let pc = 1; pc <= 3; pc++) {
    html += '<option value="'+pc+'" data-price="'+(p.passenger_price * pc)+'">'+pc+' passager'+(pc>1?'s':'')+' - '+fmtPrice(p.passenger_price * pc)+'</option>';
  }
  html += '</select></div></div>';

  // Itinerary stops with hotel per stop
  if (data.stops.length) {
    html += '<div class="heading">Itin\u00e9raire & h\u00e9bergements</div>';
    html += '<div class="itinerary">';
    data.stops.forEach((s, i) => {
      const dayLabel = s.day_from === s.day_to ? 'J'+s.day_from : 'J'+s.day_from+'-'+s.day_to;
      const nights = (s.day_to || 1) - (s.day_from || 1) + 1;
      html += '<div class="itin-item">';
      html += '<div class="itin-day"><div class="d">'+dayLabel+'</div><div class="j">'+nights+' nuit'+(nights>1?'s':'')+'</div></div>';
      html += '<div class="itin-name">'+(i+1)+('. ') + esc(s.location)+'</div>';
      html += '<div class="itin-hotel"><select id="hotel-stop-'+s.id+'" onchange="updatePrice()">';
      html += '<option value="" data-price="0">-- Choisir un h\u00f4tel --</option>';
      (s.hotels||[]).forEach(h => {
        html += '<option value="'+h.id+'" data-price="'+h.price_per_night+'">'+esc(h.name)+' '+stars(h.stars)+' - '+fmtPrice(h.price_per_night)+'/nuit</option>';
      });
      html += '</select><code>&nbsp;'+nights+' nuits \u00e0 cet arr\u00eat</code></div>';
      html += '</div>';
    });
    html += '</div>';
  }

  // Activities
  if (data.activities.length) {
    html += '<div class="heading">Activit\u00e9s</div>';
    data.activities.forEach(a => {
      if (a.included) {
        html += '<div class="card"><div class="card-body"><div class="act-name">'+esc(a.name)+' <span class="act-badge" style="background:#dcfce7;color:#166534;">Inclus</span></div>';
        if (a.description) html += '<div class="act-desc">'+esc(a.description)+'</div>';
        html += '</div></div>';
      } else {
        html += '<label class="card act-opt"><input type="checkbox" class="act-box" data-id="'+a.id+'" data-price="'+a.extra_price+'" onchange="updatePrice()">';
        html += '<span class="act-body"><span class="act-name">'+esc(a.name)+' <span class="act-badge">+'+fmtPrice(a.extra_price)+'</span></span>';
        if (a.description) html += '<span class="act-desc">'+esc(a.description)+'</span>';
        html += '</span></label>';
      }
    });
  }

  // Price breakdown
  html += '<div class="price-breakdown" id="price-breakdown"></div>';

  // Booking form
  html += '<div class="booking-form">';
  html += '<h3>R\u00e9server ce circuit</h3>';
  html += '<div class="form-row"><div class="form-group"><label>Nom complet</label><input type="text" id="bk-name" required></div>';
  html += '<div class="form-group"><label>Email</label><input type="email" id="bk-email" required></div></div>';
  html += '<div class="form-row"><div class="form-group"><label>T\u00e9l\u00e9phone</label><input type="tel" id="bk-phone"></div>';
  html += '<div class="form-group"><label>Nombre de voyageurs</label><input type="number" id="bk-participants" min="1" max="99" value="1"></div></div>';
  html += '<div class="form-row"><div class="form-group"><label>Remarques</label><textarea id="bk-notes" rows="2"></textarea></div></div>';
  html += '<button class="submit-btn" id="bk-submit" onclick="submitBooking()">Demander une r\u00e9servation</button>';
  html += '<div id="bk-result"></div>';
  html += '</div>';

  root.innerHTML = html;

  // Restore selections from a previous view (survives lazy iframe reloads)
  applyState();

  // Fill in the calendar grid (only rendered once the shell is in the DOM)
  renderCalendarGrid();

  // Persist participant count on change
  const ppEl = document.getElementById('bk-participants');
  if (ppEl) ppEl.addEventListener('input', saveState);

  // Store data for price calculation
  window._widgetData = data;
  updatePrice();
}

function updatePrice() {
  const data = window._widgetData;
  if (!data) return;
  const p = data.program;
  let total = p.base_price;
  let rows = [];

  rows.push(['Base du circuit', p.base_price]);

  if (_selectedDateId) {
    const selDate = data.dates.find(d => d.id === _selectedDateId);
    if (selDate && selDate.price_override != null && selDate.price_override !== 'null') {
      total = parseFloat(selDate.price_override);
      rows[rows.length-1] = ['Prix du circuit (tarif sp\u00e9cial)', total];
    }
  }

  const ins = document.getElementById('ins-check');
  if (ins && ins.checked) {
    total += p.insurance_price || 0;
    rows.push(['Assurance', p.insurance_price || 0]);
  }

  const tcSel = document.getElementById('topcase-sel');
  if (tcSel && tcSel.value) {
    const opt = tcSel.options[tcSel.selectedIndex];
    const cost = parseFloat(opt.getAttribute('data-price')) || 0;
    total += cost;
    rows.push(['Top case ' + opt.textContent.split(' - ')[0], cost]);
  }

  const vaSel = document.getElementById('valise-sel');
  if (vaSel && vaSel.value) {
    const opt = vaSel.options[vaSel.selectedIndex];
    const cost = parseFloat(opt.getAttribute('data-price')) || 0;
    total += cost;
    rows.push(['Valise ' + opt.textContent.split(' - ')[0], cost]);
  }

  const heSel = document.getElementById('helmet-sel');
  if (heSel && heSel.value) {
    const opt = heSel.options[heSel.selectedIndex];
    const cost = parseFloat(opt.getAttribute('data-price')) || 0;
    total += cost;
    rows.push(['Casque ' + opt.textContent.split(' - ')[0], cost]);
  }

  const paSel = document.getElementById('pass-sel');
  if (paSel && paSel.value && paSel.value !== '0') {
    const opt = paSel.options[paSel.selectedIndex];
    const cost = parseFloat(opt.getAttribute('data-price')) || 0;
    total += cost;
    rows.push([opt.textContent.split(' - ')[0], cost]);
  }

  if (data.stops && data.stops.length) {
    data.stops.forEach(s => {
      const nights = (s.day_to || 1) - (s.day_from || 1) + 1;
      const sel = document.getElementById('hotel-stop-' + s.id);
      if (sel && sel.value) {
        const opt = sel.options[sel.selectedIndex];
        const ppn = parseFloat(opt.getAttribute('data-price')) || 0;
        const cost = ppn * nights;
        total += cost;
        rows.push([s.location + ' (' + nights + ' nuit' + (nights>1?'s':'') + ')', cost]);
      }
    });
  }

  // Optional activities: add price only for the ones the customer checked
  document.querySelectorAll('.act-box:checked').forEach(cb => {
    const actId = parseInt(cb.getAttribute('data-id'));
    const act = data.activities.find(x => x.id === actId);
    if (act) {
      const price = parseFloat(cb.getAttribute('data-price')) || 0;
      total += price;
      rows.push([act.name, price]);
    }
  });

  const el = document.getElementById('price-breakdown');
  if (el) {
    let h = rows.map(r => '<div class="row"><span>'+r[0]+'</span><span>'+fmtPrice(r[1])+'</span></div>').join('');
    h += '<div class="row total"><span>Total</span><span>'+fmtPrice(total)+'</span></div>';
    el.innerHTML = h;
  }
  window._totalPrice = total;
  saveState();
}

async function submitBooking() {
  const btn = document.getElementById('bk-submit');
  const result = document.getElementById('bk-result');
  btn.disabled = true;
  btn.textContent = 'Envoi...';

  const name = document.getElementById('bk-name').value.trim();
  const email = document.getElementById('bk-email').value.trim();
  const phone = document.getElementById('bk-phone').value.trim();
  const notes = document.getElementById('bk-notes').value.trim();
  const participantsEl = document.getElementById('bk-participants');
  const participants = Math.max(1, parseInt(participantsEl ? participantsEl.value : '1', 10) || 1);

  if (!name || !email) {
    result.innerHTML = '<div style="color:#dc2626;margin-top:8px;">Veuillez remplir votre nom et votre email.</div>';
    btn.disabled = false;
    btn.textContent = 'Demander une r\u00e9servation';
    return;
  }

  const ins = document.getElementById('ins-check');
  if (!ins || !ins.checked) {
    result.innerHTML = '<div style="color:#dc2626;margin-top:8px;">Vous devez accepter l\u2019assurance pour demander une r\u00e9servation.</div>';
    btn.disabled = false;
    btn.textContent = 'Demander une r\u00e9servation';
    return;
  }

  const body = {
    program_id: window._widgetData.program.id,
    customer_name: name,
    customer_email: email,
    customer_phone: phone || null,
    notes: notes || null,
    participants: participants,
    insurance_accepted: true,
  };
  if (_selectedDateId) body.date_id = _selectedDateId;

  const tcSel = document.getElementById('topcase-sel');
  if (tcSel && tcSel.value) body.top_case_id = parseInt(tcSel.value);
  const vaSel = document.getElementById('valise-sel');
  if (vaSel && vaSel.value) body.valise_id = parseInt(vaSel.value);
  const heSel = document.getElementById('helmet-sel');
  if (heSel && heSel.value) body.helmet_id = parseInt(heSel.value);
  const paSel = document.getElementById('pass-sel');
  if (paSel && paSel.value && paSel.value !== '0') body.passenger_count = parseInt(paSel.value);

  const stopHotels = [];
  if (window._widgetData.stops && window._widgetData.stops.length) {
    window._widgetData.stops.forEach(s => {
      const sel = document.getElementById('hotel-stop-' + s.id);
      if (sel && sel.value) {
        stopHotels.push({ stop_id: s.id, hotel_id: parseInt(sel.value) });
      }
    });
  }
  if (stopHotels.length) body.stop_hotels = stopHotels;

  const activityIds = [];
  document.querySelectorAll('.act-box:checked').forEach(cb => {
    activityIds.push(parseInt(cb.getAttribute('data-id')));
  });
  if (activityIds.length) body.activity_ids = activityIds;

  try {
    const resp = await fetch(BASE + '/widget/bookings', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify(body),
    });
    if (!resp.ok) {
      const err = await resp.json();
      throw new Error(err.detail || 'R\u00e9servation \u00e9chou\u00e9e');
    }
    const booking = await resp.json();
    result.innerHTML = '<div class="success-msg"><strong>R\u00e9servation envoy\u00e9e !</strong><br>R\u00e9f\u00e9rence #'+booking.id+' - Total : '+fmtPrice(booking.total_price)+'<br>Nous vous contacterons \u00e0 '+esc(email)+' pour confirmer.</div>';
    btn.textContent = 'R\u00e9serv\u00e9 !';
    sessionStorage.removeItem('mototour_v1_' + SLUG);
  } catch(e) {
    result.innerHTML = '<div style="color:#dc2626;margin-top:8px;">Erreur : '+e.message+'</div>';
    btn.disabled = false;
    btn.textContent = 'Demander une r\u00e9servation';
  }
}

function esc(s) { const d=document.createElement('div'); d.textContent=s||''; return d.innerHTML; }

function saveState() {
  try {
    const st = { dateId: _selectedDateId || null, ins: false, topcase: '', valise: '', helmet: '', pass: '0', hotels: {}, acts: [], participants: 1 };
    const i = document.getElementById('ins-check');
    if (i) st.ins = i.checked;
    const tc = document.getElementById('topcase-sel');
    if (tc) st.topcase = tc.value;
    const va = document.getElementById('valise-sel');
    if (va) st.valise = va.value;
    const he = document.getElementById('helmet-sel');
    if (he) st.helmet = he.value;
    const pa = document.getElementById('pass-sel');
    if (pa) st.pass = pa.value;
    document.querySelectorAll('[id^="hotel-stop-"]').forEach(sel => {
      st.hotels[sel.id.replace('hotel-stop-', '')] = sel.value;
    });
    document.querySelectorAll('.act-box:checked').forEach(cb => {
      st.acts.push(cb.getAttribute('data-id'));
    });
    const p = document.getElementById('bk-participants');
    if (p) st.participants = p.value;
    sessionStorage.setItem('mototour_v1_' + SLUG, JSON.stringify(st));
  } catch(e) {}
}

function applyState() {
  try {
    const raw = sessionStorage.getItem('mototour_v1_' + SLUG);
    if (!raw) return;
    const st = JSON.parse(raw);
    if (st.dateId) _selectedDateId = st.dateId;
    const i = document.getElementById('ins-check');
    if (i && st.ins) i.checked = true;
    const tc = document.getElementById('topcase-sel');
    if (tc && st.topcase) tc.value = st.topcase;
    const va = document.getElementById('valise-sel');
    if (va && st.valise) va.value = st.valise;
    const he = document.getElementById('helmet-sel');
    if (he && st.helmet) he.value = st.helmet;
    const pa = document.getElementById('pass-sel');
    if (pa && st.pass) pa.value = st.pass;
    Object.keys(st.hotels || {}).forEach(sid => {
      const sel = document.getElementById('hotel-stop-' + sid);
      if (sel && st.hotels[sid]) sel.value = st.hotels[sid];
    });
    (st.acts || []).forEach(aid => {
      const cb = document.querySelector('.act-box[data-id="' + aid + '"]');
      if (cb) cb.checked = true;
    });
    const p = document.getElementById('bk-participants');
    if (p && st.participants) p.value = st.participants;
  } catch(e) {}
}

load();
</script>
</body>
</html>"""


@router.get("/widget", response_class=HTMLResponse)
async def embed_widget(
    program_slug: str = Query("", description="Program slug to display"),
    package_code: str = Query("", description="Alternative: program package code to display"),
):
    """Self-contained HTML page for iframe embedding.

    Usage:
      <iframe src="https://your-api.com/embed/widget?program_slug=marocco-tour"
              width="100%" height="800" style="border:none;border-radius:16px;" loading="lazy"></iframe>
    Or by package code:
      <iframe src="https://your-api.com/embed/widget?package_code=MOROCCO-01"
              width="100%" height="800" style="border:none;border-radius:16px;" loading="lazy"></iframe>
    """
    return HTMLResponse(WIDGET_HTML)
