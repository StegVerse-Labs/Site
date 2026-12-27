#!/usr/bin/env python3
"""Evaluate a StegLearn lesson submission.

Usage:
  evaluate.py <submission_id> placed <category>
  evaluate.py <submission_id> returned "<reason>"

A placement generates the lesson page in the standing form from the
submission, enters it in the table of contents under its category,
appends the evaluation, and receipts the placement on the anchor chain
with the submitter's name in the entry. A return appends the evaluation
with its reason. The submitter's name is carried exactly as submitted,
everywhere it stands.
"""
import hashlib
import html
import json
import os
import re
import sys
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
SUBS = os.path.join(HERE, "lesson-submissions.jsonl")
EVALS = os.path.join(HERE, "lesson-evaluations.jsonl")
LESSONS_DIR = os.path.join(HERE, "lessons")
CATEGORIES = ["Records", "Bindings", "Determinations", "StegVerse Lessons"]

SHELL = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} — StegLearn</title>
<style>
  :root {{ color-scheme: light dark; --ink: #1a1a1a; --dim: #5a5a5a; --line: #c9c9c9; --bg: #ffffff; --card: #f4f4f2; }}
  @media (prefers-color-scheme: dark) {{ :root {{ --ink: #ececec; --dim: #a8a8a8; --line: #3d3d3d; --bg: #161616; --card: #202020; }} }}
  * {{ box-sizing: border-box; }}
  body {{ margin: 0; padding: 24px 16px 48px; font-family: -apple-system, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif; background: var(--bg); color: var(--ink); line-height: 1.5; }}
  main {{ max-width: 720px; margin: 0 auto; }}
  h1 {{ font-size: 26px; margin: 0 0 8px; }}
  h2 {{ font-size: 20px; margin: 24px 0 6px; }}
  p {{ margin: 0 0 14px; }}
  .byline {{ color: var(--dim); font-size: 16px; margin-bottom: 18px; }}
  .note {{ color: var(--dim); font-size: 15px; }}
  a {{ color: inherit; }}
</style>
</head>
<body>
<main>
  <h1>{title}</h1>
  <p class="byline">A lesson by {submitter}</p>
  <h2>The act</h2>
{act}
  <h2>The lesson</h2>
{text}
  <h2>The check</h2>
{check}
  <h2>The exercise</h2>
  <p>Perform the act, then answer in your own words:</p>
  <p>1. What does it prove?<br>2. What does it not prove?</p>
  <p class="note">This lesson was submitted by {submitter} and placed in {category} on {date}. Its submission stands on the <a href="/submissions">submissions record</a>; its placement stands on the <a href="/record">StegLearn record</a>.</p>
  <p class="note"><a href="/">Return to the table of contents</a></p>
</main>
<script src="/i18n.js?v=5"></script>
</body>
</html>
"""


def load_subs():
    out = []
    if os.path.exists(SUBS):
        with open(SUBS, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    out.append(json.loads(line))
    return out


def load_evals():
    out = []
    if os.path.exists(EVALS):
        with open(EVALS, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    out.append(json.loads(line))
    return out


def paragraphs(text):
    paras = [p.strip() for p in re.split(r"\n\s*\n", text.strip()) if p.strip()]
    return "\n".join("  <p>%s</p>" % html.escape(p).replace("\n", "<br>") for p in paras)


def slugify(title):
    slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-") or "lesson"
    base = slug
    n = 2
    while os.path.exists(os.path.join(LESSONS_DIR, slug + ".html")):
        slug = "%s-%d" % (base, n)
        n += 1
    return slug


def place_in_toc(slug, sub, category):
    path = os.path.join(HERE, "index.html")
    src = open(path, "r", encoding="utf-8").read()
    marker = '<span class="cat-name">%s</span>' % category
    i = src.index(marker)
    j = src.index("    </ol>", i)
    li = ('    <li><a class="lesson" href="/lessons/%s">\n'
          '      <div class="num">Submitted lesson</div>\n'
          '      <div class="name">%s</div>\n'
          '      <div class="act">By %s. %s</div>\n'
          '    </a></li>\n' % (slug, html.escape(sub["title"]), html.escape(sub["submitter"]),
                                html.escape(sub["act"].strip().split("\n")[0][:140])))
    src = src[:j] + li + src[j:]
    open(path, "w", encoding="utf-8").write(src)


def main():
    sid = sys.argv[1]
    outcome = sys.argv[2]
    subs = {s["id"]: s for s in load_subs()}
    if sid not in subs:
        print("no submission with that id")
        return 1
    if any(e["submission_id"] == sid for e in load_evals()):
        print("already evaluated")
        return 1
    sub = subs[sid]
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    ev = {"submission_id": sid, "ts": ts, "outcome": outcome}
    if outcome == "returned":
        ev["reason"] = sys.argv[3]
    elif outcome == "placed":
        category = sys.argv[3]
        if category not in CATEGORIES:
            print("unknown category")
            return 1
        if not sub.get("submitter", "").strip():
            print("cannot place: the submission carries no name to attribute")
            return 1
        slug = slugify(sub["title"])
        os.makedirs(LESSONS_DIR, exist_ok=True)
        page = SHELL.format(
            title=html.escape(sub["title"]), submitter=html.escape(sub["submitter"]),
            act=paragraphs(sub["act"]), text=paragraphs(sub["text"]), check=paragraphs(sub["check"]),
            category=html.escape(category), date=ts[:10])
        with open(os.path.join(LESSONS_DIR, slug + ".html"), "w", encoding="utf-8") as f:
            f.write(page)
        place_in_toc(slug, sub, category)
        ev["category"] = category
        ev["slug"] = slug
        sys.path.insert(0, HERE)
        import record as record_mod
        entry = record_mod.append_entry(
            "Lesson placed: %s" % sub["title"],
            "A submitted lesson, generated in the standing form and placed in %s. Submitted by %s; submission %s. Attribution stands exactly as submitted, on the page, in the contents, and here." % (
                category, sub["submitter"], sid),
            ["lessons/%s.html" % slug, "index.html"])
        ev["chain_seq"] = entry["seq"]
        print("placed as /lessons/%s in %s; chain entry %d" % (slug, category, entry["seq"]))
    else:
        print("outcome must be placed or returned")
        return 1
    with open(EVALS, "a", encoding="utf-8") as f:
        f.write(json.dumps(ev, ensure_ascii=False) + "\n")
    print("evaluation recorded:", outcome)
    return 0


if __name__ == "__main__":
    sys.exit(main())
