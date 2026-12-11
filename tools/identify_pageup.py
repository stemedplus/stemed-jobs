"""One-time: name the employer behind each PageUp feed, from the most common institution names in its postings."""
import json, re, sys, time, urllib.request
from collections import Counter
UA = "STEMEd+ Jobs feed discovery (https://github.com/stemedplus/stemed-jobs)"
NAME = re.compile(r"\b((?:The )?(?:University of [A-Z][\w.&' -]{2,40}?|[A-Z][\w.&'-]+(?: [A-Z][\w.&'-]+){0,4} (?:University|College|Institute of Technology|Community College)))(?=[\s,.;:)'’]|$)")
for n in open("tools/candidates.txt").read().split():
    url = f"https://careers.pageuppeople.com/{n}/cw/en-us/rss"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        xml = urllib.request.urlopen(req, timeout=40).read(1_500_000).decode("utf-8", "replace")
    except Exception as e:
        print(f"NAME {n} ERR {type(e).__name__}", flush=True); time.sleep(1); continue
    text = re.sub(r"&lt;.*?&gt;|<[^>]+>|&amp;|&#\d+;|&\w+;", " ", xml)
    names = Counter(m.strip() for m in NAME.findall(text))
    for bad in ("Equal Opportunity", "The University", "Community College"):
        names.pop(bad, None)
    print("NAME " + json.dumps({"id": int(n), "top": names.most_common(5)}, ensure_ascii=False), flush=True)
    time.sleep(0.8)
