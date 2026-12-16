const params = new URLSearchParams(location.search);
const target = params.get('target') || '';
const $ = id => document.getElementById(id);

function render(result) {
  if (!result) return;
  $('state').textContent = result.verdict;
  $('state').className = `state ${result.verdict.toLowerCase()}`;
  $('score').textContent = Number(result.final_score || 0).toFixed(2);
  $('action').textContent = result.recommended_action || '--';
  $('layers').textContent = `L1 ${Number(result.layer_scores?.ml_score || 0).toFixed(0)} / L2 ${Number(result.layer_scores?.cnn_score || 0).toFixed(0)} / DB ${Number(result.layer_scores?.db_score || 0).toFixed(0)}`;
  if (result.verdict === 'SAFE') {
    $('visit').disabled = true;
    $('cancel').disabled = true;
    $('message').textContent = 'Safe result. Continuing to the destination...';
    chrome.runtime.sendMessage({ type: 'visit-anyway', url: target });
    return;
  }
  $('visit').disabled = false;
  $('message').textContent = result.verdict === 'PHISHING' ? 'PhishSentinel recommends blocking this destination.' : 'Review the result before continuing.';
}

function renderError(message) {
  $('state').textContent = 'SCAN UNAVAILABLE';
  $('state').className = 'state suspicious';
  $('score').textContent = '--';
  $('action').textContent = 'REVIEW';
  $('layers').textContent = '--';
  $('visit').disabled = false;
  $('message').textContent = `${message || 'The PhishSentinel API could not be reached.'} Choose whether to continue.`;
}

$('target').textContent = target;
$('visit').addEventListener('click', () => chrome.runtime.sendMessage({ type: 'visit-anyway', url: target }));
$('cancel').addEventListener('click', () => chrome.runtime.sendMessage({ type: 'cancel-navigation' }));

const poll = setInterval(async () => {
  const stored = await chrome.storage.local.get(['currentScan', 'currentUrl', 'lastError']);
  if (stored.currentUrl !== target) return;
  if (stored.currentScan) { render(stored.currentScan); clearInterval(poll); }
  else if (stored.lastError) { renderError(stored.lastError); clearInterval(poll); }
}, 250);