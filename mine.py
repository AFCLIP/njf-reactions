"""List every short stand-alone Nick line in the library that could work as a reply clip.

    python -P njfreact/mine.py [--max-words 8] [--out njfreact/work/candidates.tsv]

A candidate is a whole sentence of 1-8 words, 0.4-3.5 s long, with a clear pause before and after it
(so it cuts clean), not already in the pack. Output: one line per candidate with a number, post id, start, end,
length and the words, sorted so lines with reaction words come first. Cut the picks with `react.py add`.
"""
import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import react as R  # noqa: E402

HOT = re.compile(r"shut up|who cares|idiot|stupid|dumb|moron|ridiculous|insane|crazy|unbelievable|what the|"
                 r"oh my god|come on|give me a break|stop|enough|funny|hilarious|don't care|nobody|cope|loser|"
                 r"pathetic|disgusting|gross|embarrass|cringe|exactly|that's right|absolutely|correct|wrong|liar|"
                 r"lying|fake|fraud|clown|joke|garbage|trash|nonsense|bullshit|let's go|winning|based|wow|seriously|"
                 r"are you serious|no way|get out|goodbye|go away|whatever|i'm done|unreal|holy|fuck|shit|hell|damn|"
                 r"jesus|love it|great|beautiful|amazing|perfect|disgrace|terrible|horrible|awful|sad|weird|creepy|"
                 r"sick|tired|annoying|boring|lame|useless|worthless|cooked|over|done|kidding|really|seriously|why|"
                 r"how|what|wait|hold on|listen|relax|calm|chill|thank|congrat|welcome|bye|sorry|wrong|true|false|"
                 r"yes|nope|never|always|obviously|of course|sure|okay|alright|fine|good|bad|best|worst", re.I)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--max-words", type=int, default=8)
    ap.add_argument("--out", default=str(R.HERE / "work" / "candidates.tsv"))
    a = ap.parse_args()
    have = {" ".join(R.norm(r["line"])) for r in R.load_pack()}
    seen, rows = set(), []
    for key, video, wpath, label in R.sources():
        if not key.isdigit():
            continue
        words = R.load_words(wpath)
        for s, e in R.sentences(words):
            toks = words[s:e]
            text = " ".join(t for t, _, _ in toks).strip()
            n = len(R.norm(text))
            if not 1 <= n <= a.max_words:
                continue
            t0, t1 = toks[0][1], toks[-1][2]
            if not 0.4 <= t1 - t0 <= 3.5:
                continue
            gap0 = t0 - words[s - 1][2] if s > 0 else 9
            gap1 = words[e][1] - t1 if e < len(words) else 9
            if gap0 < 0.18 or gap1 < 0.18:
                continue
            k = " ".join(R.norm(text))
            if k in have or (k, key) in seen:
                continue
            seen.add((k, key))
            rows.append((0 if HOT.search(text) else 1, key, round(t0, 2), round(t1, 2), round(t1 - t0, 1), text))
    rows.sort(key=lambda r: (r[0], r[5].lower()))
    out = Path(a.out)
    out.parent.mkdir(exist_ok=True)
    with out.open("w", encoding="utf-8") as f:
        for i, r in enumerate(rows, 1):
            f.write(f"{i}\t{r[1]}\t{r[2]}\t{r[3]}\t{r[4]}\t{r[5]}\n")
    print(f"{len(rows)} candidates ({sum(r[0] == 0 for r in rows)} with reaction words) -> {out}")


if __name__ == "__main__":
    main()
