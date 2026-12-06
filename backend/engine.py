import ipaddress
import json
import math
import re
from functools import lru_cache
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
URL_PATTERN = re.compile(
    r"(?i)\b(?:https?://|www\.)[^\s<>\"']+|(?<![@\w])(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,}(?::\d+)?(?:/[^\s<>\"']*)?"
)
TRAILING_URL_PUNCTUATION = ".,;:!?)]}"
SEVERITY_ORDER = {"high": 0, "medium": 1, "low": 2}
MULTI_LABEL_SUFFIXES = {
    "co.in", "com.in", "net.in", "org.in", "co.uk", "org.uk", "com.au",
    "co.nz", "co.jp", "co.kr", "com.br", "com.cn", "com.sg", "co.za",
}


@lru_cache(maxsize=1)
def _configuration() -> tuple[dict, dict, list[tuple[dict, re.Pattern, re.Pattern | None]]]:
    patterns = json.loads((ROOT / "data" / "patterns.json").read_text(encoding="utf-8"))
    brands = json.loads((ROOT / "data" / "brands.json").read_text(encoding="utf-8"))
    compiled = []
    for rule in patterns["patterns"]:
        flags = 0 if rule.get("case_sensitive") else re.IGNORECASE
        ignore_pattern = re.compile(rule["ignore_regex"], re.IGNORECASE) if rule.get("ignore_regex") else None
        compiled.append((rule, re.compile(rule["regex"], flags), ignore_pattern))
    return patterns, brands, compiled


def _normalise_host(host: str) -> str:
    try:
        host = host.encode("ascii").decode("idna")
    except UnicodeError:
        pass
    return host.lower().replace("0", "o").replace("1", "l").replace("rn", "m")


def _registered_domain(host: str) -> str:
    labels = [label for label in host.lower().strip(".").split(".") if label]
    if len(labels) < 2:
        return host.lower()
    suffix = ".".join(labels[-2:])
    if suffix in MULTI_LABEL_SUFFIXES and len(labels) >= 3:
        return ".".join(labels[-3:])
    return suffix


def _extract_urls(text: str) -> list[dict]:
    found = []
    seen = set()
    for match in URL_PATTERN.finditer(text):
        raw_url = match.group(0).rstrip(TRAILING_URL_PUNCTUATION)
        end = match.start() + len(raw_url)
        if not raw_url:
            continue
        key = raw_url.casefold()
        if key in seen:
            continue
        seen.add(key)
        parse_value = raw_url if "://" in raw_url else f"https://{raw_url}"
        try:
            parsed = urlsplit(parse_value)
            host = (parsed.hostname or "").rstrip(".").lower()
        except ValueError:
            parsed = None
            host = ""
        found.append({
            "url": raw_url,
            "host": host,
            "scheme": parsed.scheme if parsed else "",
            "has_https": raw_url.lower().startswith("https://"),
            "netloc": parsed.netloc if parsed else "",
            "path": f"{parsed.path}?{parsed.query}" if parsed else "",
            "start": match.start(),
            "end": end,
        })
    return found


def _severity_for(flag: str) -> str:
    return {
        "raw_ip": "high",
        "punycode": "high",
        "at_trick": "high",
        "brand_impersonation": "high",
        "invalid_url": "medium",
        "shortener": "medium",
        "high_abuse_tld": "medium",
        "excessive_subdomains": "medium",
        "credential_words": "medium",
        "multiple_hyphens": "low",
        "no_https": "low",
    }[flag]


def _why_for(flag: str, host: str) -> tuple[str, str]:
    details = {
        "raw_ip": ("Raw IP address in link", "A numeric IP address hides the familiar website name."),
        "punycode": ("Encoded lookalike domain", "Punycode can make a deceptive lookalike domain appear similar to a trusted name."),
        "shortener": ("Shortened link", "A shortened link hides its final destination."),
        "high_abuse_tld": ("Higher-risk domain ending", "This domain ending is frequently abused; the ending alone does not prove a scam."),
        "at_trick": ("Misleading @ URL", "Text before @ in a URL can look like the trusted host while the browser visits the host after @."),
        "excessive_subdomains": ("Many nested subdomains", "Multiple subdomains can obscure the registered domain a person should verify."),
        "multiple_hyphens": ("Several hyphens in the host", "Several hyphens can be used to imitate a brand or create a misleading domain."),
        "no_https": ("Link does not use HTTPS", "The link does not specify HTTPS encryption. HTTPS alone would not prove a site is trustworthy."),
        "brand_impersonation": ("Possible brand impersonation", f"The host resembles {host} but its registered domain is not in the local official-domain list."),
        "credential_words": ("Credential-related URL words", "Words such as login, verify, or wallet appear in a link that already has another warning sign."),
        "invalid_url": ("Unparseable link", "The link could not be parsed safely, so its destination cannot be assessed."),
    }
    return details[flag]


def _analyze_url(item: dict, config: dict, brands: dict) -> tuple[list[str], list[dict]]:
    flags = []
    host = item["host"]
    if not host:
        flags.append("invalid_url")
    else:
        try:
            ipaddress.ip_address(host)
        except ValueError:
            pass
        else:
            flags.append("raw_ip")

        if "xn--" in host:
            flags.append("punycode")
        bare_host = host.removeprefix("www.")
        if bare_host in config["url_checks"]["shorteners"]:
            flags.append("shortener")
        tld = bare_host.rsplit(".", 1)[-1]
        if tld in config["url_checks"]["high_abuse_tlds"]:
            flags.append("high_abuse_tld")
        if item["netloc"].count("@") or "@" in item["url"].split("/", 3)[-1].split("?", 1)[0]:
            flags.append("at_trick")
        labels = bare_host.split(".")
        if len(labels) > 5:
            flags.append("excessive_subdomains")
        if bare_host.count("-") >= 2:
            flags.append("multiple_hyphens")
        if not item["has_https"]:
            flags.append("no_https")

        normalized_host = _normalise_host(bare_host)
        registrable = _normalise_host(_registered_domain(bare_host))
        for brand, official_domains in brands.items():
            token = _normalise_host(brand.replace(" ", ""))
            official = {_normalise_host(_registered_domain(domain)) for domain in official_domains}
            if token and token in normalized_host and registrable not in official:
                flags.append("brand_impersonation")
                break

        credential_words = config["url_checks"]["credential_words"]
        if any(word in f"{host}{item['path']}".lower() for word in credential_words) and flags:
            flags.append("credential_words")

    flags = list(dict.fromkeys(flags))
    findings = []
    for flag in flags:
        title, why = _why_for(flag, host or item["url"])
        findings.append({
            "id": f"url_{flag}",
            "title": title,
            "why": why,
            "severity": _severity_for(flag),
            "evidence": item["url"],
            "start": item["start"],
            "end": item["end"],
            "weight": config["url_checks"]["weights"].get(flag, 0),
        })
    return flags, findings


def _merge_highlights(ranges: list[list[int]]) -> list[list[int]]:
    merged = []
    for start, end in sorted(ranges):
        if merged and start <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], end)
        else:
            merged.append([start, end])
    return merged


def _advice(rule_ids: set[str], url_flags: set[str]) -> dict[str, list[str]]:
    do = ["Verify the claim using contact details from the organization's official website or app."]
    dont = ["Do not share OTPs, passwords, PINs, CVVs, or full identity details in response to a message."]
    if rule_ids.intersection({"credentials", "kyc_bait"}):
        do.insert(0, "Open the official app or type the organization's known website address yourself.")
    if rule_ids.intersection({"upfront_fee", "untraceable_payment"}) or "credential_words" in url_flags:
        dont.append("Do not pay an upfront fee or use gift cards, crypto, or an unexpected UPI collect request.")
    if rule_ids.intersection({"threat_fear", "secrecy_isolation"}):
        do.append("End the call or conversation and independently contact someone you trust.")
        dont.append("Do not stay isolated on a call or keep a supposed investigation secret.")
    if rule_ids.intersection({"click_download"}) or url_flags:
        dont.append("Do not open suspicious links, attachments, or APK files.")
    return {"do": do, "dont": dont}


def score_from_weight(weight_sum: int) -> int:
    return min(99, round(100 * (1 - math.exp(-weight_sum / 55))))


def verdict_for_score(score: int) -> str:
    if score < 18:
        return "Low-risk"
    if score < 42:
        return "Be cautious"
    if score < 70:
        return "Likely scam"
    return "Almost certainly a scam"


def analyze(text: str) -> dict:
    config, brands, compiled_rules = _configuration()
    findings = []
    highlights = []
    rule_ids = set()
    tactics = []
    score_units = 0
    rule_matches = {}

    for rule, pattern, ignore_pattern in compiled_rules:
        matches = []
        for match in pattern.finditer(text):
            context = text[max(0, match.start() - 70):match.end() + 10]
            if ignore_pattern and ignore_pattern.search(context):
                continue
            matches.append(match)
        if not matches:
            continue
        rule_ids.add(rule["id"])
        score_units += rule["weight"]
        if rule["tactic"] not in tactics:
            tactics.append(rule["tactic"])
        rule_matches[rule["id"]] = matches
        for match in matches:
            highlights.append([match.start(), match.end()])
        for match in matches[:5]:
            findings.append({
                "id": rule["id"],
                "title": rule["title"],
                "why": rule["why"],
                "severity": rule["severity"],
                "evidence": match.group(0),
                "start": match.start(),
                "end": match.end(),
            })

    urls = _extract_urls(text)
    all_url_flags = set()
    for item in urls:
        flags, url_findings = _analyze_url(item, config, brands)
        item["flags"] = flags
        all_url_flags.update(flags)
        findings.extend(url_findings)
        if flags and "Suspicious link indicators" not in tactics:
            tactics.append("Suspicious link indicators")
        for finding in url_findings:
            score_units += finding["weight"]
        if flags:
            highlights.append([item["start"], item["end"]])

    for boost in config["combination_boosts"]:
        required = set(boost["requires"])
        satisfied = required.issubset(rule_ids | ({"url_present"} if urls else set()))
        if not satisfied:
            continue
        score_units += boost["weight"]
        tactics.append(boost["tactic"])
        evidence = []
        for required_id in boost["requires"]:
            if required_id == "url_present":
                if urls:
                    evidence.append(urls[0]["url"])
            elif rule_matches.get(required_id):
                evidence.append(rule_matches[required_id][0].group(0))
        findings.append({
            "id": boost["id"],
            "title": boost["title"],
            "why": boost["why"],
            "severity": boost["severity"],
            "evidence": " … ".join(evidence),
        })

    score = score_from_weight(score_units)
    verdict = verdict_for_score(score)

    findings.sort(key=lambda finding: (SEVERITY_ORDER[finding["severity"]], finding["title"]))
    public_findings = [
        {key: finding[key] for key in ("id", "title", "why", "severity", "evidence")}
        for finding in findings[:50]
    ]
    return {
        "score": score,
        "verdict": verdict,
        "tactics": list(dict.fromkeys(tactics)),
        "findings": public_findings,
        "urls": [{"url": item["url"], "flags": item["flags"]} for item in urls],
        "highlights": _merge_highlights(highlights),
        "advice": _advice(rule_ids, all_url_flags),
        "llm": None,
        "_score_units": score_units,
    }
