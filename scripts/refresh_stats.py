"""Generate local SVG cards from GitHub's documented public REST endpoints.

No runtime dependencies beyond Python 3.10+. No private repository metrics.
"""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime, timedelta, timezone
from html import escape
import json
import os
from pathlib import Path
import re
from typing import Callable
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen
import xml.etree.ElementTree as ET

API = "https://api.github.com"
SVG_NS = "{http://www.w3.org/2000/svg}"
PALETTE = ["#65e6df", "#a5a9ff", "#f3bb70", "#80b7ff", "#ee92c6", "#9daec6"]
W, H = 520, 310


def get_json(path: str, token: str = ""):
    """Request GitHub API only; never include auth in URLs or logs."""
    if not path.startswith("/") or path.startswith("//"):
        raise ValueError("Expected a GitHub API path")
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "public-profile-stats",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"

    def request(h):
        with urlopen(Request(API + path, headers=h), timeout=25) as response:
            return json.load(response)

    try:
        return request(headers)
    except HTTPError as exc:
        # A repository-scoped integration can lack access to a public endpoint.
        # Retry anonymously only for authentication/permission errors, not for
        # rate limits, secondary throttling, or server outages.
        message = exc.read(2048).decode("utf-8", "replace").lower()
        blocked = ("rate limit" in message or "abuse" in message
                   or exc.headers.get("X-RateLimit-Remaining") == "0"
                   or exc.headers.get("Retry-After"))
        if token and exc.code in (401, 403) and not blocked:
            public_headers = {k: v for k, v in headers.items() if k != "Authorization"}
            print(f"GitHub API HTTP {exc.code}; retrying this public request without credentials.")
            return request(public_headers)
        raise RuntimeError(f"GitHub API HTTP {exc.code} for {path}") from None
    except URLError as exc:
        raise RuntimeError(f"GitHub API connection failed: {exc.reason}") from None


def get_public_profile(username: str, fetch: Callable):
    if not re.fullmatch(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,37}[A-Za-z0-9])?", username):
        raise ValueError("Invalid GitHub username")
    user_path = f"/users/{quote(username)}"
    profile = fetch(user_path)
    if not isinstance(profile, dict) or profile.get("login", "").casefold() != username.casefold():
        raise ValueError("GitHub returned an unexpected account")
    if type(profile.get("followers")) is not int or profile["followers"] < 0:
        raise ValueError("Missing or invalid public followers count")
    repos = []
    page = 1
    while True:
        batch = fetch(f"{user_path}/repos?type=owner&per_page=100&page={page}&sort=full_name")
        if not isinstance(batch, list) or any(not isinstance(repo, dict) for repo in batch):
            raise ValueError("GitHub returned an unexpected repository payload")
        repos.extend(batch)
        if len(batch) < 100:
            break
        page += 1
        if page > 100:
            raise ValueError("Too many repository pages; refusing partial statistics")
    # Explicitly filter private repositories even when a token is present.
    public = [r for r in repos if r.get("private") is False
              and (r.get("owner") or {}).get("login", "").casefold() == username.casefold()]
    # Deduplicate across pages. Reject missing repository IDs instead of silently
    # treating distinct repositories as one.
    if any(type(r.get("id")) is not int for r in public):
        raise ValueError("Missing or invalid public repository ID")
    unique = list({r["id"]: r for r in public}.values())
    return profile, unique


def summarize(username: str, profile: dict, public: list[dict], as_of: datetime):
    projects = [r for r in public if r.get("fork") is False
                and r.get("name", "").casefold() != username.casefold()]
    for r in projects:
        for key in ("stargazers_count", "forks_count"):
            if type(r.get(key)) is not int or r[key] < 0:
                raise ValueError(f"Invalid {key} in public repository payload")
    recent = 0
    for repo in projects:
        pushed = repo.get("pushed_at")
        if pushed:
            timestamp = datetime.fromisoformat(pushed.replace("Z", "+00:00"))
            if as_of - timedelta(days=90) <= timestamp <= as_of:
                recent += 1
    stats = [
        ("Public repositories", len(public)),
        ("Original projects", len(projects)),
        ("Stars on projects", sum(r["stargazers_count"] for r in projects)),
        ("Forks of projects", sum(r["forks_count"] for r in projects)),
        ("Followers", profile["followers"]),
        ("Pushed in 90 days", recent),
    ]
    # Primary language is intentionally a repository-count measure, NOT bytes.
    language_counts = Counter(
        r["language"] for r in projects
        if isinstance(r.get("language"), str) and r["language"].strip()
    )
    return stats, language_counts


def start(title: str, description: str, subtitle: str) -> list[str]:
    return [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-labelledby="title desc">',
        f'<title id="title">{escape(title)}</title>',
        f'<desc id="desc">{escape(description)}</desc>',
        '<defs><linearGradient id="panel" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#101827"/><stop offset="1" stop-color="#18233b"/></linearGradient></defs>',
        f'<rect x="1" y="1" width="{W-2}" height="{H-2}" rx="17" fill="url(#panel)" stroke="#354664"/>',
        '<rect x="24" y="25" width="4" height="24" rx="2" fill="#65e6df"/>',
        '<g font-family="Segoe UI, Arial, sans-serif">',
        label(38, 44, title, 21, "#f1f5ff", bold=True),
        label(24, 67, subtitle, 12, "#b8c7e1"),
        '<path d="M24 80H496" stroke="#354664"/>',
    ]


def label(x, y, value, size=14, fill="#b8c7e1", bold=False, anchor="start"):
    weight = ' font-weight="700"' if bold else ""
    return (f'<text x="{x}" y="{y}" font-size="{size}" '
            f'fill="{fill}" text-anchor="{anchor}"'
            f'{weight}>{escape(str(value))}</text>')


def finish(elements: list[str]) -> str:
    return "\n".join([*elements, "</g>", "</svg>", ""])


def compact(n: int) -> str:
    for unit, divisor in (("B", 10**9), ("M", 10**6), ("K", 10**3)):
        if n >= divisor:
            return f"{n / divisor:.1f}".rstrip("0").rstrip(".") + unit
    return str(n)


def render_stats(stats) -> str:
    e = start("GitHub overview", "; ".join(f"{name}: {value}" for name, value in stats),
              "Public repositories • owned projects • visibility-safe")
    for i, (name, value) in enumerate(stats):
        x = 24 + (i % 2) * 244
        y = 92 + (i // 2) * 64
        e.append(f'<rect x="{x}" y="{y}" width="228" height="57" rx="8" fill="#0e192b" stroke="#2b3a55"/>')
        e.append(label(x+13, y+24, name, 13))
        e.append(label(x+13, y+46, compact(value), 21, "#65e6df" if i == 1 else "#f1f5ff", True))
    e.append(label(24, 298, "Original projects exclude forks and this profile repository.", 12))
    return finish(e)


def render_languages(counts: Counter) -> str:
    ranked = sorted(counts.items(), key=lambda pair: (-pair[1], pair[0].casefold()))
    total = sum(counts.values())
    rows = ranked[:5] + [("Other", sum(n for _, n in ranked[5:]))] if len(ranked) > 6 else ranked
    desc = "; ".join(f"{name}: {n} repositories" for name, n in ranked) or "No public original repositories with a primary language."
    e = start("Repository languages", desc, "Primary language by public project count")
    if not rows:
        e.append(label(24, 142, "No public projects with a detected language yet.", 15, "#f1f5ff"))
    for i, (name, n) in enumerate(rows):
        y = 103 + i*31
        color = PALETTE[i]
        short = name if len(name) <= 21 else name[:20] + "…"
        e.append(label(24, y, short, 13, "#f1f5ff", True))
        e.append(label(496, y, f"{n}  •  {n/total:.0%}", 12, "#c6d2e9", anchor="end"))
        e.append(f'<rect x="24" y="{y+6}" width="472" height="5" rx="2.5" fill="#2b3a55"/>')
        e.append(f'<rect x="24" y="{y+6}" width="{472*n/total:.2f}" height="5" rx="2.5" fill="{color}"/>')
    e.append(label(24, 298, "Repository count, not code volume or proficiency.", 12))
    return finish(e)


def render_pending(title, subtitle) -> str:
    e = start(title, "Awaiting the first successful statistics refresh.", subtitle)
    e.append(label(24, 140, "Awaiting first successful refresh", 18, "#65e6df", bold=True))
    e.append(label(24, 168, "GitHub Actions will generate real public data.", 14))
    e.append(label(24, 298, "No sample or invented statistics.", 12))
    return finish(e)


def write_cards(directory: Path, stats: str, languages: str):
    # Parse both cards before altering existing output files.
    cards = {"stats.svg": stats, "languages.svg": languages}
    for card in cards.values():
        if ET.fromstring(card).tag != SVG_NS + "svg":
            raise ValueError("Invalid generated SVG")
    directory.mkdir(parents=True, exist_ok=True)
    for name, body in cards.items():
        temp = directory / f".{name}.tmp"
        temp.write_text(body, encoding="utf-8")
        temp.replace(directory / name)


def refresh(username: str, directory: Path, fetch: Callable, as_of: datetime):
    profile, public = get_public_profile(username, fetch)
    stats, counts = summarize(username, profile, public, as_of)
    write_cards(directory, render_stats(stats), render_languages(counts))
    print(f"Generated two SVG cards from {len(public)} public repositories for @{username}.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--username", default=os.environ.get("GITHUB_REPOSITORY_OWNER", "AkashDev04"))
    parser.add_argument("--output", type=Path, default=Path("assets"))
    args = parser.parse_args()
    token = os.environ.get("GITHUB_TOKEN", "")
    try:
        refresh(args.username, args.output, lambda path: get_json(path, token),
                datetime.now(timezone.utc))
    except (ValueError, RuntimeError, HTTPError, URLError, OSError) as exc:
        parser.exit(1, f"Statistics refresh failed: {exc}\n")


if __name__ == "__main__":
    main()
