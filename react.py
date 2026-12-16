"""NJF reactions: find a Nick line in every clip we have and cut it as a ready-to-post reply clip.

Searches every transcribed clip in njfedit/library/ (and work/ jobs that have their video),
cuts the moment in its original framing (no logo card: the user does not want one on these), and
files it in the reaction pack so it can be pulled again in a second.

    python -P njfreact/react.py find shut the fuck up        numbered hits from every clip
    python -P njfreact/react.py cut 3 [name] [options]       cut hit 3 of the last find into the pack
    python -P njfreact/react.py pull shut up                 ready clips in the pack matching words/tags
    python -P njfreact/react.py list                         the whole pack
    python -P njfreact/react.py grab <post id> <time> [name] [--to time]   whole sentence(s) at a time
    python -P njfreact/react.py add <post id> <start> <end> <name> [options]   cut exact times
    python -P njfreact/react.py drop <name> [...]                 take clips out of the pack
    python -P njfreact/react.py rebuild                       re-cut every clip in the pack from its source
    python -P njfreact/react.py index                        rebuild index.md and sheet.jpg

cut / add options:
    --tags a,b        mood tags (shut-up, insult, dismiss, laugh, disbelief, hype, ...)
    --wide            take the whole sentence (default: just the phrase out to the nearest pauses)
    --pre S --post S  extra seconds before / after (defaults 0.15 / 0.45)
    --caption         burn his words big along the bottom
    --vertical        9:16 version (him centred on a blurred copy of the frame)
    --force           re-cut even if the name already exists
"""
import argparse, functools, json, re, subprocess, sys
subprocess.run = functools.partial(subprocess.run, stdin=subprocess.DEVNULL)
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HERE = ROOT / "njfreact"
CLIPS = HERE / "clips"
PACK = HERE / "reactions.json"
LAST = HERE / "last_find.json"
FONT = "C:/Windows/Fonts/impact.ttf"


def die(msg):
    print(msg); sys.exit(1)


def norm(s):
    return re.sub(r"[^a-z0-9' ]+", " ", s.lower().replace("-", " ")).split()


# ---------------------------------------------------------------- sources
def sources():
    """Every clip with a video and word timings: (key, video, words path, label)."""
    out = []
    lib = ROOT / "njfedit" / "library"
    for d in sorted(lib.iterdir()):
        v, w = d / "clip.mp4", d / "words.json"
        if v.is_file() and w.is_file():
            label = ""
            info = d / "clip.info.json"
            if info.is_file():
                try:
                    j = json.loads(info.read_text(encoding="utf-8"))
                    label = (j.get("description") or j.get("title") or "").replace("\n", " ")
                    up = j.get("upload_date") or ""
                    if up:
                        label = f"{up[:4]}-{up[4:6]}-{up[6:]} {label}"
                except Exception:
                    pass
            out.append((d.name, v, w, label))
    for d in sorted((ROOT / "work").iterdir()):
        v, w, m = d / "source.mp4", d / "words.json", d / "meta.json"
        if v.is_file() and w.is_file():
            meta = json.loads(m.read_text(encoding="utf-8")) if m.is_file() else {}
            if meta.get("offset") or meta.get("time_map"):
                continue  # word times are not file times
            out.append(("work/" + d.name, v, w, meta.get("title", d.name)))
    return out


def find_source(key):
    for s in sources():
        if s[0] == key or s[0].endswith("/" + key):
            return s
    die(f"no clip called {key}")


def load_words(path):
    raw = json.loads(path.read_text(encoding="utf-8"))
    if raw and isinstance(raw[0], dict):
        return [(w["w"], float(w["s"]), float(w["e"])) for w in raw]
    return [(t, float(a), float(b)) for t, a, b in raw]


def sentences(words):
    """Index ranges [i, j) of sentences, split on . ? ! and long pauses."""
    out, i = [], 0
    for k, (t, a, b) in enumerate(words):
        end = t.rstrip().endswith((".", "?", "!"))
        gap = k + 1 < len(words) and words[k + 1][1] - b > 1.2
        if end or gap or k == len(words) - 1:
            out.append((i, k + 1)); i = k + 1
    return out


# ---------------------------------------------------------------- find
def cmd_find(a):
    q = norm(" ".join(a.words))
    if not q:
        die("give some words to look for")
    hits = []
    for key, video, wpath, label in sources():
        words = load_words(wpath)
        toks = [norm(t) for t, _, _ in words]
        flat, owner = [], []
        for k, tt in enumerate(toks):
            for t in tt:
                flat.append(t); owner.append(k)
        for p in range(len(flat) - len(q) + 1):
            if flat[p:p + len(q)] == q:
                i, j = owner[p], owner[p + len(q) - 1] + 1
                if hits and hits[-1]["key"] == key and hits[-1]["i"] <= i < hits[-1]["j"]:
                    continue
                h = {"key": key, "i": i, "j": j, "label": label,
                     "start": words[i][1], "end": words[j - 1][2]}
                for s, e in sentences(words):
                    if s <= i < e:
                        h["sent"] = " ".join(t for t, _, _ in words[s:e])
                        h["slen"] = words[e - 1][2] - words[s][1]
                        break
                hits.append(h)
    if not hits:
        die("nothing found. Try fewer or different words (whisper hears 'fuck' as 'f***' sometimes).")
    # shortest surrounding sentence first: punchier lines float up
    hits.sort(key=lambda h: h["slen"])
    hits = hits[:a.n]
    LAST.write_text(json.dumps(hits, indent=1), encoding="utf-8")
    for n, h in enumerate(hits, 1):
        s = h["sent"] if len(h["sent"]) < 150 else h["sent"][:147] + "..."
        print(f"{n:3}. {h['key']}  {fmt(h['start'])}  ({h['slen']:.1f}s line)  {s}")
    print(f"\n{len(hits)} hits. Cut one with:  python -P njfreact/react.py cut <number> [name]")


def fmt(t):
    m, s = divmod(t, 60)
    return f"{int(m)}:{s:05.2f}"


# ---------------------------------------------------------------- cutting
def span(words, i, j, wide):
    """Widen the hit to the nearest pauses (or the whole sentence) and return word range."""
    for s, e in sentences(words):
        if s <= i < e:
            break
    else:
        s, e = i, j
    if wide:
        return s, max(e, j)
    i0, j0 = words[i][1], words[j - 1][2]
    while i > s and words[i][1] - words[i - 1][2] < 0.30 and i0 - words[i - 1][1] < 2.5:
        i -= 1
    while j < e and words[j][1] - words[j - 1][2] < 0.30 and words[j][2] - j0 < 2.0:
        j += 1
    return i, j


def probe(video):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                        "-of", "csv=p=0", str(video)], capture_output=True, text=True)
    return float(r.stdout.strip() or 0)


def caption_png(text, w, h, out):
    from PIL import Image, ImageDraw, ImageFont
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    text = text.upper()
    size = int(min(w, h) * (0.11 if h > w else 0.09))
    while True:
        f = ImageFont.truetype(FONT, size)
        lines, cur = [], ""
        for word in text.split():
            t = (cur + " " + word).strip()
            if d.textlength(t, font=f) > w * 0.88 and cur:
                lines.append(cur); cur = word
            else:
                cur = t
        lines.append(cur)
        if len(lines) <= 3 or size < 30:
            break
        size = int(size * 0.88)
    lh = int(size * 1.08)
    y = int(h * (0.80 if h > w else 0.93)) - lh * len(lines)
    for ln in lines:
        x = (w - d.textlength(ln, font=f)) / 2
        d.text((x, y), ln, font=f, fill="white", stroke_width=max(3, size // 12), stroke_fill="black")
        y += lh
    img.save(out)


def render(video, t0, t1, out, text, caption, vertical):
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_name(out.stem + ".tmp.mp4")
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                        "stream=width,height", "-of", "csv=p=0", str(video)], capture_output=True, text=True)
    w, h = map(int, r.stdout.strip().split(",")[:2])
    inputs = ["-ss", f"{t0:.3f}", "-t", f"{t1 - t0:.3f}", "-i", str(video)]
    if vertical:
        W, H = 1080, 1920
        g = (f"[0:v]split[a][b];[a]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},"
             f"boxblur=30:2,eq=brightness=-0.12[bg];[b]scale={W}:-2[fg];"
             f"[bg][fg]overlay=0:(H-h)/2,setsar=1[v]")
    else:
        W, H = w - w % 2, h - h % 2
        g = f"[0:v]scale={W}:{H},setsar=1[v]"
    if caption:
        png = out.with_name(out.stem + ".cap.png")
        caption_png(text, W, H, png)
        inputs += ["-i", str(png)]
        g = g[:-3] + "[v0];[v0][1:v]overlay=0:0[v]"
    cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *inputs, "-filter_complex", g,
           "-map", "[v]", "-map", "0:a:0?", "-c:v", "libx264", "-crf", "19", "-preset", "medium",
           "-pix_fmt", "yuv420p", "-r", "30", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
           "-af", "afade=t=out:st=%.3f:d=0.08" % max(0, t1 - t0 - 0.08), "-movflags", "+faststart", str(tmp)]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        die("ffmpeg failed:\n" + r.stderr[-1500:])
    if caption:
        png.unlink(missing_ok=True)
    # no logo card on reaction clips (user, 2026-12-10)
    tmp.replace(out)
    thumb = HERE / "thumbs" / (out.stem + ".jpg")
    thumb.parent.mkdir(exist_ok=True)
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss",
                    f"{min(0.6, (t1 - t0) / 2):.2f}", "-i", str(out), "-frames:v", "1",
                    "-vf", "scale=480:-2", str(thumb)])


def load_pack():
    return json.loads(PACK.read_text(encoding="utf-8")) if PACK.is_file() else []


def save_pack(pack):
    PACK.write_text(json.dumps(pack, indent=1, ensure_ascii=False), encoding="utf-8")


def slug(s):
    return re.sub(r"-+", "-", re.sub(r"[^a-z0-9]+", "-", s.lower())).strip("-")[:48] or "clip"


def file_it(key, t0, t1, text, a):
    pack = load_pack()
    name = slug(a.name or text) + ("-v" if a.vertical else "") + ("-cap" if a.caption else "")
    old = next((r for r in pack if r["name"] == name), None)
    if old and not a.force:
        print(f"already in the pack: {old['file']}  (--force to re-cut, or give another name)")
        return
    tags = [t.strip() for t in (a.tags or "").split(",") if t.strip()]
    out = CLIPS / f"{name}.mp4"
    video = find_source(key)[1]
    render(video, t0, t1, out, text, a.caption, a.vertical)
    rec = {"name": name, "line": text, "tags": tags, "source": key, "start": round(t0, 2),
           "end": round(t1, 2), "seconds": round(t1 - t0, 2), "file": str(out.relative_to(ROOT)),
           "caption": bool(a.caption), "vertical": bool(a.vertical)}
    pack = [r for r in pack if r["name"] != name] + [rec]
    save_pack(pack)
    write_index(pack)
    print(f"{out}\n  \"{text}\"  {t1 - t0:.1f}s")


def cmd_cut(a):
    if not LAST.is_file():
        die("run find first")
    hits = json.loads(LAST.read_text(encoding="utf-8"))
    if not 1 <= a.n <= len(hits):
        die(f"pick 1-{len(hits)}")
    h = hits[a.n - 1]
    words = load_words(find_source(h["key"])[2])
    i, j = span(words, h["i"], h["j"], a.wide)
    t0 = max(0.0, words[i][1] - a.pre)
    t1 = words[j - 1][2] + a.post
    if j < len(words):
        t1 = min(t1, words[j][1] - 0.04)
    t1 = max(t1, words[j - 1][2] + 0.12)
    text = " ".join(t for t, _, _ in words[i:j])
    file_it(h["key"], t0, t1, text, a)


def cmd_grab(a):
    """The whole sentence that starts at (or runs over) a time; --to takes it through a later one."""
    key, video, wpath, _ = find_source(a.src)
    words = load_words(wpath)
    def word_at(t):
        t = tsec(t)
        if not words:
            die("no words")
        return min(range(len(words)), key=lambda k: (abs(words[k][1] - t), -k))
    i = word_at(a.time)
    k = word_at(a.to) if a.to else i
    s, _ = span(words, i, i + 1, True)
    _, e = span(words, k, k + 1, True)
    t0 = max(0.0, words[s][1] - a.pre)
    t1 = words[e - 1][2] + a.post
    if e < len(words):
        t1 = min(t1, words[e][1] - 0.04)
    t1 = max(t1, words[e - 1][2] + 0.12)
    file_it(key, t0, t1, a.line or " ".join(t for t, _, _ in words[s:e]), a)


def cmd_add(a):
    key, video, wpath, _ = find_source(a.src)
    t0, t1 = tsec(a.start), tsec(a.end)
    words = [w for w in load_words(wpath) if w[1] >= t0 - 0.05 and w[2] <= t1 + 0.05]
    text = a.line or " ".join(t for t, _, _ in words)
    file_it(key, t0, t1, text, a)


def tsec(s):
    p = [float(x) for x in str(s).split(":")]
    return sum(v * 60 ** k for k, v in enumerate(reversed(p)))


# ---------------------------------------------------------------- pack
def cmd_pull(a):
    q = norm(" ".join(a.words))
    pack = load_pack()
    def score(r):
        hay = norm(r["name"].replace("-", " ") + " " + r["line"] + " " + " ".join(r["tags"]))
        return sum(1 for t in q if t in hay) + (2 if " ".join(q) in " ".join(hay) else 0)
    found = sorted((r for r in pack if score(r)), key=lambda r: -score(r))
    if not found:
        die("nothing in the pack for that. Search every clip with:  react.py find " + " ".join(a.words))
    for r in found:
        print(f"{ROOT / r['file']}\n    \"{r['line']}\"  {r['seconds']:.1f}s  [{', '.join(r['tags'])}]")


def cmd_list(a):
    pack = load_pack()
    for tag in sorted({t for r in pack for t in r["tags"]} | {""}):
        rows = [r for r in pack if (tag in r["tags"]) or (not tag and not r["tags"])]
        if rows:
            print(f"\n{tag or 'untagged'}")
            for r in rows:
                print(f"  {r['name']:34} {r['seconds']:5.1f}s  \"{r['line'][:70]}\"")
    print(f"\n{len(pack)} clips in {CLIPS}")


def cmd_rebuild(a):
    pack = load_pack()
    for r in pack:
        out = ROOT / r["file"]
        render(find_source(r["source"])[1], r["start"], r["end"], out, r["line"], r.get("caption"), r.get("vertical"))
        print(f"{r['name']:40} {r['seconds']:.1f}s")
    write_index(pack)


def cmd_drop(a):
    pack = load_pack()
    for name in a.names:
        r = next((r for r in pack if r["name"] == name), None)
        if not r:
            print(f"not in the pack: {name}"); continue
        (ROOT / r["file"]).unlink(missing_ok=True)
        (HERE / "thumbs" / (Path(r["file"]).stem + ".jpg")).unlink(missing_ok=True)
        pack.remove(r); print(f"dropped {name}")
    save_pack(pack); write_index(pack)


def post_url(src):
    """The X link of a library post, under the account that posted it (asukagrypr if the post is not filed)."""
    src = str(src)
    if not src.isdigit():
        return ""
    who = "asukagrypr"
    info = ROOT / "njfedit" / "library" / src / "clip.info.json"
    if info.exists():
        who = json.loads(info.read_text(encoding="utf-8")).get("uploader_id") or who
    return f"https://x.com/{who}/status/{src}"


def write_index(pack):
    lines = ["# NJF reactions", "",
             "Ready-to-post Nick reaction clips (no logo card). "
             "Pull one: `python -P njfreact/react.py pull <words or tag>`.", "",
             "| clip | he says | length | tags | from |", "|---|---|---|---|---|"]
    for r in sorted(pack, key=lambda r: (r["tags"][:1], r["name"])):
        f = r["file"].replace("njfreact/", "").replace("njfreact\\", "").replace("\\", "/")
        src = r["source"]
        link = f"[{src}]({post_url(src)})" if src.isdigit() else src
        lines.append(f"| [{r['name']}]({f.replace(' ', '%20')}) | {r['line']} | {r['seconds']:.1f}s | "
                     f"{', '.join(r['tags'])} | {link} {fmt(r['start'])} |")
    (HERE / "index.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def cmd_index(a):
    pack = load_pack()
    write_index(pack)
    from PIL import Image, ImageDraw, ImageFont
    thumbs = [(r, HERE / "thumbs" / (Path(r["file"]).stem + ".jpg")) for r in pack]
    thumbs = [(r, t) for r, t in thumbs if t.is_file()]
    if not thumbs:
        return
    cols, tw, th = 5, 384, 216 + 54
    rows = (len(thumbs) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * tw, rows * th), (20, 20, 22))
    d = ImageDraw.Draw(sheet)
    f = ImageFont.truetype(FONT, 22)
    for k, (r, t) in enumerate(thumbs):
        im = Image.open(t).convert("RGB")
        im.thumbnail((tw - 8, 216 - 8))
        x, y = (k % cols) * tw, (k // cols) * th
        sheet.paste(im, (x + (tw - im.width) // 2, y + 4))
        d.text((x + 8, y + 220), f"{r['name']}"[:30], font=f, fill="white")
        d.text((x + 8, y + 244), f"{r['seconds']:.1f}s  {', '.join(r['tags'])}"[:34], font=f, fill=(170, 170, 170))
    sheet.save(HERE / "sheet.jpg", quality=88)
    print(f"{HERE / 'index.md'}\n{HERE / 'sheet.jpg'}")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    f = sub.add_parser("find"); f.add_argument("words", nargs="+"); f.add_argument("--n", type=int, default=25)

    def cut_opts(c):
        c.add_argument("--tags"); c.add_argument("--wide", action="store_true")
        c.add_argument("--pre", type=float, default=0.15); c.add_argument("--post", type=float, default=0.45)
        c.add_argument("--caption", action="store_true"); c.add_argument("--vertical", action="store_true")
        c.add_argument("--force", action="store_true")
    c = sub.add_parser("cut"); c.add_argument("n", type=int); c.add_argument("name", nargs="?"); cut_opts(c)
    d = sub.add_parser("add"); d.add_argument("src"); d.add_argument("start"); d.add_argument("end")
    d.add_argument("name"); d.add_argument("--line"); cut_opts(d)
    g = sub.add_parser("grab"); g.add_argument("src"); g.add_argument("time"); g.add_argument("name", nargs="?")
    g.add_argument("--to"); g.add_argument("--line"); cut_opts(g)
    q = sub.add_parser("pull"); q.add_argument("words", nargs="+")
    sub.add_parser("list"); sub.add_parser("index")
    sub.add_parser("rebuild")
    x = sub.add_parser("drop"); x.add_argument("names", nargs="+")
    a = p.parse_args()
    {"find": cmd_find, "cut": cmd_cut, "add": cmd_add, "grab": cmd_grab, "pull": cmd_pull,
     "list": cmd_list, "index": cmd_index, "drop": cmd_drop, "rebuild": cmd_rebuild}[a.cmd](a)


if __name__ == "__main__":
    main()
