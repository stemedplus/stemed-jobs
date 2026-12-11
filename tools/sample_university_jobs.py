"""One-time: print every board job that came from a university or college feed, for review."""
import json, urllib.request
from collections import Counter
feeds = {f["name"] for f in json.load(open("config/feeds.json"))["feeds"] if f.get("employer")}
board = json.load(urllib.request.urlopen("https://stemedplus.github.io/stemed-jobs/board.json", timeout=60))
items = [i for i in board["items"] if i["src"] in feeds]
print(f"TOTAL {len(board['items'])} listed; {len(items)} from university/college feeds")
print("BYSRC " + json.dumps(Counter(i["src"] for i in items).most_common(), ensure_ascii=False))
for i in items:
    print("JOB " + json.dumps({k: i.get(k) for k in ("t", "org", "aud", "disc", "dl", "src", "url")} | {"sum": (i.get("sum") or "")[:220]}, ensure_ascii=False))
