"""Check a storyboard for jargon drift before anything is animated.

    explainer lint-story <project>

Explainers tend to start simple and drift into jargon in the second half,
when mechanism details pile up. This reads storyboard.yaml and measures it
per scene, so the drift is visible before any rendering:

  - new terms    terms named in that scene ("called X", "That's X", glossary
                 `first:`), and acronyms seen for the first time
  - jargon       glossary terms, acronyms and rare words (wordfreq Zipf < 3.4)
                 used, per 100 spoken words
  - grounding    share of beats that touch the running example (anchor words)
  - numbers      numbers spoken per beat
  - long beats   beats over 32 words

Rules (from skills/paper-storytelling, "Jargon and intuition"):
  FAIL  a glossary term is used before the scene that introduces it
  WARN  an acronym is spoken without being in the glossary
  WARN  a beat introduces more than 1 new term; a scene more than 2
  WARN  a scene's jargon density is over 1.6x the first third's average (drift)
  WARN  a scene's grounding is under 50%, or 4+ beats in a row never touch the example
  WARN  a rare word is spoken that isn't a glossary term (unexplained jargon),
        unless listed in `plain_words:` (e.g. playful words like "jiggle")
  WARN  a glossary entry lacks a plain definition or an intuition
  WARN  templating: "X is called Y" more than twice; 3 beats in a row with the same
        opener; consecutive concepts with the same `move:`; one move for most concepts;
        more than 2 `weight: key` concepts

Storyboard additions this reads (optional but recommended):

    anchor_words: [needle, grid, compass, swirl]     # the running example's nouns
    glossary:
      - term: score
        plain: "which way to nudge each needle to make the grid more likely"
        intuition: "a compass at every point, pointing uphill toward likely grids"
        first: diffusion          # scene id where it is introduced
        aliases: [scores]
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

import yaml

STOP = set("""a an the and or but so of to in on at for with by from as is are was were be been it its
this that these those there here what which who how why when where we you they he she i our your their
one two three just very more most less much many some any each every not no yes into onto than then
also only even still like about over under after before again all can could would should will may might
let lets let's shows show see look watch""".split())
NAMING = re.compile(
    r"\b(?:called|named|known as|we call(?: it| this| that)?)\s+(?:a |an |the )?"
    r"([A-Za-z][\w\-–' ]{2,40}?)(?=[\.,:;!?]|$)", re.I)
THATS = re.compile(r"\b(?:that's|this is)\s+(?:a |an |the )?([A-Za-z][\w\-–']*(?: [A-Za-z][\w\-–']*){0,2})(?=[\.,:;!?])", re.I)
RARE_ZIPF = 3.4  # wordfreq Zipf score: below this, most listeners don't use the word


def _rare(word: str) -> bool:
    try:
        from wordfreq import zipf_frequency
    except ImportError:
        return False
    if len(word) <= 3:
        return False
    w = word.lower().removesuffix("'s").removesuffix("’s")
    forms = {w, w.rstrip("s"), w.removesuffix("es"), w.removesuffix("ing"), w.removesuffix("ing") + "e",
             w.removesuffix("ed"), w.removesuffix("d"), w.removesuffix("ies") + "y"}
    forms = [f for f in forms if len(f) > 2]
    if not forms or zipf_frequency(word, "en") >= RARE_ZIPF:
        return False
    return max(zipf_frequency(f, "en") for f in forms) < RARE_ZIPF
ACRO = re.compile(r"\b[A-Z][A-Z0-9]{1,6}s?\b")
NUM = re.compile(r"\b\d[\d,\.]*\b")
OK_ACRO = {"AI", "OK", "TV", "US", "UK", "I"}


def _words(s: str) -> list[str]:
    return re.findall(r"[A-Za-z][A-Za-z\-']*", s.lower())


def _has(term: str, text: str) -> bool:
    return re.search(r"(?<![\w-])" + re.escape(term.lower()) + r"(?![\w-])", text.lower()) is not None


def lint(project: Path) -> tuple[list[str], list[str], list[dict]]:
    sb = yaml.safe_load((project / "storyboard.yaml").read_text())
    scenes = sb["scenes"]
    order = {s["id"]: i for i, s in enumerate(scenes)}
    glossary = sb.get("glossary") or []
    anchors = [a.lower() for a in (sb.get("anchor_words") or [])]
    if not anchors:  # derive from the running example description
        anchors = [w for w in _words(str(sb.get("running_example", ""))) if len(w) > 3 and w not in STOP][:12]

    fails, warns, rows = [], [], []
    g_terms = []
    for g in glossary:
        names = [g["term"]] + list(g.get("aliases") or [])
        g_terms.append((names, g))
        if g.get("weight") in ("familiar", "aside"):
            pass
        elif not g.get("plain") or not g.get("intuition"):
            warns.append(f"glossary '{g['term']}': needs both `plain:` and `intuition:`")
        if g.get("first") not in order:
            warns.append(f"glossary '{g['term']}': `first:` should be a scene id")
    g_acros = {n for names, _ in g_terms for n in names if ACRO.fullmatch(n)}
    g_words = {w for names, _ in g_terms for n in names for w in _words(n)}
    plain_ok = {w.lower() for w in (sb.get("plain_words") or [])} | set(anchors)
    rare_seen: dict[str, str] = {}

    seen_acro: set[str] = set()
    for si, s in enumerate(scenes):
        beats = s.get("beats", [])
        words = 0
        jargon_hits = 0
        new_terms: list[str] = []
        grounded = 0
        run = longest_run = 0
        nums = 0
        scene_rare: list[str] = []
        for bi, b in enumerate(beats):
            say = b.get("say", "")
            spoken = b.get("spoken", say)
            tag = f"{s['id']} b{bi + 1}"
            w = _words(say)
            words += len(w)
            if len(w) > 32:
                warns.append(f"{tag}: {len(w)} words in one beat (max ~32): split it")
            nums += len(NUM.findall(say))
            beat_new = []
            # glossary use / introduction
            for names, g in g_terms:
                if any(_has(n, say) for n in names):
                    jargon_hits += 1
                    first = order.get(g.get("first"), 0)
                    if si < first:
                        fails.append(f"{tag}: uses '{g['term']}' before it is introduced (scene {g.get('first')})")
                    if si == first and g["term"] not in new_terms:
                        new_terms.append(g["term"])
                        beat_new.append(g["term"])
            # naming phrases ("called X"; "That's a <rare word>")
            named = [m.group(1) for m in NAMING.finditer(say)]
            named += [m.group(1) for m in THATS.finditer(say) if any(_rare(x) for x in _words(m.group(1)))]
            for t in named:
                t = t.strip().lower()
                if len(t.split()) <= 5 and t not in (x.lower() for x in new_terms) and t.split()[0] not in STOP:
                    new_terms.append(t)
                    beat_new.append(t)
            # rare words not taught via the glossary
            for x in set(w):
                if x in g_words or x in plain_ok or not _rare(x) or x.upper() in OK_ACRO:
                    continue
                jargon_hits += 1
                if x not in rare_seen:
                    rare_seen[x] = tag
                    scene_rare.append(x)
            # acronyms (an "X, or ABC" expansion in the same beat counts as one new term)
            for a in ACRO.findall(say):
                a = a.rstrip("s") if a.endswith("s") and a[:-1].isupper() else a
                if a in OK_ACRO:
                    continue
                jargon_hits += 1
                if a not in seen_acro:
                    seen_acro.add(a)
                    if not re.search(r"\bor\s+" + re.escape(a) + r"\b", say):
                        beat_new.append(a)
                    if a not in g_acros:
                        spelled = " ".join(a) in spoken or a not in spoken
                        warns.append(f"{tag}: acronym '{a}' isn't in the glossary"
                                     + ("" if spelled else "; if listeners don't know it, define it or "
                                        "spell it out in `spoken:`"))
            if len(set(beat_new)) > 1:
                warns.append(f"{tag}: {len(set(beat_new))} new terms in one beat ({', '.join(sorted(set(beat_new)))}): one idea per beat")
            touches = any(_has(a, say) for a in anchors)
            grounded += touches
            run = 0 if touches else run + 1
            longest_run = max(longest_run, run)
        if glossary and scene_rare:
            warns.append(f"{s['id']}: uncommon words to check (a hint, not a rule; frequency can't tell "
                         f"'shortcut' from 'manifold'): {', '.join(scene_rare)}. Explain, swap, or add to plain_words")
        n = max(1, len(beats))
        rows.append({"scene": s["id"], "beats": len(beats), "words": words,
                     "new": sorted(set(new_terms)), "jargon": 100 * jargon_hits / max(1, words),
                     "grounding": grounded / n, "ungrounded_run": longest_run, "nums": nums / n})
        if len(set(new_terms)) > 2:
            warns.append(f"{s['id']}: {len(set(new_terms))} new terms in one scene ({', '.join(sorted(set(new_terms)))}): "
                         "max 2; move one to its own scene or describe it without naming it")
        if grounded / n < 0.5:
            warns.append(f"{s['id']}: only {grounded}/{n} beats touch the running example ({', '.join(anchors[:5])}…)")
        if longest_run >= 4:
            warns.append(f"{s['id']}: {longest_run} beats in a row never touch the running example: re-ground")

    # Templating: the same naming formula, beat opener or entry move over and over.
    formula = re.compile(r"\b(?:(?:physicists|mathematicians|people|we|they|the paper|researchers)\s+call"
                         r"|(?:is|are|it's|that's)\s+called|known as)\b", re.I)
    hits = [f"{s['id']} b{k + 1}" for s in scenes for k, b in enumerate(s.get("beats", []))
            if formula.search(b.get("say", ""))]
    if len(hits) > 2:
        warns.append(f"templated naming: 'X is called Y' / 'physicists call' used {len(hits)} times "
                     f"({', '.join(hits)}): max 2; let names arrive as labels, punchlines, or not at all")
    openers = [(f"{s['id']} b{k + 1}", (_words(b.get("say", "")) or [""])[0])
               for s in scenes for k, b in enumerate(s.get("beats", []))]
    for k in range(len(openers) - 2):
        w = openers[k][1]
        if w in {"so", "now", "and", "but", "then", "here", "this", "that"} and \
                openers[k + 1][1] == w and openers[k + 2][1] == w:
            warns.append(f"{openers[k][0]}: three beats in a row open with '{w}'")
    moves = [(g["term"], g.get("move")) for g in sorted(glossary, key=lambda g: order.get(g.get("first"), 99))
             if g.get("weight", "support") in ("key", "support") and g.get("move")]
    for (t1, m1), (t2, m2) in zip(moves, moves[1:]):
        if m1 == m2:
            warns.append(f"glossary: '{t1}' and '{t2}' enter back to back with the same move ({m1}): vary it")
    if glossary and moves:
        from collections import Counter
        top, n = Counter(m for _, m in moves).most_common(1)[0]
        if n > max(2, len(moves) // 2):
            warns.append(f"glossary: {n}/{len(moves)} concepts enter by '{top}': the video will feel templated")
    for g in glossary:
        if g.get("weight") not in (None, "key", "support", "familiar", "aside"):
            warns.append(f"glossary '{g['term']}': weight should be key/support/familiar/aside")
    n_key = sum(g.get("weight") == "key" for g in glossary)
    if glossary and n_key > 2:
        warns.append(f"glossary: {n_key} concepts marked key: a video has room for 1–2 set pieces")

    third = max(1, len(rows) // 3)
    base = sum(r["jargon"] for r in rows[:third]) / third
    for r in rows[third:]:
        if base > 0 and r["jargon"] > 1.6 * base and r["jargon"] > 2.0:
            warns.append(f"{r['scene']}: jargon density {r['jargon']:.1f}/100 words vs {base:.1f} in the opening "
                         "third: drift; re-ground in the example and trade names for descriptions")
    if not glossary:
        rare = ", ".join(f"{k} ({v})" for k, v in list(rare_seen.items())[:25])
        warns.append("no `glossary:` in storyboard.yaml: new-term checks are heuristic only. "
                     f"Rare words spoken, first use: {rare}")
    return fails, warns, rows


def main_cli(project: Path) -> int:
    fails, warns, rows = lint(project)
    print(f"{'scene':<14}{'beats':>6}{'jargon/100w':>13}{'grounded':>10}{'nums/beat':>10}  new terms")
    peak = max((r["jargon"] for r in rows), default=1) or 1
    for r in rows:
        bar = "█" * round(10 * r["jargon"] / peak)
        print(f"{r['scene']:<14}{r['beats']:>6}{r['jargon']:>8.1f} {bar:<10}{r['grounding']:>6.0%}{r['nums']:>10.1f}  "
              f"{', '.join(r['new'])}")
    print()
    for f in fails:
        print("FAIL ", f)
    for w in warns:
        print("WARN ", w)
    print(f"\n{len(fails)} fail, {len(warns)} warn")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main_cli(Path(sys.argv[1])))
