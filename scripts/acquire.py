"""Fetch public rule sources and turn them into Clash classical rules.

Passthrough files are kept byte for byte. Official pages contribute only the
vendor-owned hosts a routing rule can safely carry. v2fly/domain-list-community
lists are MIT and are converted, not relicensed away from that notice.
Catalog omit_rules drops shared third-party hosts from a service list on every
refresh, including a later copy of the same host under another rule type.
"""

from __future__ import annotations

import json
import re
import time
import urllib.error
import urllib.request
from datetime import datetime

UA = "PatonOS-Network-Rules/1.0 (+https://github.com/Paton-Liu/PatonOS-Network-Rules)"
V2FLY_RAW = "https://raw.githubusercontent.com/v2fly/domain-list-community/master/data/"
V2FLY_REPO = "v2fly/domain-list-community"

MIT_NOTICE = (
    "Converted from v2fly/domain-list-community, MIT License. "
    "Copyright (c) 2018-2019 V2Ray. Permission is hereby granted, free of charge, "
    "to any person obtaining a copy of this software and associated documentation "
    "files to deal in them without restriction, including the rights to use, copy, "
    "modify, merge, publish, distribute, sublicense, and/or sell copies, subject to "
    "including this copyright notice and the permission notice. "
    "The list is provided as is, without warranty."
)

# Shared infrastructure named on an official allowlist, but not owned by the
# vendor. Putting these in a service rule would capture unrelated traffic.
OPENAI_THIRD_PARTIES = {
    "sendgrid.net",
    "intercom.io",
    "intercomcdn.com",
    "workos.com",
    "workoscdn.com",
    "imgix.net",
    "cloudflare.com",
    "apple.com",
    "stripe.com",
    "sentry.io",
    "datadoghq.com",
}
CLAUDE_THIRD_PARTIES = {
    "hcaptcha.com",
    "googleapis.com",
    "npmjs.org",
    "github.com",
    "githubusercontent.com",
    "googlesource.com",
    "datadoghq.com",
    "brew.sh",
    "fonts.googleapis.com",
    "fonts.gstatic.com",
    "cdnjs.cloudflare.com",
    "jsdelivr.net",
    "cdn.tailwindcss.com",
    "jquery.com",
    "unpkg.com",
    "b-cdn.net",
    "sentry.io",
}


def download(url: str) -> bytes:
    last: Exception | None = None
    for attempt in range(4):
        try:
            request = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "*/*"})
            with urllib.request.urlopen(request, timeout=90) as response:
                data = response.read()
            head = data[:400].lstrip().lower()
            if len(data) < 15 or head.startswith(b"<html") or head.startswith(b"404"):
                # Apple and OpenAI help pages are HTML by design. Callers that
                # expect HTML use download_text and skip this helper's reject
                # only when the URL is passed to download_document.
                if not _allow_html(url):
                    raise RuntimeError(f"unexpected body ({len(data)} bytes)")
            return data
        except Exception as exc:  # noqa: BLE001
            last = exc
            time.sleep(2**attempt)
    raise RuntimeError(f"download failed {url}: {last}")


def _allow_html(url: str) -> bool:
    return any(
        host in url
        for host in (
            "help.openai.com",
            "support.apple.com",
            "code.claude.com",
        )
    )


def download_text(url: str) -> str:
    return download(url).decode("utf-8", errors="replace")


class CommitHistoryUnavailable(RuntimeError):
    """GitHub returned a server error after retrying a commit date lookup."""


def github_commit_time(repo: str, path: str) -> str:
    url = f"https://api.github.com/repos/{repo}/commits?path={path}&sha=master&per_page=1"
    last: Exception | None = None
    for attempt in range(4):
        try:
            request = urllib.request.Request(
                url,
                headers={"User-Agent": UA, "Accept": "application/vnd.github+json"},
            )
            with urllib.request.urlopen(request, timeout=60) as response:
                payload = json.load(response)
            if not isinstance(payload, list) or not payload:
                raise RuntimeError(f"no commits for {path}")
            stamp = payload[0]["commit"]["committer"]["date"]
            return stamp.replace("T", " ").replace("Z", "")
        except Exception as exc:  # noqa: BLE001
            last = exc
            time.sleep(2**attempt)
    message = f"commit lookup failed for {repo}/{path}: {last}"
    if isinstance(last, urllib.error.HTTPError) and 500 <= last.code < 600:
        raise CommitHistoryUnavailable(message) from last
    raise RuntimeError(message) from last


def _split_v2fly(line: str) -> tuple[str, str, list[str]] | None:
    body = line.split("#", 1)[0].strip()
    if not body:
        return None
    parts = body.split()
    token = parts[0]
    attrs = [part for part in parts[1:] if part.startswith("@")]
    if token.startswith("include:"):
        return ("include", token.split(":", 1)[1], attrs)
    if ":" in token:
        kind, value = token.split(":", 1)
    else:
        kind, value = "domain", token
    return (kind, value, attrs)


def _rule_from_v2fly(kind: str, value: str) -> str | None:
    value = value.strip()
    if not value or any(char in value for char in " \t'\""):
        return None
    if kind == "domain":
        return f"DOMAIN-SUFFIX,{value}"
    if kind == "full":
        return f"DOMAIN,{value}"
    if kind == "keyword":
        return f"DOMAIN-KEYWORD,{value}"
    if kind == "regexp":
        return None  # handled by portable_regexp so Stash is not given DOMAIN-REGEX
    return None


def portable_regexp(pattern: str) -> list[str]:
    """Replace a v2fly regexp with rules Stash and FlClash both honor.

    Unknown patterns raise. Coverage is not dropped silently.
    """
    exact = {
        r"(^|\.)apiproxy-device-prod-nlb-.+\.amazonaws\.com$": [
            "DOMAIN-KEYWORD,apiproxy-device-prod-nlb-",
        ],
        r"(^|\.)apiproxy-website-nlb-prod-.+\.amazonaws\.com$": [
            "DOMAIN-KEYWORD,apiproxy-website-nlb-prod-",
        ],
        r"(^|\.)dualstack\.apiproxy-.+\.amazonaws\.com$": [
            "DOMAIN-KEYWORD,dualstack.apiproxy-",
        ],
        r"(^|\.)dualstack\.ichnaea-web-.+\.amazonaws\.com$": [
            "DOMAIN-KEYWORD,dualstack.ichnaea-web-",
        ],
        r"^r+[0-9]+(---|\.)sn-(2x3|ni5|j5o)\w{5}\.googlevideo\.com$": [
            "DOMAIN-KEYWORD,sn-2x3",
            "DOMAIN-KEYWORD,sn-ni5",
            "DOMAIN-KEYWORD,sn-j5o",
        ],
        r"^r+[0-9]+(---|\.)sn-(2x3|ni5|j5o)\w{5}\.xn--ngstr-lra8j\.com$": [
            "DOMAIN-KEYWORD,sn-2x3",
            "DOMAIN-KEYWORD,sn-ni5",
            "DOMAIN-KEYWORD,sn-j5o",
        ],
    }
    if pattern in exact:
        return exact[pattern]
    matched = re.fullmatch(r"\^hses\[1-7\]\?\\\.akamaized\\\.net\$", pattern)
    if matched:
        names = ["hses"] + [f"hses{n}" for n in range(1, 8)]
        return [f"DOMAIN,{name}.akamaized.net" for name in names]
    raise RuntimeError(f"unmapped regexp; refusing to drop it: {pattern}")


def expand_v2fly(
    category: str,
    skip_includes: set[str] | None = None,
    cache: dict[str, str] | None = None,
) -> tuple[list[str], list[str]]:
    skip_includes = skip_includes or set()
    cache = cache if cache is not None else {}
    seen: set[str] = set()
    rules: list[str] = []
    files: list[str] = []

    def walk(name: str) -> None:
        if name in seen:
            return
        seen.add(name)
        files.append(name)
        if name not in cache:
            cache[name] = download_text(V2FLY_RAW + name)
        for line in cache[name].splitlines():
            parsed = _split_v2fly(line)
            if parsed is None:
                continue
            kind, value, _attrs = parsed
            if kind == "include":
                if value in skip_includes:
                    continue
                walk(value)
                continue
            if kind == "regexp":
                for rule in portable_regexp(value):
                    if rule not in rules:
                        rules.append(rule)
                continue
            rule = _rule_from_v2fly(kind, value)
            if rule and rule not in rules:
                rules.append(rule)

    walk(category)
    return rules, files


def _suffix_owned(host: str, denied: set[str]) -> bool:
    labels = host.lower().lstrip("*.").split(".")
    for index in range(len(labels) - 1):
        if ".".join(labels[index:]) in denied:
            return False
    return True


def _host_rule(token: str) -> str | None:
    token = token.strip().rstrip("/")
    token = re.sub(r"^[a-z][a-z0-9+.-]*://", "", token, flags=re.I)
    token = token.split("/")[0].strip(".")
    if token.startswith("*."):
        value = token[2:]
        if not value or not _suffix_owned(value, set()):
            return None
        return f"DOMAIN-SUFFIX,{value}"
    if "." not in token or " " in token:
        return None
    if not re.fullmatch(r"[A-Za-z0-9._-]+", token):
        return None
    return f"DOMAIN,{token}"


def openai_rules(html: str) -> tuple[list[str], str]:
    if "domains to allowlist" not in html.lower() and "oaistatic.com" not in html:
        raise RuntimeError("OpenAI help page did not contain the domain allowlist")
    raw_hosts = re.findall(r"<li><p>(.*?)</p></li>", html)
    if not raw_hosts:
        raw_hosts = re.findall(r"<li>(.*?)</li>", html)
    hosts = [re.sub(r"<[^>]+>", "", host).strip() for host in raw_hosts]
    hosts = [host for host in hosts if host.startswith("*.") or "." in host]
    if not any("openai.com" in host for host in hosts):
        raise RuntimeError("OpenAI allowlist parse missed openai.com")
    rules: list[str] = []
    for host in hosts:
        rule = _host_rule(host)
        if rule is None:
            continue
        value = rule.split(",", 1)[1]
        if not _suffix_owned(value, OPENAI_THIRD_PARTIES):
            continue
        if any(marker in value for marker in ("datadog", "sentry", "stripe", "intercom", "sendgrid", "workos", "imgix")):
            continue
        if rule not in rules:
            rules.append(rule)
    # Wildcards already cover the exact hosts listed under the same suffix.
    covered: list[str] = []
    suffixes = {rule.split(",", 1)[1] for rule in rules if rule.startswith("DOMAIN-SUFFIX,")}
    for rule in rules:
        if rule.startswith("DOMAIN,"):
            host = rule.split(",", 1)[1]
            if any(host == suffix or host.endswith("." + suffix) for suffix in suffixes):
                continue
        covered.append(rule)
    note = html_updated_phrase(html)
    return covered, note


def html_updated_phrase(html: str) -> str:
    matched = re.search(r"Updated:\s*([^<]{1,40})", html)
    return matched.group(1).strip() if matched else ""


def claude_official_rules(page: str) -> list[str]:
    if "api.anthropic.com" not in page or "claude.ai" not in page:
        raise RuntimeError("Claude network page did not contain the expected hosts")
    tokens = re.findall(
        r"`(\*\.?[A-Za-z0-9.*-]+\.[A-Za-z0-9.-]+|[A-Za-z0-9.-]+\.[A-Za-z0-9.-]+)`",
        page,
    )
    rules: list[str] = []
    for token in tokens:
        rule = _host_rule(token)
        if rule is None:
            continue
        value = rule.split(",", 1)[1]
        if not _suffix_owned(value, CLAUDE_THIRD_PARTIES):
            continue
        vendor = any(
            part in value
            for part in ("anthropic.com", "claude.ai", "claude.com", "claudeusercontent.com", "claudemcpcontent.com")
        )
        if not vendor:
            continue
        if rule not in rules:
            rules.append(rule)
    if not any(rule.endswith("anthropic.com") or "anthropic.com" in rule for rule in rules):
        raise RuntimeError("Claude official parse missed anthropic.com")
    return rules


def anthropic_rules(page: str) -> tuple[list[str], str, str]:
    official = claude_official_rules(page)
    v2fly_rules, _files = expand_v2fly("anthropic")
    kept: list[str] = []
    for rule in v2fly_rules:
        value = rule.split(",", 1)[1]
        if not _suffix_owned(value, CLAUDE_THIRD_PARTIES):
            continue
        if rule not in kept:
            kept.append(rule)
    for rule in official:
        if rule not in kept:
            kept.append(rule)
    commit = github_commit_time(V2FLY_REPO, "data/anthropic")
    return kept, commit, "v2fly data/anthropic plus Anthropic-owned hosts from the Claude Code network page"


def apple_rules(html: str) -> tuple[list[str], str]:
    if "albert.apple.com" not in html or "17.0.0.0/8" not in html:
        raise RuntimeError("Apple support page did not contain the enterprise host list")
    published = ""
    matched = re.search(r"Published Date:\s*([A-Za-z]+\s+\d{1,2},\s+\d{4})", html)
    if matched:
        published = datetime.strptime(matched.group(1), "%B %d, %Y").strftime("%Y-%m-%d")
    paragraphs = re.findall(r'<p class="gb-paragraph">(.*?)</p>', html, flags=re.S)
    rules: list[str] = []
    for paragraph in paragraphs:
        text = re.sub(r"<[^>]+>", "", paragraph)
        text = text.replace("&amp;", "&").strip()
        if not text or " " in text:
            continue
        if not re.fullmatch(r"(?:\*\.)?[A-Za-z0-9._*-]+", text):
            continue
        if "." not in text and not text.startswith("*"):
            continue
        rule = _host_rule(text)
        if rule and rule not in rules:
            rules.append(rule)
    for cidr in ("17.0.0.0/8", "2403:300::/32", "2620:149::/32", "2a01:b740::/32"):
        if cidr not in html:
            raise RuntimeError(f"Apple page no longer lists {cidr}")
        kind = "IP-CIDR6" if ":" in cidr else "IP-CIDR"
        rules.append(f"{kind},{cidr},no-resolve")
    if len(rules) < 50:
        raise RuntimeError(f"Apple host parse looks short ({len(rules)})")
    return rules, published or "2026-08-07"


def telegram_rules() -> tuple[list[str], str, str]:
    domain_rules, _files = expand_v2fly("telegram")
    request = urllib.request.Request(
        "https://core.telegram.org/resources/cidr.txt",
        headers={"User-Agent": UA},
    )
    with urllib.request.urlopen(request, timeout=60) as response:
        cidr_text = response.read().decode("utf-8", errors="replace")
        modified = response.headers.get("Last-Modified", "")
    cidrs = [line.strip() for line in cidr_text.splitlines() if line.strip() and not line.startswith("#")]
    if len(cidrs) < 5:
        raise RuntimeError("Telegram CIDR list looks empty")
    rules = list(domain_rules)
    for cidr in cidrs:
        kind = "IP-CIDR6" if ":" in cidr else "IP-CIDR"
        rule = f"{kind},{cidr},no-resolve"
        if rule not in rules:
            rules.append(rule)
    commit = github_commit_time(V2FLY_REPO, "data/telegram")
    note = f"Domains from v2fly data/telegram ({commit}). IP prefixes from https://core.telegram.org/resources/cidr.txt Last-Modified {modified}."
    return rules, commit, note


def ipverse_prefix_rules(
    asns: list[int], label: str
) -> tuple[list[str], str | None, list[str]]:
    """Aggregated prefixes from ipverse/as-ip-blocks (CC0-1.0).

    The label must appear in the file header so a wrong ASN is not accepted.
    The newest IPv4 commit date is usable only if every date was verified.
    Server errors on the history endpoint are separate from payload errors.
    """
    rules: list[str] = []
    for asn in asns:
        header = ""
        for family, kind in (("ipv4-aggregated.txt", "IP-CIDR"), ("ipv6-aggregated.txt", "IP-CIDR6")):
            url = f"https://raw.githubusercontent.com/ipverse/as-ip-blocks/master/as/{asn}/{family}"
            text = download_text(url)
            if family.startswith("ipv4"):
                header = "\n".join(line for line in text.splitlines() if line.startswith("#"))
                if label.lower() not in header.lower():
                    raise RuntimeError(f"AS{asn} ipverse file is not labeled {label}: {header!r}")
            for line in text.splitlines():
                cidr = line.strip()
                if not cidr or cidr.startswith("#"):
                    continue
                if not re.fullmatch(r"[0-9a-fA-F:.]+/\d+", cidr):
                    raise RuntimeError(f"bad prefix in AS{asn}: {cidr}")
                rule = f"{kind},{cidr},no-resolve"
                if rule not in rules:
                    rules.append(rule)
    if len(rules) < 10:
        raise RuntimeError(f"{label} IP set looks too small")
    dates: list[str] = []
    history_errors: list[str] = []
    for asn in asns:
        try:
            dates.append(github_commit_time("ipverse/as-ip-blocks", f"as/{asn}/ipv4-aggregated.txt"))
        except CommitHistoryUnavailable as exc:
            history_errors.append(str(exc))
    return rules, None if history_errors else max(dates), history_errors


def gemini_rules() -> tuple[list[str], str]:
    rules, _files = expand_v2fly("google-gemini")
    deepmind = github_commit_time(V2FLY_REPO, "data/google-deepmind")
    if not any("generativelanguage.googleapis.com" in rule or "gemini.google.com" in rule for rule in rules):
        raise RuntimeError("Gemini list missed the official API or app host")
    return rules, deepmind


def render_classical(comments: list[str], rules: list[str]) -> bytes:
    lines = [f"# {line}" if line else "#" for line in comments]
    lines.append(f"# TOTAL: {len(rules)}")
    lines.append("payload:")
    for rule in rules:
        escaped = rule.replace("\\", "\\\\").replace('"', '\\"')
        lines.append(f'  - "{escaped}"')
    lines.append("")
    return ("\n".join(lines)).encode("utf-8")


_DOMAIN_KINDS = {"DOMAIN", "DOMAIN-SUFFIX", "DOMAIN-KEYWORD"}


def domain_rule(rule: str) -> tuple[str, str] | None:
    """Return (kind, host) for a classical domain rule, without extra fields."""
    kind, sep, rest = rule.strip().partition(",")
    if sep != "," or kind not in _DOMAIN_KINDS:
        return None
    value = rest.split(",", 1)[0].strip().lower().rstrip(".")
    if not value or any(char in value for char in " \t/\\"):
        return None
    return kind, value


def covers_omitted_host(rule: str, host: str) -> bool:
    """True when a rule would send this host to the service group.

    Exact names and names under an omitted host are dropped. A DOMAIN-SUFFIX
    that is a parent of the omitted host is dropped too, so a later wildcard
    cannot put that host back. Single-label suffixes such as `com` are not
    treated as parents.
    """
    parsed = domain_rule(rule)
    if parsed is None:
        return False
    kind, value = parsed
    host = host.lower().rstrip(".")
    if value == host or value.endswith("." + host):
        return True
    if kind == "DOMAIN-SUFFIX" and "." in value and (host == value or host.endswith("." + value)):
        return True
    if kind == "DOMAIN-KEYWORD" and value == host:
        return True
    return False


def without_omitted_rules(rules: list[str], omit_rules: list) -> list[str]:
    if not omit_rules:
        return list(rules)
    hosts: list[str] = []
    for raw in omit_rules:
        parsed = domain_rule(str(raw))
        if parsed is None:
            raise RuntimeError(f"omit_rules entry must be DOMAIN, DOMAIN-SUFFIX, or DOMAIN-KEYWORD: {raw}")
        hosts.append(parsed[1])
    kept = [
        rule
        for rule in rules
        if not any(covers_omitted_host(rule, host) for host in hosts)
    ]
    for host in hosts:
        leftover = [rule for rule in kept if covers_omitted_host(rule, host)]
        if leftover:
            raise RuntimeError(f"omit_rules failed to drop {host}: {leftover[0]}")
    return kept


def build_rules(item: dict) -> tuple[list[str] | None, dict]:
    """Return classical rules, or None when the upstream file is stored as-is."""
    rules, meta = _build_rules_unfiltered(item)
    if rules is None:
        return None, meta
    omit_rules = list(item.get("omit_rules") or [])
    return without_omitted_rules(rules, omit_rules), meta


def _build_rules_unfiltered(item: dict) -> tuple[list[str] | None, dict]:
    acquire = item.get("acquire", "clash-yaml")
    if acquire == "clash-yaml":
        return None, {}
    if acquire == "official-openai":
        html = download_text(item["url"])
        rules, phrase = openai_rules(html)
        return rules, {
            "updated": item.get("verified", "2026-12-05"),
            "note": f"OpenAI Help Center said {phrase!r} when this list was verified. Third-party hosts on that page are not included.",
            "author": "OpenAI Help Center",
        }
    if acquire == "official-claude":
        page = download_text(item["url"])
        rules, updated, note = anthropic_rules(page)
        return rules, {"updated": updated, "note": note, "author": "Anthropic; v2fly/domain-list-community"}
    if acquire == "official-apple":
        html = download_text(item["url"])
        rules, updated = apple_rules(html)
        return rules, {
            "updated": updated,
            "note": "Hosts and the firewall IP ranges from Apple Support 101555. Not the 2023 RuleGo list.",
            "author": "Apple Support",
        }
    if acquire == "telegram":
        rules, updated, note = telegram_rules()
        return rules, {"updated": updated, "note": note, "author": "Telegram; v2fly/domain-list-community"}
    if acquire == "v2fly-gemini":
        rules, updated = gemini_rules()
        return rules, {
            "updated": updated,
            "note": "v2fly google-gemini includes google-deepmind. The Workspace firewall page mixes shared Google hosts and is not used.",
            "author": "v2fly/domain-list-community",
        }
    if acquire == "v2fly":
        skip = set(item.get("v2fly_omit_includes") or [])
        rules, files = expand_v2fly(item["v2fly_category"], skip_includes=skip)
        subtract = item.get("v2fly_subtract")
        if subtract:
            other, _other_files = expand_v2fly(subtract)
            drop = set(other)
            rules = [rule for rule in rules if rule not in drop]
        updated = github_commit_time(V2FLY_REPO, f"data/{item['v2fly_category']}")
        note = "Included files: " + ", ".join(files) + ". Regexp lines are rewritten to DOMAIN, DOMAIN-SUFFIX, or DOMAIN-KEYWORD."
        asns = item.get("ipverse_asns") or []
        history_errors: list[str] = []
        if asns:
            ip_rules, ip_updated, history_errors = ipverse_prefix_rules(
                [int(asn) for asn in asns],
                str(item.get("ipverse_label") or "netflix"),
            )
            for rule in ip_rules:
                if rule not in rules:
                    rules.append(rule)
            if ip_updated is not None and ip_updated > updated:
                updated = ip_updated
            label = str(item.get("ipverse_label") or "netflix")
            note += (
                f" IP prefixes are the aggregated announcements of {label} AS"
                + ", ".join(str(asn) for asn in asns)
                + " from ipverse/as-ip-blocks (CC0-1.0)"
                + (f", newest ipv4 file date {ip_updated}." if ip_updated is not None else ".")
            )
        return rules, {
            "updated": updated if not history_errors else None,
            "history_errors": history_errors,
            "note": note,
            "author": "v2fly/domain-list-community" + ("; ipverse/as-ip-blocks" if asns else ""),
        }
    raise RuntimeError(f"unknown acquire mode {acquire}")
