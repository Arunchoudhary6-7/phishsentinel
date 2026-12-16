const API_BASES = ['http://127.0.0.1:5000', 'http://127.0.0.1:5001'];
const $ = id => document.getElementById(id);

async function apiFetch(path, options) {
  let lastError;
  for (const base of API_BASES) {
    try {
      const response = await fetch(`${base}${path}`, options);
      if (!response.ok) {
        const data = await response.json().catch(() => ({}));
        throw new Error(data.message || data.error || `API request failed (${response.status})`);
      }
      return response;
    } catch (error) {
      lastError = error;
    }
  }
  throw lastError || new Error('PhishSentinel API is unavailable');
}

function render(result, url) {
  $('current-url').textContent = url || 'No scanned page.';
  if (!result) { $('state').textContent = 'No scan result available.'; return; }
  $('state').textContent = result.verdict;
  $('state').className = `state ${result.verdict.toLowerCase()}`;
  $('score').textContent = Number(result.final_score).toFixed(2);
  $('action').textContent = result.recommended_action;
  $('layers').textContent = `L1 ${Number(result.layer_scores?.ml_score || 0).toFixed(0)} / L2 ${Number(result.layer_scores?.cnn_score || 0).toFixed(0)} / DB ${Number(result.layer_scores?.db_score || 0).toFixed(0)}`;
  $('report').disabled = result.verdict !== 'PHISHING';
}

async function load() { const stored = await chrome.storage.local.get(['currentScan', 'currentUrl', 'lastError']); render(stored.currentScan, stored.currentUrl); if (stored.lastError) $('report-state').textContent = stored.lastError; }

$('report').addEventListener('click', async () => {
  const stored = await chrome.storage.local.get(['currentUrl', 'deviceId']);
  const id = stored.deviceId || crypto.randomUUID();
  await chrome.storage.local.set({ deviceId: id });
  const response = await apiFetch('/report', { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-Device-ID': id }, body: JSON.stringify({ url: stored.currentUrl }) });
  const data = await response.json();
  $('report-state').textContent = response.ok ? `Report status: ${data.status}` : (data.message || data.error || 'Report failed.');
});

load();