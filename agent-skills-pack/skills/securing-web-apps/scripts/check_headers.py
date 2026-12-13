#!/usr/bin/env python3
"""Grade a URL's security headers and cookies. Read-only: sends one GET request.

Usage: python3 check_headers.py https://example.com [--json]
Exit code: 0 if grade is A or B, 1 otherwise, 2 on usage/network error.
Standard library only.
"""
import json
import re
import ssl
import sys
import urllib.error
import urllib.request

CHECKS = [
    # (header, weight, validator, advice)
    ("strict-transport-security", 15,
     lambda v: (m := re.search(r"max-age=(\d+)", v)) is not None and int(m.group(1)) >= 31536000,
     "Set Strict-Transport-Security: max-age=63072000; includeSubDomains; preload"),
    ("content-security-policy", 25,
     lambda v: "default-src" in v or "script-src" in v,
     "Add a nonce-based CSP with default-src, script-src, object-src 'none', base-uri 'none', frame-ancestors"),
    ("x-content-type-options", 10, lambda v: v.strip().lower() == "nosniff",
     "Set X-Content-Type-Options: nosniff"),
    ("referrer-policy", 10,
     lambda v: v.split(",")[-1].strip().lower() in {"no-referrer", "strict-origin", "strict-origin-when-cross-origin", "same-origin"},
     "Set Referrer-Policy: strict-origin-when-cross-origin"),
    ("permissions-policy", 10, lambda v: len(v) > 0,
     "Set Permissions-Policy to disable unused features, e.g. camera=(), microphone=(), geolocation=()"),
    ("cross-origin-opener-policy", 10, lambda v: v.strip().lower().startswith("same-origin"),
     "Set Cross-Origin-Opener-Policy: same-origin"),
]


def csp_warnings(csp: str):
    w = []
    if "'unsafe-eval'" in csp:
        w.append("CSP allows 'unsafe-eval'")
    if "'unsafe-inline'" in csp and "nonce-" not in csp and "sha256-" not in csp:
        w.append("CSP allows 'unsafe-inline' without nonce/hash (inline XSS not blocked)")
    if "object-src" not in csp and "default-src 'none'" not in csp:
        w.append("CSP missing object-src 'none'")
    if "base-uri" not in csp:
        w.append("CSP missing base-uri")
    if "frame-ancestors" not in csp:
        w.append("CSP missing frame-ancestors (clickjacking)")
    if re.search(r"script-src[^;]*\s(\*|https:|http:)(\s|;|$)", csp) and "strict-dynamic" not in csp:
        w.append("CSP script-src allows any host")
    return w


def cookie_warnings(set_cookies):
    w = []
    for c in set_cookies:
        name = c.split("=", 1)[0].strip()
        low = c.lower()
        if "secure" not in low:
            w.append(f"Cookie {name}: missing Secure")
        if "httponly" not in low and re.search(r"sess|auth|token|sid", name, re.I):
            w.append(f"Cookie {name}: looks like a session cookie but missing HttpOnly")
        if "samesite" not in low:
            w.append(f"Cookie {name}: missing SameSite")
    return w


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    as_json = "--json" in sys.argv
    if len(args) != 1 or not args[0].startswith(("http://", "https://")):
        print(__doc__)
        sys.exit(2)
    url = args[0]
    req = urllib.request.Request(url, headers={"User-Agent": "check-headers/1.0"})
    try:
        resp = urllib.request.urlopen(req, timeout=15, context=ssl.create_default_context())
    except urllib.error.HTTPError as e:
        resp = e  # still has headers
    except Exception as e:  # network or TLS error
        print(f"Error fetching {url}: {e}")
        sys.exit(2)

    headers = {k.lower(): v for k, v in resp.headers.items()}
    set_cookies = resp.headers.get_all("Set-Cookie") or []
    score, total, results, warnings = 0, 0, [], []

    for name, weight, ok, advice in CHECKS:
        total += weight
        val = headers.get(name)
        passed = bool(val) and ok(val)
        if name == "content-security-policy" and not val and "content-security-policy-report-only" in headers:
            warnings.append("CSP is report-only (not enforced)")
        if passed:
            score += weight
        results.append({"header": name, "value": val, "pass": passed, "advice": None if passed else advice})

    total += 10
    xfo = headers.get("x-frame-options", "").upper()
    if xfo in {"DENY", "SAMEORIGIN"} or "frame-ancestors" in headers.get("content-security-policy", ""):
        score += 10
    else:
        warnings.append("No clickjacking protection (CSP frame-ancestors or X-Frame-Options)")

    if headers.get("content-security-policy"):
        warnings += csp_warnings(headers["content-security-policy"])
    warnings += cookie_warnings(set_cookies)
    for leak in ("server", "x-powered-by", "x-aspnet-version"):
        if leak in headers and re.search(r"\d", headers[leak]):
            warnings.append(f"{leak} header discloses version: {headers[leak]}")
    if url.startswith("http://"):
        warnings.append("URL is plain HTTP")

    pct = round(100 * score / total)
    grade = "A" if pct >= 90 else "B" if pct >= 75 else "C" if pct >= 60 else "D" if pct >= 40 else "F"
    out = {"url": url, "status": getattr(resp, "status", None), "score": pct, "grade": grade,
           "checks": results, "warnings": warnings}
    if as_json:
        print(json.dumps(out, indent=2))
    else:
        print(f"{url}  ->  grade {grade} ({pct}/100)")
        for r in results:
            mark = "PASS" if r["pass"] else "FAIL"
            print(f"  [{mark}] {r['header']}" + ("" if r["pass"] else f"  -> {r['advice']}"))
        for w in warnings:
            print(f"  [WARN] {w}")
    sys.exit(0 if grade in {"A", "B"} else 1)


if __name__ == "__main__":
    main()
