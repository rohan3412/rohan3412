"""Write the "Lately" list and a habits line into README.md, as plain text.

Reads public GitHub events (the last 90 days the API keeps) and replaces whatever sits between
<!--lately:start--> and <!--lately:end-->. Uses GITHUB_TOKEN if set; works without one locally.

Run: python tools/activity.py [README.md]
"""

import json
import os
import re
import sys
import urllib.request
from collections import Counter
from datetime import datetime, timedelta, timezone

USER = "rohan3412"
TZ = timezone(timedelta(hours=5, minutes=30))  # IST
MAX_LINES = 5
START, END = "<!--lately:start-->", "<!--lately:end-->"


def get(url):
    req = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json", "User-Agent": "profile-readme"})
    if os.environ.get("GITHUB_TOKEN"):
        req.add_header("Authorization", f"Bearer {os.environ['GITHUB_TOKEN']}")
    with urllib.request.urlopen(req) as r:
        return json.load(r)


def events():
    out = []
    for page in (1, 2, 3):
        batch = get(f"https://api.github.com/users/{USER}/events/public?per_page=100&page={page}")
        out += batch
        if len(batch) < 100:
            break
    return out


def where(repo):
    owner, name = repo.split("/")
    return name if owner.lower() == name.lower() else repo


def lately(evts):
    lines, seen = [], set()
    for e in evts:
        p, t, repo = e["payload"], e["type"], e["repo"]["name"]
        if t == "PullRequestEvent" and p["action"] in ("opened", "merged"):
            # PR payloads in the events API carry only number and API url
            pr = p["pull_request"]
            url, verb = f"https://github.com/{repo}/pull/{pr['number']}", p["action"]
            title = None
        elif t == "IssuesEvent" and p["action"] == "opened":
            url, verb, title = p["issue"]["html_url"], "opened", p["issue"]["title"]
        elif t == "IssueCommentEvent":
            url, verb, title = p["issue"]["html_url"], "commented on", p["issue"]["title"]
        else:
            continue
        if url in seen:
            continue
        seen.add(url)
        if title is None:
            title = get(pr["url"])["title"]
        # drop "[FIX] ", "fix(niivue): " style prefixes and a trailing "(#123)"
        title = re.sub(r"^(\[[A-Za-z]+\]\s*|[a-z]+(\([\w-]+\))?:\s*)", "", title)
        title = re.sub(r"\s*\(#\d+\)$", "", title).replace("[", "(").replace("]", ")")
        lines.append(f"- {verb} [{title}]({url}) in {where(repo)}")
        if len(lines) == MAX_LINES:
            break
    return lines


def habits(evts):
    times = [datetime.fromisoformat(e["created_at"].replace("Z", "+00:00")).astimezone(TZ) for e in evts]
    if len(times) < 10:
        return None
    hour = Counter(t.hour for t in times).most_common(1)[0][0]
    day = Counter(t.strftime("%A") for t in times).most_common(1)[0][0]
    clock = {0: "midnight", 12: "noon"}.get(hour, f"{hour % 12} {'am' if hour < 12 else 'pm'}")
    return f"Usually around {clock}, mostly on {day}s."


def render():
    evts = events()
    parts = lately(evts)
    line = habits(evts)
    if line:
        parts += ["", f"<sub>{line}</sub>"]
    return "\n".join(parts)


def main(path="README.md"):
    text = open(path, encoding="utf-8").read()
    new = re.sub(f"{START}.*?{END}", lambda _: f"{START}\n{render()}\n{END}", text, flags=re.S)
    if new != text:
        open(path, "w", encoding="utf-8").write(new)


if __name__ == "__main__":
    main(*sys.argv[1:])
