(() => {
  const MAX_LINK_CHECKS = 12;
  const checked = new WeakMap();
  const annotations = new WeakMap();
  const generations = new WeakMap();
  let linkChecks = 0;
  let observer = null;

  function looksWorthChecking(rawUrl) {
    try {
      const url = new URL(rawUrl);
      const host = url.hostname.toLowerCase();
      const path = `${url.pathname}${url.search}`.toLowerCase();
      const officialDomains = [
        "amazon.in", "amazon.com", "sbi.co.in", "hdfcbank.com", "hdfc.com",
        "icicibank.com", "paytm.com", "phonepe.com", "google.com", "google.co.in",
        "microsoft.com", "live.com", "office.com", "apple.com", "flipkart.com",
        "indiapost.gov.in", "dhl.com", "fedex.com", "ups.com", "whatsapp.com",
        "instagram.com", "facebook.com", "netflix.com", "rbi.org.in"
      ];
      const looksLikeOfficialDomain = officialDomains.some((domain) => host === domain || host.endsWith(`.${domain}`));
      const brandNameInHost = /amazon|sbi|hdfc|icici|paytm|phonepe|google|microsoft|apple|flipkart|indiapost|dhl|fedex|ups|whatsapp|instagram|facebook|netflix|rbi/.test(host);
      return url.protocol !== "https:"
        || /^\d{1,3}(?:\.\d{1,3}){3}$/.test(host)
        || Boolean(url.username || url.password)
        || host.includes("xn--")
        || host.split(".").length > 5
        || (host.match(/-/g) || []).length >= 2
        || /\.(top|xyz|click|icu|zip|tk|work|quest)$/.test(host)
        || /(^|\.)?(bit\.ly|tinyurl\.com|t\.co|is\.gd|cutt\.ly)$/.test(host)
        || /(login|verify|kyc|wallet|claim)/.test(path)
        || (brandNameInHost && !looksLikeOfficialDomain);
    } catch {
      return false;
    }
  }

  function clearAnnotation(anchor) {
    const annotation = annotations.get(anchor);
    if (!annotation) return;
    annotation.badge?.remove();
    anchor.title = annotation.originalTitle;
    delete anchor.dataset.scamshieldRisk;
    annotations.delete(anchor);
  }

  function inspectLink(anchor) {
    const url = anchor.href;
    if (checked.get(anchor) === url) return;
    if (checked.has(anchor)) clearAnnotation(anchor);
    checked.set(anchor, url);
    const generation = (generations.get(anchor) || 0) + 1;
    generations.set(anchor, generation);
    if (linkChecks >= MAX_LINK_CHECKS || !looksWorthChecking(url)) return;
    linkChecks += 1;
    chrome.runtime.sendMessage({ type: "scamshield-analyze", text: url }, (result) => {
      if (chrome.runtime.lastError || !result?.ok) return;
      if (anchor.href !== url || generations.get(anchor) !== generation) return;
      if (result.score < 42 && !result.flags.length) return;
      clearAnnotation(anchor);
      anchor.dataset.scamshieldRisk = "warning";
      const originalTitle = anchor.title;
      anchor.title = `${originalTitle ? `${originalTitle} — ` : ""}ScamShield: ${result.verdict} (${result.score}/99)`;
      const badge = document.createElement("span");
      badge.className = "scamshield-warning-badge";
      badge.textContent = " ScamShield warning";
      badge.setAttribute("aria-label", `ScamShield warning: ${result.verdict}`);
      badge.style.cssText = "display:inline-block;margin-inline-start:4px;padding:1px 5px;border-radius:4px;background:#991b1b;color:white;font:600 11px/1.5 sans-serif;vertical-align:middle";
      anchor.insertAdjacentElement("afterend", badge);
      annotations.set(anchor, { badge, originalTitle });
    });
  }

  function scan(root) {
    if (root instanceof HTMLAnchorElement) inspectLink(root);
    if (root.querySelectorAll) root.querySelectorAll("a[href]").forEach(inspectLink);
  }

  function startScanning() {
    if (observer) return;
    linkChecks = 0;
    scan(document);
    observer = new MutationObserver((records) => {
      for (const record of records) {
        if (record.type === "attributes") {
          if (record.target instanceof HTMLAnchorElement) inspectLink(record.target);
          continue;
        }
        record.addedNodes.forEach((node) => {
          if (node instanceof Element) scan(node);
        });
      }
    });
    observer.observe(document.documentElement, {
      childList: true,
      subtree: true,
      attributes: true,
      attributeFilter: ["href"]
    });
  }

  function stopScanning() {
    observer?.disconnect();
    observer = null;
  }

  chrome.storage.local.get(["remotePageScanning"], (stored) => {
    if (stored.remotePageScanning === true) startScanning();
  });

  chrome.storage.onChanged.addListener((changes, areaName) => {
    if (areaName !== "local" || !changes.remotePageScanning) return;
    if (changes.remotePageScanning.newValue === true) startScanning();
    else stopScanning();
  });
})();
