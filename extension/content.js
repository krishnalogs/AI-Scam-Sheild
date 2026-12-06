(() => {
  const MAX_LINK_CHECKS = 12;
  const checked = new WeakSet();
  let linkChecks = 0;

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

  function inspectLink(anchor) {
    if (checked.has(anchor) || linkChecks >= MAX_LINK_CHECKS) return;
    checked.add(anchor);
    const url = anchor.href;
    if (!looksWorthChecking(url)) return;
    linkChecks += 1;
    chrome.runtime.sendMessage({ type: "scamshield-analyze", text: url }, (result) => {
      if (chrome.runtime.lastError || !result?.ok) return;
      if (result.score < 42 && !result.flags.length) return;
      anchor.dataset.scamshieldRisk = "warning";
      anchor.title = `${anchor.title ? `${anchor.title} — ` : ""}ScamShield: ${result.verdict} (${result.score}/99)`;
      const badge = document.createElement("span");
      badge.className = "scamshield-warning-badge";
      badge.textContent = " ScamShield warning";
      badge.setAttribute("aria-label", `ScamShield warning: ${result.verdict}`);
      badge.style.cssText = "display:inline-block;margin-inline-start:4px;padding:1px 5px;border-radius:4px;background:#991b1b;color:white;font:600 11px/1.5 sans-serif;vertical-align:middle";
      anchor.insertAdjacentElement("afterend", badge);
    });
  }

  function scan(root) {
    if (root instanceof HTMLAnchorElement) inspectLink(root);
    if (root.querySelectorAll) root.querySelectorAll("a[href]").forEach(inspectLink);
  }

  chrome.storage.local.get(["remotePageScanning"], (stored) => {
    if (stored.remotePageScanning !== true) return;
    scan(document);
    const observer = new MutationObserver((records) => {
      for (const record of records) {
        record.addedNodes.forEach((node) => {
          if (node instanceof Element) scan(node);
        });
      }
    });
    observer.observe(document.documentElement, { childList: true, subtree: true });
  });
})();
