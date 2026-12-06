import json
import math
from pathlib import Path

import pytest

from backend.engine import _configuration, _extract_urls, analyze

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize(
    ("text", "expected_id"),
    [
        ("Act now, respond immediately.", "urgency"),
        ("Your account is frozen and legal action is pending.", "threat_fear"),
        ("Send your OTP, PIN, and CVV.", "credentials"),
        ("Update your KYC today.", "kyc_bait"),
        ("You won a lottery prize and cashback.", "too_good"),
        ("Pay a refundable redelivery fee.", "upfront_fee"),
        ("Send a UPI collect request to the safe account.", "untraceable_payment"),
        ("CBI has issued this instruction.", "authority_impersonation"),
        ("Stay on video call and do not tell anyone.", "secrecy_isolation"),
        ("Move this conversation to WhatsApp.", "channel_switch"),
        ("Dear customer, please read this.", "generic_greeting"),
        ("Click this link to install the APK.", "click_download"),
        ("URGENT ACT NOW CLAIM PRIZE", "all_caps"),
    ],
)
def test_configured_rules_detect_their_examples(text, expected_id):
    result = analyze(text)

    assert any(finding["id"] == expected_id for finding in result["findings"])


def test_negative_credential_warning_is_not_misclassified_as_a_request():
    result = analyze("Your bank will never ask you to share your OTP or password.")

    assert not any(finding["id"] == "credentials" for finding in result["findings"])
    assert result["verdict"] == "Low-risk"


@pytest.mark.parametrize(
    ("url", "expected_flag"),
    [
        ("http://192.0.2.1/login", "raw_ip"),
        ("https://xn--amzon-9za.example/login", "punycode"),
        ("https://bit.ly/claim", "shortener"),
        ("https://shop.example.xyz/", "high_abuse_tld"),
        ("https://trusted.example@evil.test/login", "at_trick"),
        ("https://a.b.c.d.e.example.com/login", "excessive_subdomains"),
        ("https://many-hyphen-host-name.com/", "multiple_hyphens"),
        ("http://example.com/", "no_https"),
        ("https://sbi-login.example.com/verify", "brand_impersonation"),
        ("http://example.com/login", "credential_words"),
    ],
)
def test_url_analyzer_flags_local_heuristics(url, expected_flag):
    result = analyze(url)

    assert expected_flag in result["urls"][0]["flags"]


def test_official_amazon_in_domain_is_not_flagged_as_impersonation():
    result = analyze("Your Amazon.in order is out for delivery at https://www.amazon.in/orders")

    assert result["verdict"] == "Low-risk"
    assert "brand_impersonation" not in result["urls"][0]["flags"]


def test_combination_boost_adds_a_traceable_finding():
    result = analyze("Urgent: send your OTP at https://example.com/verify")

    assert any(finding["id"] == "urgency_and_credentials" for finding in result["findings"])
    assert result["score"] == min(99, round(100 * (1 - math.exp(-result["_score_units"] / 55))))


def test_urgency_and_link_combination_adds_a_finding():
    result = analyze("Act now: https://example.com/")

    assert any(finding["id"] == "urgency_and_link" for finding in result["findings"])


def test_highlights_are_valid_ranges_and_url_extraction_preserves_source_text():
    text = "Please verify now at http://example.com/login."
    result = analyze(text)
    urls = _extract_urls(text)

    assert urls[0]["url"] == "http://example.com/login"
    assert all(0 <= start < end <= len(text) for start, end in result["highlights"])
    assert any(text[start:end] == urls[0]["url"] for start, end in result["highlights"])


def test_highlight_ranges_use_unicode_code_point_offsets():
    text = "🚨 Urgent: send your OTP."
    result = analyze(text)

    assert any(text[start:end] == "Urgent" for start, end in result["highlights"])
    assert any(text[start:end] == "OTP" for start, end in result["highlights"])


def test_authority_and_secrecy_combination_is_reported():
    result = analyze("This is CBI. Do not tell anyone and stay on the video call.")

    assert any(finding["id"] == "authority_and_secrecy" for finding in result["findings"])


def test_pattern_file_is_configurable_and_includes_required_rule_groups():
    patterns, brands, _ = _configuration()

    assert len(patterns["patterns"]) >= 13
    assert {"amazon", "sbi", "hdfc", "icici", "paytm", "phonepe"} <= set(brands)
    assert len(patterns["combination_boosts"]) >= 2


def test_labelled_dataset_has_at_least_twenty_balanced_examples():
    examples = json.loads((ROOT / "tests" / "test_samples" / "examples.json").read_text(encoding="utf-8"))

    assert len(examples) >= 20
    assert {item["label"] for item in examples} == {"scam", "legitimate"}
