"""Refresh the public snapshot with an authenticated GitHub API session."""
from collections import Counter
from datetime import date, timedelta
from itertools import groupby
import json
import os
from pathlib import Path
from urllib.request import Request, urlopen

LOGIN = "Visagan2007"
USER = f"/users/{LOGIN}"
TOKEN = os.environ.get("GH_TOKEN") or os.environ["GITHUB_TOKEN"]
DEST = Path(__file__).resolve().parents[1] / "data/github.json"


def api(path, payload=None, *, authenticated=True):
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "profile-refresh"}
    if authenticated:
        headers["Authorization"] = f"Bearer {TOKEN}"
    body = json.dumps(payload).encode() if payload else None
    req = Request("https://api.github.com" + path, body, headers)
    with urlopen(req, timeout=45) as response:
        return json.load(response)


def graphql(fields):
    query = 'query($login:String!){user(login:$login){' + fields + '}}'
    result = api("/graphql", {"query": query, "variables": {"login": LOGIN}})
    if result.get("errors"):
        raise RuntimeError(result["errors"])
    return result["data"]["user"]


def repositories():
    page = 1
    while True:
        batch = api(f"{USER}/repos?type=owner&sort=full_name&per_page=100&page={page}")
        for repo in batch:
            if not repo["private"]:
                yield repo
        if len(batch) < 100:
            return
        page += 1


def calendar(created):
    info = graphql("""
      pinnedItems(first:6,types:REPOSITORY){nodes{...on Repository{nameWithOwner isPrivate}}}
      contributionsCollection{contributionCalendar{
        totalContributions weeks{contributionDays{date weekday contributionCount contributionLevel}}
      }}
    """)
    pinned = [r["nameWithOwner"] for r in info["pinnedItems"]["nodes"] if not r["isPrivate"]]
    year = info["contributionsCollection"]["contributionCalendar"]
    days = [d for w in year["weeks"] for d in w["contributionDays"]]
    counts = {date.fromisoformat(d["date"]): d["contributionCount"] for d in days}
    # Walk back to account creation so a streak can cross the annual boundary.
    end = min(counts) - timedelta(days=1)
    while end >= created:
        start = max(created, end - timedelta(days=363))
        older = graphql(f"""
          contributionsCollection(from:"{start}T00:00:00Z",to:"{end}T23:59:59Z"){{
            contributionCalendar{{weeks{{contributionDays{{date contributionCount}}}}}}
          }}
        """)
        for week in older["contributionsCollection"]["contributionCalendar"]["weeks"]:
            for d in week["contributionDays"]:
                counts[date.fromisoformat(d["date"])] = d["contributionCount"]
        end = start - timedelta(days=1)
    series = [counts[d] for d in sorted(counts)]
    runs = [len(list(run)) for active, run in groupby(series, bool) if active]
    # Allow today to be in progress.
    current = runs[-1] if runs and any(series[-2:]) else 0
    return pinned, year, {"current": current, "longest": max(runs, default=0)}


def main():
    user = api(USER)
    profile = {key: user[key] for key in (
        "login", "name", "bio", "location", "company", "blog", "followers",
        "following", "public_repos", "created_at", "html_url")}
    # Owner authentication can expose a non-public address. Check the visitor view.
    profile["email"] = api(USER, authenticated=False).get("email")
    profile["social_accounts"] = api(USER + "/social_accounts")
    profile["created_year"] = int(user["created_at"][:4])
    pinned, year, streak = calendar(date.fromisoformat(user["created_at"][:10]))
    public = list(repositories())
    if len(public) != profile["public_repos"]:
        raise ValueError("Incomplete repository list")
    repos = []
    totals = Counter()
    for r in public:
        if r["fork"]:
            continue
        repo = {k: r[k] for k in (
            "name", "description", "language", "stargazers_count", "forks_count",
            "topics", "homepage", "html_url", "pushed_at")}
        repo["languages"] = api(f"/repos/{LOGIN}/{r['name']}/languages")
        totals.update(repo["languages"])
        repos.append(repo)
    languages = [{"name": name, "bytes": size, "percent": round(size * 100 / totals.total(), 2)}
                 for name, size in totals.most_common(6)]
    events = sorted(api(USER + "/events/public?per_page=100"),
                    key=lambda e: e["created_at"], reverse=True)
    activity = [{"type": e["type"], "id": e["id"], "repo": e["repo"]["name"],
                 "created_at": e["created_at"], "action": e["payload"].get("action")}
                for e in events if e["public"] and e["type"] not in ("WatchEvent", "MemberEvent")]
    data = dict(profile=profile, repositories=repos, pinned=pinned, languages=languages,
                stars=sum(r["stargazers_count"] for r in repos), streak_days=streak,
                recent_activity=activity[:5], contributionCalendar=year)
    DEST.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
