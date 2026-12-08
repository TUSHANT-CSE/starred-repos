#!/usr/bin/env python3
"""Render README.md from a JSONL stream of starred repositories."""

import json
import re
import sys
from datetime import datetime, timezone

OWNER = "TUSHANT-CSE"
EXCLUDED = {"tushant-cse/payproof", "tushant-cse/tushant-cse"}
OTHER = "Other / No language"
REFRESH_RE = re.compile(r"^\*\*Last refreshed:\*\* .*$", re.MULTILINE)


def load(path):
    repos = []
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            item = json.loads(line)
            if isinstance(item, list):
                item = dict(
                    zip(
                        (
                            "full_name",
                            "description",
                            "language",
                            "stargazers_count",
                            "pushed_at",
                            "updated_at",
                            "archived",
                            "private",
                            "fork",
                            "html_url",
                        ),
                        item,
                    )
                )
            repos.append(item)
    return repos


def cell(text, limit=180):
    text = " ".join((text or "").split()) or "_No description_"
    if len(text) > limit:
        text = text[: limit - 1].rstrip() + "…"
    return text.replace("|", "\\|")


def date_of(repo):
    stamp = repo.get("pushed_at") or repo.get("updated_at") or ""
    return stamp[:10] if stamp else "—"


def build(repos, now):
    kept = []
    for repo in repos:
        name = (repo.get("full_name") or "").strip()
        if not name or name.lower() in EXCLUDED:
            continue
        if repo.get("private") or repo.get("archived"):
            continue
        kept.append(repo)

    kept.sort(key=lambda r: (r.get("full_name") or "").lower())
    groups = {}
    for repo in kept:
        lang = repo.get("language") or OTHER
        groups.setdefault(lang, []).append(repo)
    for items in groups.values():
        items.sort(key=lambda r: (date_of(r), (r.get("stargazers_count") or 0)), reverse=True)

    order = sorted(
        groups,
        key=lambda lang: (lang == OTHER, -len(groups[lang]), lang.lower()),
    )

    total = len(kept)
    when = now.strftime("%Y-%m-%d %H:%M UTC")
    out = [
        "# Starred Repositories",
        "",
        f"A browsable list of the repositories [@{OWNER}](https://github.com/{OWNER}) has starred.",
        "",
        f"**Last refreshed:** {when} · **{total} repositories**",
        "",
        "<sub>Grouped by primary language, newest activity first within each group. "
        "Rebuild with `python3 scripts/generate_readme.py stars.jsonl README.md`.</sub>",
        "",
    ]
    if not total:
        out += ["_No starred repositories to show._", ""]
        return "\n".join(out)

    for lang in order:
        items = groups[lang]
        out += [f"## {lang} ({len(items)})", ""]
        out.append("| Repository | Description | ★ | Last updated |")
        out.append("|:--|:--|--:|--:|")
        for repo in items:
            full = repo["full_name"]
            short = full.split("/", 1)[1]
            href = repo.get("html_url") or f"https://github.com/{full}"
            stars = repo.get("stargazers_count") or 0
            out.append(
                f"| [{short}]({href}) | {cell(repo.get('description'))} | {stars:,} | {date_of(repo)} |"
            )
        out += ["", "[Back to top](#starred-repositories)", ""]
    return "\n".join(out).rstrip() + "\n"


def main():
    if len(sys.argv) != 3:
        sys.exit("usage: generate_readme.py <stars.jsonl> <README.md>")
    src, dst = sys.argv[1], sys.argv[2]
    content = build(load(src), datetime.now(timezone.utc))

    try:
        with open(dst, encoding="utf-8") as fh:
            existing = fh.read()
    except FileNotFoundError:
        existing = ""

    if REFRESH_RE.sub("**Last refreshed:** _", existing) == REFRESH_RE.sub(
        "**Last refreshed:** _", content
    ):
        print("README unchanged; timestamp left as-is.")
        return

    with open(dst, "w", encoding="utf-8") as fh:
        fh.write(content)
    print(f"README updated: {sum(1 for ln in content.splitlines() if ln.startswith('| ['))} repos listed.")


if __name__ == "__main__":
    main()
