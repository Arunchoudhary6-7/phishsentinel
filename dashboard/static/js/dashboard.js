async function boot() {
  try {
    const response = await fetch('/health');
    const data = await response.json();
    $('#system-status').textContent = data.db === 'connected' ? 'system connected' : 'database unavailable';
    const runtime = await (await fetch('/runtime')).json();
    const device = runtime.tensorflow_devices?.find(item => item.toUpperCase().includes('GPU')) || 'CPU';
    $('#runtime-state').textContent = `runtime: ${runtime.tensorflow_available ? 'TensorFlow ready' : 'TensorFlow unavailable'} · device: ${device} · references: ${runtime.layer2_reference_available ? 'ready' : 'pending'} · worker packages: ${runtime.celery_available && runtime.apscheduler_available ? 'installed' : 'incomplete'} (activity not monitored) · Redis cache: ${runtime.redis_cache_configured ? 'configured' : 'not configured'}`;
    await Promise.all([loadStats(), loadHistory()]);
  } catch {
    $('#system-status').textContent = 'system offline';
    $('#runtime-state').textContent = 'runtime status unavailable';
  }
}
const groups = {
  STRUCTURE: ['url_length', 'dot_count', 'hyphen_count', 'subdomain_depth', 'has_ip_address', 'slash_count', 'special_char_count', 'url_entropy'],
  SECURITY: ['has_https', 'suspicious_tld', 'domain_age_days', 'brand_in_subdomain', 'brand_in_path', 'redirect_count', 'typosquatting_score', 'tranco_rank'],
  CONTENT: ['external_link_count', 'has_login_form', 'favicon_external', 'popup_count', 'has_iframe', 'right_click_disabled']
};
const labels = { url_length:'URL length', dot_count:'Dot count', hyphen_count:'Hyphens', subdomain_depth:'Subdomain depth', has_ip_address:'IP address', slash_count:'Slash count', special_char_count:'Special chars', url_entropy:'Entropy', has_https:'HTTPS', suspicious_tld:'Suspicious TLD', domain_age_days:'Domain age', brand_in_subdomain:'Brand in subdomain', brand_in_path:'Brand in path', redirect_count:'Redirects', typosquatting_score:'Typosquatting', tranco_rank:'Tranco rank', external_link_count:'External links', has_login_form:'Login form', favicon_external:'External favicon', popup_count:'Popups', has_iframe:'Iframe', right_click_disabled:'Right-click lock' };
let currentUrl = '';
let currentScan = null;
const deviceId = localStorage.getItem('phishsentinel-device-id') || crypto.randomUUID();
localStorage.setItem('phishsentinel-device-id', deviceId);
const $ = (selector) => document.querySelector(selector);
function prettyValue(key, value) { if (key === 'has_https' || key === 'has_ip_address' || key === 'suspicious_tld' || key.startsWith('brand_') || key.startsWith('has_') || key === 'favicon_external' || key === 'right_click_disabled') return value ? 'YES' : 'NO'; return typeof value === 'number' && !Number.isInteger(value) ? value.toFixed(2) : value; }
function renderFeatures(features) { $('#feature-groups').innerHTML = Object.entries(groups).map(([group, keys]) => `<div class="feature-group"><h4>${group}</h4>${keys.map(key => `<div class="feature"><span>${labels[key]}</span><strong class="${features[key] > 0 ? 'hot' : ''}">${prettyValue(key, features[key])}</strong></div>`).join('')}</div>`).join(''); }
function renderScan(scan) { currentScan = scan; $('#scan-result').classList.remove('hidden'); $('#scan-verdict').textContent = scan.verdict || 'UNKNOWN'; $('#scan-verdict').className = `verdict-badge ${String(scan.verdict || '').toLowerCase()}`; $('#scan-score').textContent = Number(scan.final_score || 0).toFixed(2); $('#scan-action').textContent = scan.recommended_action || '--'; $('#scan-layers').textContent = `L1 ${Number(scan.layer_scores?.ml_score || 0).toFixed(1)} · L2 ${Number(scan.layer_scores?.cnn_score || 0).toFixed(1)} · DB ${Number(scan.layer_scores?.db_score || 0).toFixed(1)}`; $('#scan-cache').textContent = scan.cached ? 'cache hit' : 'cache miss'; $('#scan-shap').textContent = `SHAP ${scan.shap_values?.length || 0}`; $('#scan-visual').textContent = `visual ${scan.visual_analysis?.stage || '--'}${scan.visual_analysis?.matched_platform ? ` / ${scan.visual_analysis.matched_platform}` : ''}`; $('#scan-path').textContent = (scan.processing_path || []).join(' > ') || '--'; $('#report-button').disabled = scan.verdict !== 'PHISHING'; }
let scanSequence = 0;
async function inspect(event) {
  event.preventDefault();
  const url = $('#url-input').value.trim();
  if (!url) return;
  const sequence = ++scanSequence;
  currentUrl = url;
  currentScan = null;
  $('#report-button').disabled = true;
  $('#report-state').textContent = '';
  $('#scan-state').textContent = 'Running URL and visual analysis...';
  $('#result').classList.add('hidden');
  $('#scan-result').classList.add('hidden');
  $('#visual-evidence').classList.remove('hidden');
  $('#visual-evidence-state').textContent = 'capturing';
  $('#visual-screenshot').classList.add('hidden');
  $('#visual-empty').classList.remove('hidden');
  $('#visual-empty').textContent = 'Capturing page screenshot...';
  try {
    const screenshotTask = (async () => {
      try {
        const response = await fetch('/visual/screenshot', {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({url})});
        const data = await response.json();
        if (sequence !== scanSequence) return;
        if (!response.ok) throw new Error(data.message || 'The page could not be captured.');
        $('#visual-screenshot').src = data.image;
        $('#visual-screenshot').classList.remove('hidden');
        $('#visual-empty').classList.add('hidden');
        $('#visual-evidence-state').textContent = 'captured';
      } catch (error) {
        if (sequence !== scanSequence) return;
        $('#visual-evidence-state').textContent = 'unavailable';
        $('#visual-empty').classList.remove('hidden');
        $('#visual-empty').textContent = error.message;
      }
    })();
    const scanTask = (async () => {
      const response = await fetch('/scan', {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({url, force_visual:true})});
      const scan = await response.json();
      if (sequence !== scanSequence) return;
      if (!response.ok) throw new Error(scan.message || scan.error || 'Full scan unavailable.');
      renderScan(scan);
      $('#result').classList.remove('hidden');
      $('#result-title').textContent = new URL(url).hostname;
      if (scan.features) {
        renderFeatures(scan.features);
        $('#result-count').textContent = `${Object.keys(scan.features).length} model inputs`;
      } else {
        $('#feature-groups').textContent = 'Model feature extraction was skipped by the trusted-domain or confirmed-threat shortcut.';
        $('#result-count').textContent = 'not run';
      }
      $('#scan-state').textContent = `Complete analysis: ${scan.verdict} (${Number(scan.final_score).toFixed(2)}).`;
    })();
    await Promise.all([scanTask, screenshotTask]);
  } catch (error) {
    if (sequence === scanSequence) $('#scan-state').textContent = error.message;
  }
}
async function loadStats() { const response = await fetch('/stats'); const data = await response.json(); $('#stat-total').textContent = data.total; $('#stat-confirmed').textContent = data.confirmed; $('#stat-community').textContent = data.community; $('#stat-bot').textContent = data.bot_detected; }
async function loadHistory() { const response = await fetch('/history'); const data = await response.json(); $('#history-list').innerHTML = data.length ? data.map(item => `<div class="history-item"><div>${item.domain}<small>${item.url}</small></div><span class="tier">${item.confidence_tier}</span><time>${new Date(item.reported_at).toLocaleDateString()}</time></div>`).join('') : '<div class="empty-state">No reports yet. Your first analysis will appear here when reported.</div>'; }
async function reportCurrent() { if (!currentUrl || !currentScan || currentScan.verdict !== 'PHISHING') { $('#report-state').textContent = 'Only a detected phishing URL can be reported.'; return; } const response = await fetch('/report', { method:'POST', headers:{'Content-Type':'application/json','X-Device-ID':deviceId}, body:JSON.stringify({url:currentUrl}) }); const data = await response.json(); $('#report-state').textContent = response.ok ? (data.promoted_to_confirmed ? 'Confirmed by community consensus.' : 'Added to community memory.') : (data.message || data.error || 'Report failed.'); if (response.ok) { await Promise.all([loadStats(), loadHistory()]); } }
function renderBotScore(scoring) {
  $('#bot-result').classList.remove('hidden');
  $('#bot-result').textContent = `${scoring.score} / ${scoring.threshold} · ${scoring.indicators.map(item => `${item.name} +${item.points}`).join(' · ') || 'no indicators'}`;
}
async function scoreBotDomain(event) {
  event.preventDefault();
  const domain = $('#bot-domain').value.trim();
  if (!domain) return;
  $('#bot-result').classList.add('hidden');
  $('#bot-state').textContent = 'Scoring certificate indicators...';
  try {
    const response = await fetch('/bot/score', {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({domain})});
    const data = await response.json();
    if (!response.ok) throw new Error(data.message || data.error || 'Bot scoring failed.');
    renderBotScore(data);
    $('#bot-state').textContent = data.flagged ? 'Flagged for pipeline review.' : 'Below bot threshold.';
  } catch (error) { $('#bot-state').textContent = error.message; }
}
async function processBotDomain() {
  const domain = $('#bot-domain').value.trim();
  if (!domain) return;
  $('#bot-result').classList.add('hidden');
  $('#bot-state').textContent = 'Running full bot pipeline...';
  try {
    const response = await fetch('/bot/process', {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({domain})});
    const data = await response.json();
    if (!response.ok) throw new Error(data.message || data.error || 'Bot pipeline unavailable.');
    if (data.scoring) renderBotScore(data.scoring);
    $('#bot-state').textContent = data.promoted ? 'Promoted to BOT_DETECTED.' : (data.flagged ? 'Flagged, awaiting phishing confirmation.' : 'Below bot threshold.');
    await Promise.all([loadStats(), loadHistory(), loadBotRecent()]);
  } catch (error) { $('#bot-state').textContent = error.message; }
}
async function clearCachedResult() { const url = $('#url-input').value.trim(); if (!url) return; const response = await fetch('/cache/clear', { method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({url}) }); const data = await response.json(); $('#scan-state').textContent = data.cleared ? 'Cached result cleared. Analyze again for a fresh scan.' : 'No cached result found.'; }
async function loadBotRecent() { const response = await fetch('/bot/recent'); const data = await response.json(); $('#bot-recent').innerHTML = data.length ? data.slice(0, 5).map(item => `<div>${item.domain}<span>${item.indicator_score} · ${item.promoted ? 'promoted' : 'logged'}</span></div>`).join('') : 'No bot detections recorded.'; }
$('#scan-form').addEventListener('submit', inspect); $('#report-button').addEventListener('click', reportCurrent); $('#clear-cache-button').addEventListener('click', clearCachedResult); $('#bot-form').addEventListener('submit', scoreBotDomain); $('#bot-process-button').addEventListener('click', processBotDomain); $('#refresh-button').addEventListener('click', () => Promise.all([loadStats(), loadHistory(), loadBotRecent()])); boot(); loadBotRecent();
$('#url-input').addEventListener('input', () => {
  ++scanSequence;
  currentScan = null;
  $('#report-button').disabled = true;
});
$('#bot-domain').addEventListener('input', () => {
  $('#bot-result').classList.add('hidden');
  $('#bot-state').textContent = 'Ready to score a domain.';
});
