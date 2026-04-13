
const state = {
  settings: null,
  players: [],
  teams: [],
  leaderboard: [],
  adminLoaded: false,
};

const els = {
  yearLabel: document.getElementById('year-label'),
  poolTitle: document.getElementById('pool-title'),
  publicNote: document.getElementById('public-note'),
  lockPill: document.getElementById('lock-pill'),
  refreshPill: document.getElementById('refresh-pill'),
  tabButtons: document.querySelectorAll('.tab-btn'),
  tabPanels: document.querySelectorAll('.tab-panel'),
  teamForm: document.getElementById('team-form'),
  teamName: document.getElementById('team-name'),
  golferFields: document.getElementById('golfer-fields'),
  entryMessage: document.getElementById('entry-message'),
  clearFormBtn: document.getElementById('clear-form-btn'),
  leaderboardBody: document.getElementById('leaderboard-body'),
  modeLabel: document.getElementById('mode-label'),
  entryFeeDisplay: document.getElementById('entry-fee-display'),
  entryCountDisplay: document.getElementById('entry-count-display'),
  poolTotalDisplay: document.getElementById('pool-total-display'),
  winnerDisplay: document.getElementById('winner-display'),
  lastUpdatedDisplay: document.getElementById('last-updated-display'),
  teamSearch: document.getElementById('team-search'),
  golferSearch: document.getElementById('golfer-search'),
  adminToggleBtn: document.getElementById('admin-toggle-btn'),
  adminModal: document.getElementById('admin-modal'),
  adminLoginCard: document.getElementById('admin-login-card'),
  adminPanel: document.getElementById('admin-panel'),
  adminPasswordInput: document.getElementById('admin-password-input'),
  adminLoginBtn: document.getElementById('admin-login-btn'),
  adminLoginMessage: document.getElementById('admin-login-message'),
  adminLogoutBtn: document.getElementById('admin-logout-btn'),
  adminPoolName: document.getElementById('admin-pool-name'),
  adminYearLabel: document.getElementById('admin-year-label'),
  adminEntryFee: document.getElementById('admin-entry-fee'),
  adminLockTime: document.getElementById('admin-lock-time'),
  adminPasswordSetting: document.getElementById('admin-password-setting'),
  adminFinalized: document.getElementById('admin-finalized'),
  adminPublicNote: document.getElementById('admin-public-note'),
  saveSettingsBtn: document.getElementById('save-settings-btn'),
  manualRefreshBtn: document.getElementById('manual-refresh-btn'),
  confirmFinalBtn: document.getElementById('confirm-final-btn'),
  resetBtn: document.getElementById('reset-btn'),
  playersText: document.getElementById('players-text'),
  savePlayersBtn: document.getElementById('save-players-btn'),
  payoutsText: document.getElementById('payouts-text'),
  savePayoutsBtn: document.getElementById('save-payouts-btn'),
  leaderboardText: document.getElementById('leaderboard-text'),
  saveLeaderboardBtn: document.getElementById('save-leaderboard-btn'),
  overridesBody: document.getElementById('overrides-body'),
  saveOverridesBtn: document.getElementById('save-overrides-btn'),
  entriesBody: document.getElementById('entries-body'),
};

function money(value) {
  return new Intl.NumberFormat('en-CA', { style: 'currency', currency: 'CAD', maximumFractionDigits: 0 }).format(Number(value || 0));
}

function formatDateTime(value) {
  if (!value) return 'Never';
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return value;
  return date.toLocaleString();
}

function showMessage(el, text, isError = false) {
  el.textContent = text;
  el.classList.remove('hidden');
  el.classList.toggle('message-error', isError);
  el.classList.toggle('message-success', !isError);
}

function hideMessage(el) {
  el.classList.add('hidden');
  el.classList.remove('message-error', 'message-success');
}

async function fetchJson(url, options = {}) {
  const response = await fetch(url, {
    headers: { 'Content-Type': 'application/json' },
    ...options,
  });
  const data = await response.json();
  if (!response.ok) {
    throw new Error(data.error || data.message || 'Request failed');
  }
  return data;
}

function buildGolferFields() {
  const template = document.getElementById('golfer-select-template');
  els.golferFields.innerHTML = '';
  for (let i = 1; i <= 5; i += 1) {
    const clone = template.content.cloneNode(true);
    clone.querySelector('.slot-number').textContent = i;
    const select = clone.querySelector('select');
    select.dataset.slot = String(i);
    select.addEventListener('change', refreshGolferOptions);
    els.golferFields.appendChild(clone);
  }
}

function currentSelectedGolfers() {
  return Array.from(document.querySelectorAll('.golfer-select')).map((select) => select.value).filter(Boolean);
}

function refreshGolferOptions() {
  const selects = Array.from(document.querySelectorAll('.golfer-select'));
  const selected = selects.map(select => select.value);
  selects.forEach((select, index) => {
    const current = select.value;
    const blocked = new Set(selected.filter((value, idx) => value && idx !== index));
    const options = ['<option value="">Select a golfer</option>']
      .concat(
        playersForDropdown()
          .filter(player => !blocked.has(player) || player === current)
          .map(player => `<option value="${escapeHtml(player)}">${escapeHtml(formatPlayerForDropdown(player))}</option>`)
      )
      .join('');
    select.innerHTML = options;
    if (current && state.players.includes(current)) {
      select.value = current;
    }
  });
}


function playerLastNameKey(name) {
  const parts = String(name).trim().split(/\s+/).filter(Boolean);
  if (!parts.length) return ['', ''];
  const last = parts[parts.length - 1].toLocaleLowerCase();
  const full = String(name).toLocaleLowerCase();
  return [last, full];
}

function playersForDropdown() {
  return [...state.players].sort((a, b) => {
    const [lastA, fullA] = playerLastNameKey(a);
    const [lastB, fullB] = playerLastNameKey(b);
    if (lastA < lastB) return -1;
    if (lastA > lastB) return 1;
    if (fullA < fullB) return -1;
    if (fullA > fullB) return 1;
    return 0;
  });
}

function formatPlayerForDropdown(player) {
  const parts = String(player).trim().split(/\s+/).filter(Boolean);
  if (parts.length <= 1) {
    return player;
  }
  const last = parts.pop();
  return `${last}, ${parts.join(' ')}`;
}

function escapeHtml(value) {
  return String(value)
    .replaceAll('&', '&amp;')
    .replaceAll('<', '&lt;')
    .replaceAll('>', '&gt;')
    .replaceAll('"', '&quot;')
    .replaceAll("'", '&#39;');
}

function renderHeader() {
  const s = state.settings;
  els.yearLabel.textContent = s.year_label;
  els.poolTitle.textContent = s.pool_name;
  els.publicNote.textContent = s.public_note;
  els.lockPill.textContent = s.locked ? 'Entries Locked' : 'Entries Open';
  els.refreshPill.textContent = `Last refreshed: ${formatDateTime(s.last_refreshed_at)}`;
  els.modeLabel.textContent = s.finalized ? 'Showing official final standings' : 'Showing projected standings';
  els.entryFeeDisplay.textContent = money(s.entry_fee);
  els.entryCountDisplay.textContent = String(s.team_count);
  els.poolTotalDisplay.textContent = money(s.total_pool);
  els.winnerDisplay.textContent = money(s.winner_receives);
  els.lastUpdatedDisplay.textContent = formatDateTime(s.last_refreshed_at);
}

function renderLeaderboard() {
  const teamSearch = els.teamSearch.value.trim().toLowerCase();
  const golferSearch = els.golferSearch.value.trim().toLowerCase();
  const rows = state.teams.filter(team => {
    const matchTeam = !teamSearch || team.team_name.toLowerCase().includes(teamSearch);
    const matchGolfer = !golferSearch || team.golfers.some(g => g.toLowerCase().includes(golferSearch));
    return matchTeam && matchGolfer;
  });

  els.leaderboardBody.innerHTML = rows.length ? rows.map(team => `
    <tr class="leaderboard-row">
      <td data-label="Rank"><strong>#${team.rank}</strong></td>
      <td data-label="Team"><strong>${escapeHtml(team.team_name)}</strong></td>
      <td data-label="Golfers"><ul class="compact-list golfer-list">${team.golfers.map(g => `<li>${escapeHtml(g)}</li>`).join('')}</ul></td>
      <td data-label="Golfer Winnings"><ul class="compact-list winnings-list">${team.golfer_amounts.map(item => `<li>${money(item.amount)}</li>`).join('')}</ul></td>
      <td data-label="Total" class="team-total-cell"><strong>${money(team.total)}</strong></td>
    </tr>
  `).join('') : '<tr><td colspan="5">No teams match the current filters.</td></tr>';
}

function renderAdmin(data) {
  els.adminLoginCard.classList.add('hidden');
  els.adminPanel.classList.remove('hidden');
  els.adminPoolName.value = data.settings.pool_name;
  els.adminYearLabel.value = data.settings.year_label;
  els.adminEntryFee.value = data.settings.entry_fee;
  els.adminLockTime.value = data.settings.lock_time ? data.settings.lock_time.slice(0, 16) : '';
  els.adminPasswordSetting.value = data.settings.admin_password || '';
  els.adminFinalized.value = String(data.settings.finalized);
  els.adminPublicNote.value = data.settings.public_note || '';
  els.playersText.value = data.players.join('\n');
  els.payoutsText.value = data.payouts.map(row => `${row.position},${row.amount}`).join('\n');
  els.entriesBody.innerHTML = data.teams.length ? data.teams.map(team => `
    <tr>
      <td>${escapeHtml(team.team_name)}</td>
      <td>${escapeHtml(team.golfers.join(', '))}</td>
      <td>${formatDateTime(team.submitted_at)}</td>
      <td><button class="secondary" data-delete-team="${team.id}">Delete</button></td>
    </tr>
  `).join('') : '<tr><td colspan="4">No entries yet.</td></tr>';

  els.overridesBody.innerHTML = data.leaderboard.length ? data.leaderboard.map(row => `
    <tr>
      <td>${escapeHtml(row.player)}</td>
      <td>${escapeHtml(row.pos)}</td>
      <td>${money(row.projected_amount)}</td>
      <td><input type="number" step="0.01" data-override-player="${escapeHtml(row.player)}" value="${row.official_override ?? row.official_amount ?? ''}" /></td>
    </tr>
  `).join('') : '<tr><td colspan="4">No leaderboard rows.</td></tr>';

  document.querySelectorAll('[data-delete-team]').forEach(btn => {
    btn.addEventListener('click', async () => {
      if (!confirm('Delete this team?')) return;
      await fetchJson(`/api/admin/teams/${btn.dataset.deleteTeam}`, { method: 'DELETE' });
      await loadBootstrap();
      await loadAdminBootstrap();
    });
  });
}

async function loadBootstrap() {
  const data = await fetchJson('/api/public/bootstrap');
  state.settings = data.settings;
  state.players = data.players;
  state.teams = data.teams;
  state.leaderboard = data.leaderboard;
  renderHeader();
  refreshGolferOptions();
  renderLeaderboard();
}

async function loadAdminBootstrap() {
  try {
    const data = await fetchJson('/api/admin/bootstrap');
    state.adminLoaded = true;
    renderAdmin(data);
  } catch (error) {
    state.adminLoaded = false;
    els.adminPanel.classList.add('hidden');
    els.adminLoginCard.classList.remove('hidden');
  }
}

function clearForm() {
  els.teamName.value = '';
  document.querySelectorAll('.golfer-select').forEach(select => { select.value = ''; });
  refreshGolferOptions();
}

function setActiveTab(tabId) {
  els.tabButtons.forEach(btn => btn.classList.toggle('active', btn.dataset.tab === tabId));
  els.tabPanels.forEach(panel => panel.classList.toggle('active', panel.id === tabId));
}

async function init() {
  buildGolferFields();
  await loadBootstrap();

  els.tabButtons.forEach(btn => btn.addEventListener('click', () => setActiveTab(btn.dataset.tab)));
  els.teamSearch.addEventListener('input', renderLeaderboard);
  els.golferSearch.addEventListener('input', renderLeaderboard);
  els.clearFormBtn.addEventListener('click', clearForm);

  els.teamForm.addEventListener('submit', async (event) => {
    event.preventDefault();
    hideMessage(els.entryMessage);
    const golfers = Array.from(document.querySelectorAll('.golfer-select')).map(select => select.value).filter(Boolean);
    try {
      const data = await fetchJson('/api/public/teams', {
        method: 'POST',
        body: JSON.stringify({ team_name: els.teamName.value.trim(), golfers }),
      });
      showMessage(els.entryMessage, data.message);
      clearForm();
      await loadBootstrap();
      if (state.adminLoaded) await loadAdminBootstrap();
    } catch (error) {
      showMessage(els.entryMessage, error.message, true);
    }
  });

  els.adminToggleBtn.addEventListener('click', async () => {
    els.adminModal.classList.remove('hidden');
    els.adminModal.setAttribute('aria-hidden', 'false');
    await loadAdminBootstrap();
  });

  document.querySelectorAll('[data-close-modal="true"]').forEach(el => {
    el.addEventListener('click', () => {
      els.adminModal.classList.add('hidden');
      els.adminModal.setAttribute('aria-hidden', 'true');
    });
  });

  els.adminLoginBtn.addEventListener('click', async () => {
    try {
      const data = await fetchJson('/api/admin/login', {
        method: 'POST',
        body: JSON.stringify({ password: els.adminPasswordInput.value }),
      });
      showMessage(els.adminLoginMessage, data.message);
      await loadAdminBootstrap();
    } catch (error) {
      showMessage(els.adminLoginMessage, error.message, true);
    }
  });

  els.adminLogoutBtn.addEventListener('click', async () => {
    await fetchJson('/api/admin/logout', { method: 'POST' });
    await loadAdminBootstrap();
  });

  els.saveSettingsBtn.addEventListener('click', async () => {
    await fetchJson('/api/admin/settings', {
      method: 'PUT',
      body: JSON.stringify({
        pool_name: els.adminPoolName.value.trim(),
        year_label: els.adminYearLabel.value.trim(),
        entry_fee: Number(els.adminEntryFee.value || 0),
        lock_time: els.adminLockTime.value ? `${els.adminLockTime.value}:00-06:00` : '',
        admin_password: els.adminPasswordSetting.value,
        finalized: els.adminFinalized.value === 'true',
        public_note: els.adminPublicNote.value,
      }),
    });
    await loadBootstrap();
    await loadAdminBootstrap();
  });

  els.savePlayersBtn.addEventListener('click', async () => {
    const players = els.playersText.value.split('\n').map(line => line.trim()).filter(Boolean);
    await fetchJson('/api/admin/players', {
      method: 'PUT',
      body: JSON.stringify({ players }),
    });
    await loadBootstrap();
    await loadAdminBootstrap();
  });

  els.savePayoutsBtn.addEventListener('click', async () => {
    await fetchJson('/api/admin/payouts', {
      method: 'PUT',
      body: JSON.stringify({ csv_text: els.payoutsText.value }),
    });
    await loadBootstrap();
    await loadAdminBootstrap();
  });

  els.saveLeaderboardBtn.addEventListener('click', async () => {
    await fetchJson('/api/admin/leaderboard', {
      method: 'PUT',
      body: JSON.stringify({ csv_text: els.leaderboardText.value }),
    });
    await loadBootstrap();
    await loadAdminBootstrap();
  });

  els.manualRefreshBtn.addEventListener('click', async () => {
    try {
      const data = await fetchJson('/api/admin/manual-refresh', { method: 'POST' });
      alert(data.message);
    } catch (error) {
      alert(error.message);
    }
    await loadBootstrap();
    await loadAdminBootstrap();
  });

  els.confirmFinalBtn.addEventListener('click', async () => {
    await fetchJson('/api/admin/confirm-final', { method: 'POST' });
    await loadBootstrap();
    await loadAdminBootstrap();
  });

  els.saveOverridesBtn.addEventListener('click', async () => {
    const overrides = {};
    document.querySelectorAll('[data-override-player]').forEach(input => {
      overrides[input.dataset.overridePlayer] = input.value === '' ? null : Number(input.value);
    });
    await fetchJson('/api/admin/overrides', {
      method: 'PUT',
      body: JSON.stringify({ overrides }),
    });
    await loadBootstrap();
    await loadAdminBootstrap();
  });

  els.resetBtn.addEventListener('click', async () => {
    if (!confirm('Reset the app back to the seeded Phase 2 sample data?')) return;
    await fetchJson('/api/admin/reset', { method: 'POST' });
    await loadBootstrap();
    await loadAdminBootstrap();
  });
}

document.addEventListener('DOMContentLoaded', init);
