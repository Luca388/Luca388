"""Refresh merged public contributions; preserve the rest of the profile README."""

import json
import os
from pathlib import Path
import re
import urllib.parse
import urllib.request


ROOT = Path(__file__).resolve().parents[1]
START = "<!-- CONTRIBUTIONS:START -->"
END = "<!-- CONTRIBUTIONS:END -->"


def fetch_contributions():
    query = urllib.parse.urlencode({
        "q": "author:Luca388 is:pr is:merged is:public -user:Luca388",
        "sort": "updated",
        "order": "desc",
        "per_page": 8,
    })
    headers = {
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "Luca388-profile-readme",
    }
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    request = urllib.request.Request(
        f"https://api.github.com/search/issues?{query}", headers=headers
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        data = json.load(response)
    if data.get("incomplete_results"):
        raise RuntimeError("GitHub returned incomplete results; keeping README unchanged")
    return data["items"]


def cell(text):
    text = " ".join(text.split())
    return re.sub(r"([\\`*_{}\[\]()<>|])", r"\\\1", text)


def render(items):
    rows = ["| 저장소 | 기여 |", "| --- | --- |"]
    for item in items:
        url = item["html_url"]
        match = re.fullmatch(r"https://github.com/([^/]+/[^/]+)/pull/(\d+)", url)
        if not match:
            raise ValueError("Unexpected pull request URL")
        repo, number = match.groups()
        rows.append(
            f"| [{cell(repo)}](https://github.com/{repo}) "
            f"| [{cell(item['title'])} (#{number})]({url}) |"
        )
    if not items:
        return "아직 병합된 공개 PR이 없습니다."
    return "\n".join(rows)


def replace_section(readme, body):
    if readme.count(START) != 1 or readme.count(END) != 1:
        raise ValueError("Expected exactly one pair of contribution markers")
    before, remaining = readme.split(START)
    _, after = remaining.split(END)
    return f"{before}{START}\n{body}\n{END}{after}"


def main():
    path = ROOT / "README.md"
    original = path.read_text(encoding="utf-8")
    updated = replace_section(original, render(fetch_contributions()))
    if updated != original:
        path.write_text(updated, encoding="utf-8")
        print("Updated contributions")
    else:
        print("No changes")


if __name__ == "__main__":
    main()
