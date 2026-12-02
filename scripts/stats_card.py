"""Luca388 프로필용 GitHub 통계 카드를 직접 만든다.

외부 카드 서비스 없이 GitHub 공개 REST API만 사용한다.
GitHub Actions에서 GITHUB_TOKEN으로 실행되며, 결과는 profile/stats.svg에 저장된다.

로컬 미리보기: python3 scripts/stats_card.py --sample
"""

import json
import math
import os
import sys
import urllib.request
from datetime import datetime, timedelta, timezone
from html import escape

USER = os.environ.get("GH_USER", "Luca388")
OUT = os.environ.get("OUT", "profile/stats.svg")
API = "https://api.github.com"


def get(path):
    req = urllib.request.Request(API + path)
    req.add_header("Accept", "application/vnd.github+json")
    req.add_header("User-Agent", f"{USER}-stats-card")
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def count(query):
    return get(f"/search/issues?q={query}&per_page=1")["total_count"]


def collect():
    user = get(f"/users/{USER}")

    stars, page = 0, 1
    while True:
        repos = get(f"/users/{USER}/repos?per_page=100&page={page}&type=owner")
        stars += sum(r["stargazers_count"] for r in repos if not r["fork"])
        if len(repos) < 100:
            break
        page += 1

    commits = get(f"/search/commits?q=author:{USER}&per_page=1")["total_count"]
    since = (datetime.now(timezone.utc) - timedelta(days=365)).strftime("%Y-%m-%d")
    commits_year = get(f"/search/commits?q=author:{USER}+author-date:>={since}&per_page=1")["total_count"]
    reviews = count(f"type:pr+reviewed-by:{USER}+-author:{USER}")
    prs = count(f"author:{USER}+type:pr")
    merged = count(f"author:{USER}+type:pr+is:merged")
    issues = count(f"author:{USER}+type:issue")

    # 다른 사람 저장소 중 PR이 병합된 곳
    external = set()
    page = 1
    while page <= 5:
        res = get(f"/search/issues?q=author:{USER}+type:pr+is:merged+-user:{USER}&per_page=100&page={page}")
        for it in res["items"]:
            external.add(it["repository_url"].split("/repos/")[1])
        if len(res["items"]) < 100:
            break
        page += 1

    return {
        "name": user.get("name") or USER,
        "stars": stars,
        "commits": commits,
        "commits_year": commits_year,
        "reviews": reviews,
        "prs": prs,
        "merged": merged,
        "issues": issues,
        "contributed": len(external),
        "followers": user["followers"],
    }


def calculate_rank(d):
    """github-readme-stats의 calculateRank와 같은 계산 (기본 설정: 최근 1년 커밋 기준)."""
    def exp_cdf(x):
        return 1 - 2 ** -x

    def log_normal_cdf(x):
        return x / (1 + x)

    parts = [
        (2, exp_cdf(d["commits_year"] / 250)),
        (3, exp_cdf(d["prs"] / 50)),
        (1, exp_cdf(d["issues"] / 25)),
        (1, exp_cdf(d["reviews"] / 2)),
        (4, log_normal_cdf(d["stars"] / 50)),
        (1, log_normal_cdf(d["followers"] / 10)),
    ]
    rank = 1 - sum(w * v for w, v in parts) / sum(w for w, _ in parts)
    thresholds = [1, 12.5, 25, 37.5, 50, 62.5, 75, 87.5, 100]
    levels = ["S", "A+", "A", "A-", "B+", "B", "B-", "C+", "C"]
    level = next(l for t, l in zip(thresholds, levels) if rank * 100 <= t)
    return level, rank * 100


def fmt(n):
    return f"{n / 1000:.1f}k" if n >= 1000 else str(n)


# 아이콘: 16x16 Octicons 경로 (MIT)
ICONS = {
    "star": "M8 .25a.75.75 0 0 1 .673.418l1.882 3.815 4.21.612a.75.75 0 0 1 .416 1.279l-3.046 2.97.719 4.192a.751.751 0 0 1-1.088.791L8 12.347l-3.766 1.98a.75.75 0 0 1-1.088-.79l.72-4.194L.818 6.374a.75.75 0 0 1 .416-1.28l4.21-.611L7.327.668A.75.75 0 0 1 8 .25Z",
    "commit": "M11.93 8.5a4.002 4.002 0 0 1-7.86 0H.75a.75.75 0 0 1 0-1.5h3.32a4.002 4.002 0 0 1 7.86 0h3.32a.75.75 0 0 1 0 1.5Zm-1.43-.75a2.5 2.5 0 1 0-5 0 2.5 2.5 0 0 0 5 0Z",
    "pr": "M1.5 3.25a2.25 2.25 0 1 1 3 2.122v5.256a2.251 2.251 0 1 1-1.5 0V5.372A2.25 2.25 0 0 1 1.5 3.25Zm5.677-.177L9.573.677A.25.25 0 0 1 10 .854V2.5h1A2.5 2.5 0 0 1 13.5 5v5.628a2.251 2.251 0 1 1-1.5 0V5a1 1 0 0 0-1-1h-1v1.646a.25.25 0 0 1-.427.177L7.177 3.427a.25.25 0 0 1 0-.354ZM3.75 2.5a.75.75 0 1 0 0 1.5.75.75 0 0 0 0-1.5Zm0 9.5a.75.75 0 1 0 0 1.5.75.75 0 0 0 0-1.5Zm8.25.75a.75.75 0 1 0 1.5 0 .75.75 0 0 0-1.5 0Z",
    "merged": "M5.45 5.154A4.25 4.25 0 0 0 9.25 7.5h1.378a2.251 2.251 0 1 1 0 1.5H9.25A5.734 5.734 0 0 1 5 7.123v3.505a2.25 2.25 0 1 1-1.5 0V5.372a2.25 2.25 0 1 1 1.95-.218ZM4.25 13.5a.75.75 0 1 0 0-1.5.75.75 0 0 0 0 1.5Zm8.5-4.5a.75.75 0 1 0 0-1.5.75.75 0 0 0 0 1.5ZM5 3.25a.75.75 0 1 0 0 .005V3.25Z",
    "issue": "M8 9.5a1.5 1.5 0 1 0 0-3 1.5 1.5 0 0 0 0 3Z M8 0a8 8 0 1 1 0 16A8 8 0 0 1 8 0ZM1.5 8a6.5 6.5 0 1 0 13 0 6.5 6.5 0 0 0-13 0Z",
    "repo": "M2 2.5A2.5 2.5 0 0 1 4.5 0h8.75a.75.75 0 0 1 .75.75v12.5a.75.75 0 0 1-.75.75h-2.5a.75.75 0 0 1 0-1.5h1.75v-2h-8a1 1 0 0 0-.714 1.7.75.75 0 1 1-1.072 1.05A2.495 2.495 0 0 1 2 11.5Zm10.5-1h-8a1 1 0 0 0-1 1v6.708A2.486 2.486 0 0 1 4.5 9h8ZM5 12.25a.25.25 0 0 1 .25-.25h3.5a.25.25 0 0 1 .25.25v3.25a.25.25 0 0 1-.4.2l-1.45-1.087a.249.249 0 0 0-.3 0L5.4 15.7a.25.25 0 0 1-.4-.2Z",
    "people": "M2 5.5a3.5 3.5 0 1 1 5.898 2.549 5.508 5.508 0 0 1 3.034 4.084.75.75 0 1 1-1.482.235 4 4 0 0 0-7.9 0 .75.75 0 0 1-1.482-.236A5.507 5.507 0 0 1 3.102 8.05 3.493 3.493 0 0 1 2 5.5ZM11 4a3.001 3.001 0 0 1 2.22 5.018 5.01 5.01 0 0 1 2.56 3.012.749.749 0 0 1-.885.954.752.752 0 0 1-.549-.514 3.507 3.507 0 0 0-2.522-2.372.75.75 0 0 1-.574-.73v-.352a.75.75 0 0 1 .416-.672A1.5 1.5 0 0 0 11 5.5.75.75 0 0 1 11 4Zm-5.5-.5a2 2 0 1 0-.001 3.999A2 2 0 0 0 5.5 3.5Z",
}


def render(d):
    bg, border = "#141321", "#2b2a3d"
    title_c, text_c, value_c, icon_c, ring_bg = "#fe428e", "#a9fef7", "#ffffff", "#f8d847", "#2b2a3d"

    rows = [
        ("star", "Total Stars", d["stars"]),
        ("commit", "Total Commits", d["commits"]),
        ("pr", "Pull Requests", d["prs"]),
        ("merged", "Merged PRs", d["merged"]),
        ("issue", "Issues", d["issues"]),
        ("repo", "Contributed to", d["contributed"]),
        ("people", "Followers", d["followers"]),
    ]

    lines = []
    for i, (icon, label, value) in enumerate(rows):
        y = 62 + i * 24
        delay = 0.15 + i * 0.12
        lines.append(
            f'<g class="row" style="animation-delay:{delay:.2f}s" transform="translate(25,{y})">'
            f'<path transform="translate(0,-12)" fill="{icon_c}" d="{ICONS[icon]}"/>'
            f'<text x="26" y="0" class="label">{label}:</text>'
            f'<text x="200" y="0" class="value">{fmt(value)}</text></g>'
        )

    level, percentile = calculate_rank(d)
    rate = (100 - percentile) / 100
    r = 46
    circ = 2 * math.pi * r
    dash = circ * rate

    kst = datetime.now(timezone(timedelta(hours=9))).strftime("%Y.%m.%d")

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="495" height="240" viewBox="0 0 495 240" role="img" aria-label="{escape(d['name'])}'s GitHub Stats">
  <style>
    .title {{ font: 600 18px 'Segoe UI', Ubuntu, 'Helvetica Neue', sans-serif; fill: {title_c}; }}
    .label {{ font: 600 14px 'Segoe UI', Ubuntu, 'Helvetica Neue', sans-serif; fill: {text_c}; }}
    .value {{ font: 700 14px 'Segoe UI', Ubuntu, 'Helvetica Neue', sans-serif; fill: {value_c}; }}
    .rate {{ font: 800 30px 'Segoe UI', Ubuntu, 'Helvetica Neue', sans-serif; fill: {value_c}; }}
    .cap {{ font: 600 11px 'Segoe UI', Ubuntu, 'Helvetica Neue', sans-serif; fill: {text_c}; }}
    .foot {{ font: 400 10px 'Segoe UI', Ubuntu, 'Helvetica Neue', sans-serif; fill: #6b6a80; }}
    .row {{ opacity: 0; animation: fade .4s ease-in-out forwards; }}
    @keyframes fade {{ to {{ opacity: 1; }} }}
    .ring {{ animation: grow 1.2s ease-out forwards; stroke-dasharray: 0 {circ:.1f}; }}
    @keyframes grow {{ to {{ stroke-dasharray: {dash:.1f} {circ:.1f}; }} }}
  </style>
  <rect x="0.5" y="0.5" rx="6" width="494" height="239" fill="{bg}" stroke="{border}"/>
  <text x="25" y="35" class="title">{escape(d['name'])}'s GitHub Stats</text>
  {''.join(lines)}
  <g transform="translate(395,118)">
    <circle r="{r}" fill="none" stroke="{ring_bg}" stroke-width="7"/>
    <circle class="ring" r="{r}" fill="none" stroke="{title_c}" stroke-width="7" stroke-linecap="round" transform="rotate(-90)"/>
    <text y="10" text-anchor="middle" class="rate">{level}</text>
  </g>
  <text x="470" y="228" text-anchor="end" class="foot">updated {kst}</text>
</svg>
"""


def main():
    if "--sample" in sys.argv:
        data = {"name": "LUCA388", "stars": 12, "commits": 842, "prs": 21, "merged": 17, "commits_year": 300, "reviews": 0,
                "issues": 6, "contributed": 2, "followers": 9}
    else:
        try:
            data = collect()
        except Exception as e:  # API 실패 시 기존 카드를 그대로 둔다
            print(f"stats fetch failed: {e}", file=sys.stderr)
            return
    print(json.dumps(data, ensure_ascii=False))
    os.makedirs(os.path.dirname(OUT) or ".", exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(render(data))


if __name__ == "__main__":
    main()
