"""Put the mod-cut review to a Discord vote: native Discord polls posted by a channel
webhook, one poll per group of up to nine mods, plus a "Keep all of these" answer.

  run.bat polls              preview: write the polls to reference/discord-polls/preview.md
  run.bat polls post [H]     post them (polls close after H hours, default 24)
  run.bat polls results      read the votes back into reference/discord-polls/results.md

The webhook URL is a secret: it lives in .env as DISCORD_WEBHOOK_URL and is never
printed. Only mods no quest needs are on the ballot (tools/cut_candidates.py decides).
"""
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import cut_detail  # noqa: E402
import cut_page  # noqa: E402

OUT = os.path.join(ROOT, "reference", "discord-polls")
CANDS = os.path.join(OUT, "candidates.json")
POSTED = os.path.join(OUT, "posted.json")
PER_POLL = 9          # Discord allows 10 answers; the 10th is "Keep all of these"
KEEP_ALL = "Keep all of these"
WEBHOOK = re.compile(r"^https://(?:ptb\.|canary\.)?discord(?:app)?\.com/api/webhooks/\d+/[\w-]+$")
LEAN = {"cut": "leaning cut", "call": "your call", "keep": "leaning keep"}


def short(name):
    n = re.sub(r" \((?:NeoForge|Neoforge|Forge).*?\)", "", name)
    n = re.sub(r" \[.*?\]", "", n).replace(" (Forge & NeoForge)", "")
    return n if len(n) <= 55 else n[:54] + "…"


def candidates():
    if not os.path.exists(CANDS):
        os.makedirs(OUT, exist_ok=True)
        subprocess.run([sys.executable, os.path.join(HERE, "cut_candidates.py"), CANDS], check=True)
    with open(CANDS, encoding="utf-8") as f:
        return cut_page.review_rows(json.load(f))


def gain(r, total):
    """What cutting the mod buys, from its numbers plus cut_detail.GAIN."""
    g = []
    e = r["entries"]
    if e >= 1000:
        g.append("%s fewer blocks+items (%.0f%% of the whole pack): a smaller join packet, faster "
                 "loading and a cleaner JEI" % (format(e, ","), e / total * 100))
    elif e >= 100:
        g.append("%d fewer blocks+items: slightly faster loading and a cleaner JEI" % e)
    if r["st"]:
        g.append("%d fewer structure types for new chunks to try placing" % r["st"])
    if r["bio"]:
        g.append("%d fewer biomes to generate" % r["bio"])
    if r["ent"] >= 10:
        g.append("%d fewer mob types" % r["ent"])
    if not g:
        g.append("almost no performance gain (%s); cut it only if nobody wants it"
                 % ("%d block%s+items" % (e, "" if e == 1 else "s") if e else "no blocks"))
    extra = cut_detail.GAIN.get(r["name"])
    text = "; ".join(g)
    text = text[0].upper() + text[1:] + "."
    return text + (" " + extra if extra else "")


def describe(r, total):
    link = " <%s>" % r["url"] if (r.get("url") or "").startswith("https://") else ""
    lose = cut_detail.LOSE[r["name"]]
    if r["js"] and "recipe" not in lose:
        lose += " Named in %d pack script%s, which would be cleaned up." % (r["js"], "s" if r["js"] > 1 else "")
    return "**%s** · %s%s\n**Lose:** %s\n**Gain:** %s" % (
        short(r["name"]), LEAN[r["lean"]], link, lose, gain(r, total))


def ballot():
    """[(group title, description, [(question, [description blocks], [rows])])]."""
    rows = candidates()  # writes CANDS if it is missing
    with open(CANDS, encoding="utf-8") as f:
        total = sum(m["blocks"] + m["items"] for m in json.load(f))
    cut_detail.check(rows)
    out = []
    for key, title, desc in cut_page.GROUPS:
        rs = sorted((r for r in rows if r["g"] == key), key=lambda r: -(r["entries"] + r["st"] * 40))
        if not rs:
            continue
        chunks = [rs[i:i + PER_POLL] for i in range(0, len(rs), PER_POLL)]
        polls = []
        for i, ch in enumerate(chunks):
            part = " (%d of %d)" % (i + 1, len(chunks)) if len(chunks) > 1 else ""
            q = "%s%s: which should we CUT? Pick every one you want gone." % (title, part)
            polls.append((q[:300], [describe(r, total) for r in ch], ch))
        out.append((title, desc, polls))
    return out


def messages(blocks):
    """Pack text blocks into Discord messages under 2000 characters, never splitting a block."""
    out, cur = [], ""
    for b in blocks:
        if cur and len(cur) + len(b) + 2 > 1900:
            out.append(cur)
            cur = ""
        cur += b + "\n\n"
    if cur.strip():
        out.append(cur)
    return out


def preview():
    b = ballot()
    os.makedirs(OUT, exist_ok=True)
    lines = ["# Discord polls preview", ""]
    n_polls = n_msgs = 0
    for title, desc, polls in b:
        n_msgs += 1
        lines += ["## " + title, desc, ""]
        for q, blocks, ch in polls:
            n_polls += 1
            n_msgs += len(messages(blocks))
            lines += [x + "\n" for x in blocks]
            lines += ["**Poll:** " + q] + ["  - [ ] " + short(r["name"]) for r in ch] + ["  - [ ] " + KEEP_ALL, ""]
    p = os.path.join(OUT, "preview.md")
    with open(p, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    mods = sum(len(ch) for _t, _d, ps in b for _q, _b, ch in ps)
    print("polls: %d mods in %d polls across %d groups, plus %d intro/list messages -> %s"
          % (mods, n_polls, len(b), n_msgs + 1, os.path.relpath(p, ROOT)))


def call(url, body=None):
    req = urllib.request.Request(url, data=json.dumps(body).encode() if body is not None else None,
                                 method="POST" if body is not None else "GET",
                                 headers={"Content-Type": "application/json",
                                          "User-Agent": "DiscordBot (https://discord.com, 1.0)"})
    for _ in range(6):
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code == 429:
                time.sleep(float(json.load(e).get("retry_after", 2)) + 0.25)
                continue
            raise SystemExit("polls: Discord refused (%d): %s" % (e.code, e.read().decode("utf-8", "replace")[:300]))
    raise SystemExit("polls: still rate-limited after 6 tries")


def hook():
    url = os.environ.get("DISCORD_WEBHOOK_URL", "").strip()
    if not WEBHOOK.match(url):
        raise SystemExit("polls: set DISCORD_WEBHOOK_URL in .env to the channel webhook's URL "
                         "(Channel settings > Integrations > Webhooks > Copy Webhook URL)")
    return url


def save(posted):
    os.makedirs(OUT, exist_ok=True)
    with open(POSTED, "w", encoding="utf-8") as f:
        json.dump(posted, f, indent=1)


def post(hours):
    url = hook()
    if os.path.exists(POSTED) and "--again" not in sys.argv:
        raise SystemExit("polls: already posted (%s). Add --again to post a second set." % os.path.relpath(POSTED, ROOT))
    b = ballot()
    n_polls = sum(len(ps) for _t, _d, ps in b)
    n_mods = sum(len(ch) for _t, _d, ps in b for _q, _b, ch in ps)
    intro = ("# ATM10E mod vote\n"
             "The pack has 569 mods and it lags. Every mod a quest uses is safe and is not on "
             "this ballot. Below are %d polls covering the %d mods nothing depends on. Each mod "
             "gets a short write-up of what we **lose** and what we **gain** by cutting it, then "
             "a poll. Tick every mod you want **cut**, or tick *%s*. Polls close in %d hours. "
             "The \"leaning\" tags are a first opinion, not a decision."
             % (n_polls, n_mods, KEEP_ALL, hours))
    send = lambda body: (call(url + "?wait=true", dict(body, allowed_mentions={"parse": []})), time.sleep(1.2))[0]
    posted = {"hours": hours, "polls": []}
    send({"content": intro})
    for title, desc, polls in b:
        send({"content": "# %s\n%s" % (title, desc)})
        for q, blocks, ch in polls:
            for m in messages(blocks):
                send({"content": m, "flags": 4})  # 4 = no link previews
            answers = [short(r["name"]) for r in ch] + [KEEP_ALL]
            msg = send({"poll": {"question": {"text": q},
                                 "answers": [{"poll_media": {"text": a}} for a in answers],
                                 "duration": hours, "allow_multiselect": True, "layout_type": 1}})
            posted["polls"].append({"id": msg["id"], "question": q,
                                    "mods": [{"name": r["name"], "jar": r["id"]} for r in ch]})
            save(posted)  # after every poll, so a failure part-way still leaves a record
            print("polls: posted %s" % q)
    save(posted)
    print("polls: %d polls posted; run `run.bat polls results` to read the votes" % len(posted["polls"]))


def results():
    url = hook()
    with open(POSTED, encoding="utf-8") as f:
        posted = json.load(f)
    rows, final = [], True
    for p in posted["polls"]:
        msg = call("%s/messages/%s" % (url, p["id"]))
        poll = msg.get("poll") or {}
        res = poll.get("results") or {}
        final &= bool(res.get("is_finalized"))
        counts = {c["id"]: c["count"] for c in res.get("answer_counts", [])}
        ids = [a["answer_id"] for a in poll.get("answers", [])]
        keep_all = counts.get(ids[-1], 0) if ids else 0
        for aid, m in zip(ids, p["mods"]):
            rows.append((counts.get(aid, 0), keep_all, m, p["question"]))
    rows.sort(key=lambda r: (-r[0], r[2]["name"].lower()))
    lines = ["# Discord vote results", "",
             "Polls %s. *Cut votes* counts people who ticked the mod; *Keep all* counts "
             "people who ticked Keep all of these in the same poll." % ("closed" if final else "still open"),
             "", "| Mod | Cut votes | Keep all (same poll) | Jar |", "|---|--:|--:|---|"]
    lines += ["| %s | %d | %d | `%s` |" % (m["name"], c, k, m["jar"]) for c, k, m, _q in rows]
    os.makedirs(OUT, exist_ok=True)
    p = os.path.join(OUT, "results.md")
    with open(p, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    lead = [r for r in rows if r[0] > r[1]]
    print("polls: %s; %d of %d mods have more cut votes than keep-all votes -> %s"
          % ("closed" if final else "STILL OPEN", len(lead), len(rows), os.path.relpath(p, ROOT)))


def main():
    a = sys.argv[1:]
    cmd = a[0] if a else "preview"
    if cmd == "preview":
        preview()
    elif cmd == "post":
        hours = int(a[1]) if len(a) > 1 and a[1].isdigit() else 24
        if not 1 <= hours <= 768:
            raise SystemExit("polls: Discord polls last 1 to 768 hours")
        post(hours)
    elif cmd == "results":
        results()
    else:
        raise SystemExit("usage: run.bat polls [preview | post [hours] [--again] | results]")


if __name__ == "__main__":
    main()
