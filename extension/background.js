const API_BASES = ['http://127.0.0.1:5000', 'http://127.0.0.1:5001'];
const pending = new Map();

async function apiFetch(path, options) {
  let lastError;
  for (const base of API_BASES) {
    try {
      const response = await fetch(`${base}${path}`, options);
      if (!response.ok) {
        const result = await response.json().catch(() => ({}));
        throw new Error(result.message || result.error || `API request failed (${response.status})`);
      }
      return response;
    } catch (error) {
      lastError = error;
    }
  }
  throw lastError || new Error('PhishSentinel API is unavailable');
}

function badgeFor(action) {
  return { BLOCK: { text: '!', color: '#ef4444' }, ALERT: { text: '?', color: '#f59e0b' }, ALLOW: { text: 'OK', color: '#22c55e' } }[action] || { text: '...', color: '#6b7280' };
}

async function scanTab(tabId, url) {
  if (!/^https?:\/\//i.test(url)) return;
  chrome.action.setBadgeText({ tabId, text: '...' });
  chrome.action.setBadgeBackgroundColor({ tabId, color: '#6b7280' });
  try {
    const response = await apiFetch('/scan', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ url, force_visual: true }) });
    const result = await response.json();
    await chrome.storage.local.set({ currentScan: result, currentUrl: url, lastError: null });
    const badge = badgeFor(result.recommended_action);
    chrome.action.setBadgeText({ tabId, text: badge.text });
    chrome.action.setBadgeBackgroundColor({ tabId, color: badge.color });
  } catch (error) {
    await chrome.storage.local.set({ currentScan: null, currentUrl: url, lastError: error.message || 'PhishSentinel API is unavailable' });
    chrome.action.setBadgeText({ tabId, text: '?' });
    chrome.action.setBadgeBackgroundColor({ tabId, color: '#6b7280' });
  }
}

chrome.webNavigation.onCompleted.addListener(details => { if (details.frameId === 0) scanTab(details.tabId, details.url); });
chrome.tabs.onActivated.addListener(async ({ tabId }) => { const tab = await chrome.tabs.get(tabId); if (tab.url) scanTab(tabId, tab.url); });

chrome.webNavigation.onBeforeNavigate.addListener(details => {
  if (details.frameId !== 0 || !/^https?:\/\//i.test(details.url)) return;
  const allowed = pending.get(details.tabId);
  if (allowed === details.url) { pending.delete(details.tabId); return; }
  pending.set(details.tabId, details.url);
  chrome.tabs.update(details.tabId, { url: `${chrome.runtime.getURL('warning.html')}?tabId=${details.tabId}&target=${encodeURIComponent(details.url)}` });
  scanTab(details.tabId, details.url);
});

chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {
  if (!message || !message.type || !sender.tab) return;
  if (message.type === 'visit-anyway') {
    pending.set(sender.tab.id, message.url);
    chrome.tabs.update(sender.tab.id, { url: message.url });
    sendResponse({ ok: true });
  }
  if (message.type === 'cancel-navigation') {
    pending.delete(sender.tab.id);
    chrome.tabs.update(sender.tab.id, { url: 'about:blank' });
    sendResponse({ ok: true });
  }
  return true;
});