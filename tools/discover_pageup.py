"""One-time discovery: which PageUp clients publish a public job feed, and where are they?

Tries https://careers.pageuppeople.com/<n>/cw/en-us/rss for n = START..END, slowly (one request at a time,
with a pause), reads only the start of each feed, and prints one line per feed found:
HIT {"id": n, "items": ..., "us_states": {...}, "locations": [...], "units": [...], "titles": [...]}
robots.txt for careers.pageuppeople.com allows /<n>/cw/ (it disallows only test and internal sites)."""
import json, re, sys, time, urllib.request, urllib.error
from collections import Counter

STATES = ["Alabama","Alaska","Arizona","Arkansas","California","Colorado","Connecticut","Delaware","Florida","Georgia","Hawaii","Idaho",
          "Illinois","Indiana","Iowa","Kansas","Kentucky","Louisiana","Maine","Maryland","Massachusetts","Michigan","Minnesota","Mississippi",
          "Missouri","Montana","Nebraska","Nevada","New Hampshire","New Jersey","New Mexico","New York","North Carolina","North Dakota","Ohio",
          "Oklahoma","Oregon","Pennsylvania","Rhode Island","South Carolina","South Dakota","Tennessee","Texas","Utah","Vermont","Virginia",
          "Washington","West Virginia","Wisconsin","Wyoming","District of Columbia"]
UA = "STEMEd+ Jobs feed discovery (https://github.com/stemedplus/stemed-jobs)"


def grab(url, limit=400_000):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.status, r.read(limit).decode("utf-8", "replace")


def tags(xml, name):
    return [re.sub(r"<[^>]+>|&lt;.*?&gt;", " ", m).strip() for m in re.findall(r"<job:%s>(.*?)</job:%s>" % (name, name), xml, re.S)]


def main(start, end):
    found = 0
    for n in range(start, end + 1):
        url = f"https://careers.pageuppeople.com/{n}/cw/en-us/rss"
        try:
            status, xml = grab(url)
        except urllib.error.HTTPError as e:
            time.sleep(0.6); continue
        except Exception as e:
            print(f"ERR {n} {type(e).__name__}", flush=True); time.sleep(2); continue
        if "<rss" not in xml[:500]:
            time.sleep(0.6); continue
        locs = tags(xml, "location")
        states = Counter(s for l in locs for s in STATES if re.search(r"\b%s\b" % s, l))
        titles = [re.sub(r"\s+", " ", t).strip() for t in re.findall(r"<item>.*?<title>(.*?)</title>", xml, re.S)][:6]
        units = [u for u, _ in Counter(tags(xml, "businessLayer1")).most_common(6)]
        apply = Counter(re.sub(r"^https?://([^/]+).*", r"\1", a) for a in tags(xml, "applyLink")).most_common(2)
        print("HIT " + json.dumps({"id": n, "items": xml.count("<item>"), "truncated": len(xml) >= 400_000,
                                   "us_states": dict(states.most_common(4)), "locations": [l for l, _ in Counter(locs).most_common(4)],
                                   "units": units, "titles": titles, "apply": apply}, ensure_ascii=False), flush=True)
        found += 1
        time.sleep(0.6)
    print(f"DONE {start}-{end}: {found} feeds", flush=True)


if __name__ == "__main__":
    main(int(sys.argv[1]), int(sys.argv[2]))
