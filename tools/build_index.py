#!/usr/bin/env python3
"""Build English-only Markdown + INDEX.md from game-datacards/datasources 11th/gdc.

Usage: python3 tools/build_index.py <path-to>/11th/gdc [out_dir]
Deterministic: same input -> same output (no timestamps except source 'updated').
"""
import html, json, re, sys
from pathlib import Path

SRC = Path(sys.argv[1])
OUT = Path(sys.argv[2]) if len(sys.argv) > 2 else Path(__file__).resolve().parent.parent
EN = "en"


def slug(s):
    s = re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")
    return s or "x"


def en(o):
    return o.get(EN, "") if isinstance(o, dict) else (o or "")


def table(m):
    rows = []
    for tr in re.findall(r"<tr[^>]*>(.*?)</tr>", m.group(0), re.S | re.I):
        cells = re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", tr, re.S | re.I)
        rows.append([c.replace("\n", " ").strip() for c in cells])
    if not rows:
        return ""
    w = max(len(r) for r in rows)
    rows = [r + [""] * (w - len(r)) for r in rows]
    lines = ["| " + " | ".join(rows[0]) + " |", "|" + "---|" * w]
    lines += ["| " + " | ".join(r) + " |" for r in rows[1:]]
    return "\n\n" + "\n".join(lines) + "\n\n"


def md(t):
    """HTML-ish rules text -> Markdown."""
    if not t:
        return ""
    t = re.sub(r"<table.*?</table>", table, t, flags=re.S | re.I)
    t = re.sub(r"<br\s*/?>", "\n", t, flags=re.I)
    t = re.sub(r"<li[^>]*>", "\n- ", t, flags=re.I)
    t = re.sub(r"</li>|<ul[^>]*>|<ol[^>]*>", "", t, flags=re.I)
    t = re.sub(r"</ul>|</ol>", "\n\n", t, flags=re.I)
    t = re.sub(r"</?(b|strong)>", "**", t, flags=re.I)
    t = re.sub(r"</?(i|em)>", "*", t, flags=re.I)
    t = re.sub(r"</?u>", "__", t, flags=re.I)
    t = re.sub(r"</?k>", "**", t, flags=re.I)  # keywords
    t = re.sub(r"<[^>]+>", "", t)
    t = html.unescape(t)
    t = re.sub(r"\*\*\s*\*\*", "", t)
    t = re.sub(r"[ \t]+\n", "\n", t)
    t = re.sub(r"\n{3,}", "\n\n", t)
    return t.strip()


index = []  # (kind, title, ref, file, anchor)
files = {}  # path -> text
stats = {}


def add(kind, title, ref, path, anchor):
    index.append((kind, title, ref, path, anchor))


def render_container(c, level, path, sec_title):
    title = en(c.get("title")) or "Untitled"
    ref = en(c.get("subTitle"))
    anchor = slug((ref + " " if ref else "") + title)
    out = [f"{'#' * level} {title}" + (f" ({ref})" if ref else "") + f" {{#{anchor}}}\n"]
    typ = c.get("type")
    if typ == "stratagem" and c.get("stratagem"):
        s = c["stratagem"]
        out.append(f"- **Cost:** {s.get('cost')}CP")
        for k in ("when", "target", "effect", "lore"):
            if en(s.get(k)):
                out.append(f"- **{k.capitalize()}:** {md(en(s[k]))}")
    elif typ == "behaviourType" and c.get("behaviour"):
        b = c["behaviour"]
        for k, lab in (("eligibleIf", "Eligible if"), ("maximumDistance", "Maximum distance"), ("effect", "Effect")):
            if en(b.get(k)):
                out.append(f"- **{lab}:** {md(en(b[k]))}")
    for k in sorted(c.get("components", []), key=lambda k: k.get("order", 0)):
        kt = k.get("type")
        if kt == "header":
            out.append(f"**{md(en(k.get('text')) if isinstance(k.get('text'), dict) else k.get('text'))}**\n")
        elif kt == "text":
            t = md(en(k.get("text")))
            if t:
                out.append(t + "\n")
        elif kt == "accordion":
            t = md(en(k.get("text")))
            out.append(f"{'#' * (level + 1)} {md(en(k.get('title')))}\n")
            if t:
                out.append(t + "\n")
        # images are skipped (illustrations only)
    add("rule", title, ref, path, anchor)
    return "\n".join(out)


def build_sections_doc(fname, outdir, per_section=True, kind_prefix=""):
    d = json.load(open(SRC / fname))
    docname = en(d["name"])
    stats[fname] = d.get("updated")
    secs = sorted(d["sections"], key=lambda s: s.get("order", 0))
    if per_section:
        for s in secs:
            name = en(s["name"])
            path = f"{outdir}/{slug(name)}.md"
            body = [f"# {name}\n", f"_Source: {docname} ({fname})_\n"]
            for c in sorted(s["containers"], key=lambda c: c.get("order", 0)):
                body.append(render_container(c, 2, path, name))
            files[path] = "\n".join(body)
            add("section", name, "", path, "")
    else:
        path = f"{outdir}.md"
        body = [f"# {docname}\n", f"_Source: {fname}_\n"]
        for s in secs:
            name = en(s["name"])
            body.append(f"## {name}\n")
            add("section", f"{docname}: {name}", "", path, slug(name))
            for c in sorted(s["containers"], key=lambda c: c.get("order", 0)):
                body.append(render_container(c, 3, path, name))
        files[path] = "\n".join(body)


build_sections_doc("core/core_rules.json", "rules/core-rules")
for f, n in [("core/chapter_approved.json", "rules/chapter-approved"),
             ("core/event_companion.json", "rules/event-companion"),
             ("core/combat_patrol.json", "rules/combat-patrol-rules"),
             ("core/legends_orks.json", "rules/legends-orks"),
             ("core/legends_space_marines.json", "rules/legends-space-marines")]:
    build_sections_doc(f, n, per_section=False)

# Keywords / core abilities glossary
kw = json.load(open(SRC / "keywords.json"))
stats["keywords.json"] = kw.get("updated")
body = ["# Keywords and weapon abilities\n", "_Source: keywords.json_\n"]
for k in sorted(kw["keywords"], key=lambda k: k["name"].lower()):
    a = slug(k["name"])
    body.append(f"## {k['name']} {{#{a}}}\n\n{md(k.get('description'))}\n")
    add("keyword", k["name"], "", "rules/keywords.md", a)
files["rules/keywords.md"] = "\n".join(body)

# Core stratagems
cs = json.load(open(SRC / "core.json"))
stats["core.json"] = cs.get("updated")
body = ["# Core stratagems\n", "_Source: core.json_\n"]
for s in cs["stratagems"]:
    n = en(s["name"]); a = slug(n)
    ph = ", ".join(s.get("phase") or [])
    body.append(f"## {n} {{#{a}}}\n\n- **Cost:** {s.get('cost')}CP\n- **Type:** {s.get('type')}\n- **Turn:** {s.get('turn')}\n- **Phase:** {ph}\n"
                f"- **When:** {md(en(s.get('when')))}\n- **Target:** {md(en(s.get('target')))}\n- **Effect:** {md(en(s.get('effect')))}\n")
    add("stratagem", n, "", "rules/core-stratagems.md", a)
files["rules/core-stratagems.md"] = "\n".join(body)

# FAQs / errata, one file per publication
fq = json.load(open(SRC / "faqs.json"))
stats["faqs.json"] = fq.get("updated")
pubs = {}
for e in fq["faqs"]:
    pubs.setdefault(en(e["publication"]["name"]) or "Unknown", []).append(e)
for pub in sorted(pubs):
    path = f"rules/faqs/{slug(pub)}.md"
    body = [f"# FAQ and errata: {pub}\n", "_Source: faqs.json_\n"]
    for i, e in enumerate(sorted(pubs[pub], key=lambda e: e.get("order", 0)), 1):
        hdr = en(e.get("errataHeader")) or "Entry"
        a = f"{slug(hdr)}-{i}"
        targets = ", ".join(sorted({en(t.get("name")) for t in e.get("targets", []) if en(t.get("name"))}))
        body.append(f"## {hdr} {{#{a}}}\n")
        if targets:
            body.append(f"_Applies to: {targets}_\n")
        body.append(md(en(e.get("errataText"))) + "\n")
        add("faq", hdr + (f" [{targets}]" if targets else ""), pub, path, a)
    files[path] = "\n".join(body)

# Write files
import shutil
if (OUT / "rules").exists():
    shutil.rmtree(OUT / "rules")
for p, t in files.items():
    fp = OUT / p
    fp.parent.mkdir(parents=True, exist_ok=True)
    fp.write_text(t.rstrip() + "\n", encoding="utf-8")

# INDEX.md
L = ["# GDC 40k 11th edition rules index\n",
     "English-only Markdown generated from `11th/gdc` of game-datacards/datasources. "
     "Find the topic below, then open the linked file at the anchor. "
     "Rule numbers (e.g. 13.02) match the official rule references.\n",
     "**How to answer a rules question:** (1) find the rule(s) in *Core rules*; (2) check *Keywords*; "
     "(3) search *FAQ and errata* for the same terms, since FAQs override the core text; (4) quote the rule and its number.\n",
     "Source data versions: " + "; ".join(f"{k} {v}" for k, v in sorted(stats.items())) + "\n"]
def sec(title, kinds, pred=None):
    rows = [r for r in index if r[0] in kinds and (pred is None or pred(r))]
    if not rows: return
    L.append(f"\n## {title} ({len(rows)})\n")
    for kind, t, ref, p, a in rows:
        label = f"{ref} " if ref and kind == "rule" else ""
        extra = f" — {ref}" if kind == "faq" else ""
        L.append(f"- [{label}{t}]({p}{'#' + a if a else ''}){extra}")
sec("Core rules by section", {"section"}, lambda r: r[3].startswith("rules/core-rules"))
L.append("\n## Core rules by topic\n")
cur = None
for kind, t, ref, p, a in index:
    if kind == "rule" and p.startswith("rules/core-rules"):
        s = Path(p).stem
        if s != cur:
            cur = s; L.append(f"\n### {s}\n")
        L.append(f"- [{ref + ' ' if ref else ''}{t}]({p}#{a})")
sec("Core stratagems", {"stratagem"})
sec("Keywords and weapon abilities", {"keyword"})
sec("Other rules documents", {"section"}, lambda r: not r[3].startswith("rules/core-rules"))
L.append("\n## FAQ and errata files\n")
for pub in sorted(pubs):
    L.append(f"- [{pub}](rules/faqs/{slug(pub)}.md) ({len(pubs[pub])} entries)")
(OUT / "INDEX.md").write_text("\n".join(L) + "\n", encoding="utf-8")
print(f"{len(files)} files, {len(index)} indexed items")
