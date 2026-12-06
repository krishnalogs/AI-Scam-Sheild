import base64
import hashlib
import json
import logging
import os
import time
from datetime import datetime, timezone
from urllib.error import URLError
from urllib.parse import quote, urlsplit
from urllib.request import Request, urlopen

CACHE_SECONDS = 3600
_cache: dict[str, tuple[float, list[dict]]] = {}


def _cache_key(url: str) -> str:
    return hashlib.sha256(url.encode("utf-8")).hexdigest()


def _json_request(request: Request) -> dict:
    with urlopen(request, timeout=4) as response:
        return json.loads(response.read().decode("utf-8"))


def _safe_browsing(url: str) -> list[dict]:
    api_key = os.environ.get("GOOGLE_SAFE_BROWSING_API_KEY", "")
    if not api_key:
        return []
    request = Request(
        f"https://safebrowsing.googleapis.com/v4/threatMatches:find?key={quote(api_key)}",
        data=json.dumps({
            "client": {"clientId": "scamshield-local", "clientVersion": "1.0"},
            "threatInfo": {
                "threatTypes": ["MALWARE", "SOCIAL_ENGINEERING", "UNWANTED_SOFTWARE"],
                "platformTypes": ["ANY_PLATFORM"],
                "threatEntryTypes": ["URL"],
                "threatEntries": [{"url": url}],
            },
        }).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    result = _json_request(request)
    if result.get("matches"):
        return [{
            "id": "reputation_safe_browsing",
            "title": "Google Safe Browsing reported a threat",
            "why": "An optional reputation service matched this URL to a known unsafe resource.",
            "severity": "high",
            "evidence": url,
            "weight": 40,
        }]
    return []


def _virustotal(url: str) -> list[dict]:
    api_key = os.environ.get("VIRUSTOTAL_API_KEY", "")
    if not api_key:
        return []
    url_id = base64.urlsafe_b64encode(url.encode("utf-8")).decode("ascii").rstrip("=")
    request = Request(
        f"https://www.virustotal.com/api/v3/urls/{url_id}",
        headers={"x-apikey": api_key},
    )
    result = _json_request(request)
    stats = result.get("data", {}).get("attributes", {}).get("last_analysis_stats", {})
    if stats.get("malicious", 0) > 0:
        return [{
            "id": "reputation_virustotal",
            "title": "VirusTotal reports malicious detections",
            "why": "An optional reputation service found malicious detections for this URL; results can be incomplete or disputed.",
            "severity": "high",
            "evidence": url,
            "weight": 35,
        }]
    return []


def _rdap_domain_age(url: str) -> list[dict]:
    host = urlsplit(url if "://" in url else f"https://{url}").hostname
    if not host:
        return []
    request = Request(f"https://rdap.org/domain/{quote(host, safe='.-')}", headers={"Accept": "application/rdap+json"})
    result = _json_request(request)
    registered_at = None
    for event in result.get("events", []):
        if event.get("eventAction", "").lower() in {"registration", "registered"}:
            registered_at = event.get("eventDate")
            break
    if not registered_at:
        return []
    registered = datetime.fromisoformat(registered_at.replace("Z", "+00:00"))
    if registered.tzinfo is None:
        registered = registered.replace(tzinfo=timezone.utc)
    age_days = (datetime.now(timezone.utc) - registered).days
    if 0 <= age_days < 30:
        return [{
            "id": "reputation_new_domain",
            "title": "Recently registered domain",
            "why": f"Optional RDAP registration data indicates this domain is about {age_days} days old; new domains deserve extra verification.",
            "severity": "high",
            "evidence": host,
            "weight": 30,
        }]
    return []


def check_url(url: str) -> list[dict]:
    if os.environ.get("ENABLE_REPUTATION", "false").strip().lower() not in {"1", "true", "yes"}:
        return []
    key = _cache_key(url)
    cached = _cache.get(key)
    if cached and cached[0] > time.monotonic():
        return cached[1]

    findings = []
    providers = []
    if os.environ.get("GOOGLE_SAFE_BROWSING_API_KEY"):
        providers.append(_safe_browsing)
    if os.environ.get("VIRUSTOTAL_API_KEY"):
        providers.append(_virustotal)
    if os.environ.get("ENABLE_RDAP_AGE", "false").strip().lower() in {"1", "true", "yes"}:
        providers.append(_rdap_domain_age)
    for provider in providers:
        try:
            findings.extend(provider(url))
        except (URLError, TimeoutError, OSError, ValueError, KeyError, TypeError, json.JSONDecodeError):
            logging.warning("Optional reputation provider failed: %s", provider.__name__)

    _cache[key] = (time.monotonic() + CACHE_SECONDS, findings)
    return findings
