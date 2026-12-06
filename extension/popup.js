const input = document.getElementById("message");
const button = document.getElementById("analyze");
const result = document.getElementById("result");
const remotePageScanning = document.getElementById("remote-page-scanning");

function showResult(report) {
  result.replaceChildren();
  const score = document.createElement("p");
  score.className = "score";
  score.textContent = `${report.verdict} — ${report.score}/99`;
  result.append(score);
  for (const finding of (report.findings || []).slice(0, 3)) {
    const item = document.createElement("p");
    item.className = "finding";
    item.textContent = `${finding.title}: ${finding.why} Evidence: “${finding.evidence}”`;
    result.append(item);
  }
  for (const advice of (report.advice?.do || []).slice(0, 2)) {
    const item = document.createElement("p");
    item.className = "finding";
    item.textContent = `Do: ${advice}`;
    result.append(item);
  }
}

chrome.storage.local.get(["latestAnalysis", "latestAnalysisError", "remotePageScanning"], (stored) => {
  remotePageScanning.checked = stored.remotePageScanning === true;
  if (stored.latestAnalysis) showResult(stored.latestAnalysis);
  else if (stored.latestAnalysisError) result.textContent = stored.latestAnalysisError;
});

remotePageScanning.addEventListener("change", () => {
  chrome.storage.local.set({ remotePageScanning: remotePageScanning.checked });
});

button.addEventListener("click", async () => {
  button.disabled = true;
  button.textContent = "Analyzing…";
  result.textContent = "";
  try {
    const response = await fetch("https://ai-scam-shield-one.vercel.app/analyze", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text: input.value, source: "web", lang: "en", use_llm: true })
    });
    const payload = await response.json();
    if (!response.ok) throw new Error(payload.error?.message || "The hosted API request failed.");
    await chrome.storage.local.set({ latestAnalysis: payload, latestAnalysisError: "" });
    showResult(payload);
  } catch (error) {
    await chrome.storage.local.set({ latestAnalysis: null, latestAnalysisError: error.message || "" });
    result.textContent = error.message || "Could not reach the ScamShield API.";
  } finally {
    button.disabled = false;
    button.textContent = "Analyze on ScamShield";
  }
});
