const API_URL = "https://ai-scam-shield-one.vercel.app/analyze";
const MAX_CONTEXT_LENGTH = 15000;

chrome.runtime.onInstalled.addListener(() => {
  chrome.contextMenus.removeAll(() => {
    chrome.contextMenus.create({
      id: "scamshield-check",
      title: "Check with ScamShield",
      contexts: ["selection", "link"]
    });
  });
});

async function analyzeText(text, source, useLlm) {
  const content = String(text || "").trim().slice(0, MAX_CONTEXT_LENGTH);
  if (!content) throw new Error("Select message text or a link first.");
  const response = await fetch(API_URL, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ text: content, source, lang: "en", use_llm: useLlm })
  });
  const result = await response.json();
  if (!response.ok) throw new Error(result.error?.message || "The local analysis request failed.");
  await chrome.storage.local.set({ latestAnalysis: result, latestAnalysisError: "" });
  return result;
}

chrome.contextMenus.onClicked.addListener(async (info) => {
  if (info.menuItemId !== "scamshield-check") return;
  const text = info.selectionText || info.linkUrl || "";
  try {
    await analyzeText(text, "web", true);
  } catch (error) {
    await chrome.storage.local.set({ latestAnalysis: null, latestAnalysisError: error.message });
  }
});

chrome.runtime.onMessage.addListener((message, _sender, sendResponse) => {
  if (message?.type !== "scamshield-analyze" || typeof message.text !== "string") return;
  chrome.storage.local.get(["remotePageScanning"], (stored) => {
    if (stored.remotePageScanning !== true) {
      sendResponse({ ok: false, error: "Automatic page scanning is disabled." });
      return;
    }
    analyzeText(message.text, "web", false).then(
      (result) => sendResponse({ ok: true, score: result.score, verdict: result.verdict, flags: result.urls?.[0]?.flags || [] }),
      (error) => sendResponse({ ok: false, error: error.message })
    );
  });
  return true;
});
