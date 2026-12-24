"""Build index.html: a browse page for the pack (search, tag filters, sort, play, download, copy the line).

    python -P njfreact/page.py

The page is one file that sits beside clips/ and thumbs/, so it works opened straight from a clone or a
downloaded zip (double-click index.html). Only clips that are committed in the pack's git are listed, so
clips still waiting for a yes never show.
"""
import json
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import react as R  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))

# the mood tags (from reactions.json) and what people might type when they want one
MOODS = {
    "shut-up": ("Shut up", "stfu shut up be quiet quiet silence"),
    "insult": ("Insult", "idiot dumb stupid moron loser roast"),
    "dismiss": ("Don't care", "who cares idc whatever dismiss cope nobody"),
    "disbelief": ("Disbelief", "wtf crazy insane huh what really"),
    "annoyed": ("Annoyed", "stop enough tired sick break annoying"),
    "sarcasm": ("Sarcasm", "lol sure hilarious funny mind blown"),
    "told-you": ("Told you", "am i wrong right told you"),
    "relief": ("Relief", "glad finally gone good riddance"),
    "funny": ("Funny", "lol funny hilarious laugh"),
    "agree": ("Agree", "yes true right correct exactly facts based"),
    "question": ("Questions", "why what how huh explain"),
    "hype": ("Hype", "lets go fire win hype amazing"),
    "thanks": ("Thanks", "thank you thanks appreciate good job"),
    "faith": ("Religious", "god jesus christ pray prayer church bless christian faith religion religious amen"),
}


def small_thumbs(names):
    from PIL import Image
    out = os.path.join(HERE, "t"); os.makedirs(out, exist_ok=True)
    for n in names:
        src, dst = os.path.join(HERE, "thumbs", n + ".jpg"), os.path.join(out, n + ".webp")
        if os.path.isfile(src) and (not os.path.isfile(dst) or os.path.getmtime(dst) < os.path.getmtime(src)):
            Image.open(src).convert("RGB").resize((320, 180), Image.LANCZOS).save(dst, "WEBP", quality=72, method=6)


def committed():
    out = subprocess.run(["git", "-C", HERE, "ls-files", "clips"], capture_output=True, text=True).stdout
    return {os.path.splitext(os.path.basename(p))[0] for p in out.split()}


def tags_for(r):
    line = r["line"].lower()
    t = list(r["tags"]) or (["funny"] if "funny" in line or "hilarious" in line else [])
    extra = []
    if re.search(r"fuck|retard|pussy|shit|bitch|penis|dick|cunt|whore", line):
        extra.append("explicit")
    else:
        extra.append("clean")
    if line.rstrip().endswith("?") and "question" not in t:
        extra.append("question")
    if r["seconds"] <= 1.5:
        extra.append("quick")
    if r.get("vertical"):
        extra.append("vertical")
    return t, extra


def build():
    have = committed()
    rows = []
    for i, r in enumerate(json.load(open(os.path.join(HERE, "reactions.json"), encoding="utf-8"))):
        if r["name"] not in have:
            continue
        mood, extra = tags_for(r)
        words = " ".join(MOODS.get(m, ("", ""))[1] for m in mood)
        rows.append(dict(n=r["name"], l=r["line"], s=round(r["seconds"], 1), m=mood, x=extra, k=words, o=i,
                         src=R.post_url(r['source'])))
    moods = [(k, v[0], sum(k in r["m"] for r in rows)) for k, v in MOODS.items()]
    moods = [m for m in moods if m[2]]
    extras = [(k, lab, sum(k in r["x"] for r in rows)) for k, lab in
              (("clean", "Clean"), ("explicit", "Explicit"), ("quick", "Under 1.5 s"), ("vertical", "Vertical"))]
    extras = [e for e in extras if e[2]]
    small_thumbs([r["n"] for r in rows])
    html = PAGE.replace("__DATA__", json.dumps(rows)).replace("__MOODS__", json.dumps(moods)).replace("__EXTRAS__", json.dumps(extras))
    open(os.path.join(HERE, "index.html"), "w", encoding="utf-8").write(html)
    print(f"index.html: {len(rows)} clips, moods {[m[0] for m in moods]}")


PAGE = r"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>NJF Reactions</title>
<style>
:root{--bg:#0b0c10;--panel:#14161c;--tile:#191c23;--line:#262a33;--text:#eceef2;--dim:#8a909c;--red:#e0313b;--blue:#3d6df2}
*{box-sizing:border-box}html,body{margin:0;background:var(--bg);color:var(--text);font:15px/1.4 "Segoe UI",system-ui,-apple-system,sans-serif}
header{position:sticky;top:0;z-index:5;background:#0b0c10;border-bottom:1px solid var(--line)}
.bar{max-width:1320px;margin:0 auto;padding:14px 22px;display:flex;gap:14px;align-items:center}
.logo{font-weight:800;letter-spacing:.04em;font-size:19px;white-space:nowrap}.logo b{color:var(--red)}
.search{flex:1;display:flex;align-items:center;gap:10px;background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:0 14px;height:46px}
.search:focus-within{border-color:#3b4150}
.search input{flex:1;background:none;border:0;outline:0;color:var(--text);font-size:15px;height:100%}
.search svg{flex:none;opacity:.55}
select{background:var(--panel);color:var(--text);border:1px solid var(--line);border-radius:12px;height:46px;padding:0 12px;font-size:14px}
.chips{max-width:1320px;margin:0 auto;padding:0 22px 14px;display:flex;flex-wrap:wrap;gap:8px}
.chip{border:1px solid var(--line);background:var(--panel);color:var(--dim);border-radius:999px;padding:6px 13px;font-size:13px;cursor:pointer;user-select:none}
.chip span{opacity:.6;margin-left:5px}.chip:hover{color:var(--text)}
.chip.on{background:var(--red);border-color:var(--red);color:#fff}.chip.on span{opacity:.85}
.chip.x.on{background:var(--blue);border-color:var(--blue)}
.sep{width:1px;background:var(--line);margin:0 4px}
main{max-width:1320px;margin:0 auto;padding:22px}
h1{font-size:20px;margin:0 0 4px}.sub{color:var(--dim);font-size:13px;margin:0 0 18px}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:16px}
.card{content-visibility:auto;contain-intrinsic-size:auto 300px;background:var(--tile);border:1px solid var(--line);border-radius:14px;overflow:hidden;display:flex;flex-direction:column;transition:border-color .15s,transform .15s}
.card:hover{border-color:#3b4150;transform:translateY(-2px)}
.thumb{position:relative;aspect-ratio:16/9;background:#000;cursor:pointer}
.thumb img,.thumb video{position:absolute;inset:0;width:100%;height:100%;object-fit:cover}
.thumb video{opacity:0;transition:opacity .12s}.card.live .thumb video{opacity:1}
.len{position:absolute;right:8px;bottom:8px;background:rgba(0,0,0,.75);font-size:12px;padding:2px 7px;border-radius:6px}
.play{position:absolute;left:8px;bottom:8px;width:30px;height:30px;border-radius:50%;background:rgba(0,0,0,.7);display:grid;place-items:center}
.card.sound .play{background:var(--red)}
.body{padding:11px 13px 6px;flex:1}
.quote{font-weight:600;font-size:15px;margin:0 0 8px}
.tags{display:flex;flex-wrap:wrap;gap:5px}
.tag{font-size:11px;color:var(--dim);border:1px solid var(--line);border-radius:6px;padding:1px 7px;cursor:pointer}
.tag:hover{color:var(--text)}
.acts{display:flex;border-top:1px solid var(--line)}
.acts a,.acts button{flex:1;display:flex;align-items:center;justify-content:center;gap:6px;height:38px;background:none;border:0;color:var(--dim);font:13px inherit;cursor:pointer;text-decoration:none}
.acts a+button,.acts button+button,.acts button+a,.acts a+a{border-left:1px solid var(--line)}
.acts a:hover,.acts button:hover{color:var(--text);background:#1f232b}
.empty{color:var(--dim);padding:40px 0;text-align:center;display:none}
.toast{position:fixed;left:50%;bottom:26px;transform:translateX(-50%) translateY(20px);opacity:0;background:#fff;color:#000;padding:9px 16px;border-radius:10px;font-weight:600;font-size:14px;transition:.2s;pointer-events:none}
.toast.on{opacity:1;transform:translateX(-50%)}
@media(max-width:640px){header{position:static}.chips{flex-wrap:nowrap;overflow-x:auto;scrollbar-width:none}.chips::-webkit-scrollbar{display:none}.chips>*{flex:none}.bar{flex-wrap:wrap}.logo{width:100%}.grid{grid-template-columns:repeat(auto-fill,minmax(160px,1fr));gap:10px}}
</style></head><body>
<header>
 <div class="bar">
  <div class="logo">NJF <b>REACTIONS</b></div>
  <label class="search"><svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg>
   <input id="q" placeholder="Search what he says, or a mood: idiot, who cares, wtf..." autocomplete="off" autofocus></label>
  <select id="sort"><option value="new">Newest</option><option value="az">A to Z</option><option value="short">Shortest</option><option value="long">Longest</option></select>
 </div>
 <div class="chips" id="chips"></div>
</header>
<main>
 <h1 id="count"></h1><p class="sub">Hover to preview, click to play with sound. Download saves the clip, Copy copies the line.</p>
 <div class="grid" id="grid"></div><div class="empty" id="empty">Nothing matches. Try another word or clear the filters.</div>
</main>
<div class="toast" id="toast"></div>
<script>
const DATA=__DATA__, MOODS=__MOODS__, EXTRAS=__EXTRAS__;
const LABEL=Object.fromEntries([...MOODS,...EXTRAS].map(m=>[m[0],m[1]]));
const on=new Set(), $=id=>document.getElementById(id);
const ICON={dl:'<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 4v11m0 0-4-4m4 4 4-4M5 20h14"/></svg>',
 cp:'<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="9" y="9" width="11" height="11" rx="2"/><path d="M5 15V5a2 2 0 0 1 2-2h8"/></svg>',
 src:'<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M14 4h6v6M20 4l-9 9M18 14v5a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V7a1 1 0 0 1 1-1h5"/></svg>',
 play:'<svg width="12" height="12" viewBox="0 0 24 24" fill="#fff"><path d="M7 4v16l13-8z"/></svg>'};
function chips(){
 const c=$("chips"); c.innerHTML="";
 const add=(k,lab,n,x)=>{const e=document.createElement("div");e.className="chip"+(x?" x":"")+(on.has(k)?" on":"");e.innerHTML=lab+"<span>"+n+"</span>";e.onclick=()=>{on.has(k)?on.delete(k):on.add(k);chips();draw()};c.appendChild(e)};
 const all=document.createElement("div");all.className="chip"+(on.size?"":" on");all.innerHTML="All<span>"+DATA.length+"</span>";all.onclick=()=>{on.clear();chips();draw()};c.appendChild(all);
 MOODS.forEach(m=>add(m[0],m[1],m[2],0));
 const s=document.createElement("div");s.className="sep";c.appendChild(s);
 EXTRAS.forEach(m=>add(m[0],m[1],m[2],1));
}
function match(r,q){
 const moods=[...on].filter(k=>MOODS.some(m=>m[0]==k)), ex=[...on].filter(k=>!MOODS.some(m=>m[0]==k));
 if(moods.length&&!moods.some(k=>r.m.includes(k)))return false;
 if(ex.some(k=>!r.x.includes(k)))return false;
 if(!q.length)return true;
 return q.every(w=>r.h.includes(w));
}
function toast(t){const e=$("toast");e.textContent=t;e.classList.add("on");clearTimeout(e._t);e._t=setTimeout(()=>e.classList.remove("on"),1300)}
let playing=null;
const VID=document.createElement("video");VID.playsInline=true;VID.muted=true;VID.preload="auto";
function stop(){if(playing){const v=VID;v.pause();playing.classList.remove("live","sound");playing=null}}
function card(r){
 const d=document.createElement("div");d.className="card";
 d.innerHTML=`<div class="thumb"><img loading="lazy" decoding="async" width="320" height="180" src="t/${r.n}.webp" alt="">
  <div class="play">${ICON.play}</div><div class="len">${r.s.toFixed(1)} s</div></div>
  <div class="body"><p class="quote">&ldquo;${r.l}&rdquo;</p><div class="tags">${[...r.m,...r.x].map(t=>`<span class="tag" data-t="${t}">${LABEL[t]||t}</span>`).join("")}</div></div>
  <div class="acts"><a href="clips/${r.n}.mp4" download="${r.n}.mp4">${ICON.dl}Download</a><button class="cp">${ICON.cp}Copy</button>${r.src?`<a href="${r.src}" target="_blank" rel="noopener" title="The post it came from">${ICON.src}</a>`:""}</div>`;
 const th=d.querySelector(".thumb"), v=VID;
 const tk=k=>{if(window.goatcounter&&goatcounter.count)goatcounter.count({path:k+"/"+r.n,title:r.l,event:true})};
 d.querySelector(".acts a[download]").addEventListener("click",()=>tk("download"));
 const take=()=>{if(v.parentNode!==th){v.removeAttribute("src");v.src="clips/"+r.n+".mp4";th.insertBefore(v,th.children[1]);v.onended=end}};
 th.onmouseenter=()=>{if(playing&&playing!==d)stop();if(!d.classList.contains("sound")){take();v.muted=true;v.loop=true;v.play().catch(()=>{});d.classList.add("live");playing=d}};
 th.onmouseleave=()=>{if(!d.classList.contains("sound"))stop()};
 th.onclick=()=>{tk("play");if(playing&&playing!==d)stop();take();v.loop=false;v.muted=false;v.currentTime=0;v.play().catch(()=>{});d.classList.add("live","sound");playing=d};
 const end=()=>{d.classList.remove("sound");if(!th.matches(":hover"))stop();else{v.muted=true;v.loop=true;v.play().catch(()=>{})}};
 d.querySelector(".cp").onclick=()=>{tk("copy");navigator.clipboard.writeText(r.l).then(()=>toast("Copied: "+r.l),()=>toast(r.l))};
 d.querySelectorAll(".tag").forEach(t=>t.onclick=()=>{on.clear();on.add(t.dataset.t);chips();draw();scrollTo({top:0,behavior:"smooth"})});
 return d;
}
DATA.forEach(r=>r.h=(r.l+" "+r.n.replace(/-/g," ")+" "+r.m.join(" ")+" "+r.k+" "+r.x.join(" ")).toLowerCase().replace(/[^a-z0-9 ]/g,""));
const norm=t=>t.toLowerCase().replace(/[^a-z0-9 ]/g,"").replace(/\s+/g," ").trim();
DATA.forEach(r=>{r.L=norm(r.l);r.W=r.L.split(" ");r.N=norm(r.n.replace(/-/g," "))});
function score(r,q){                  // what he says counts most; mood words only break ties
 const ph=q.join(" ");let sc=0;
 if(r.L==ph)sc+=400; else if((" "+r.L+" ").includes(" "+ph+" "))sc+=200; else if(r.L.includes(ph))sc+=100;
 for(const w of q){
  if(r.W.includes(w))sc+=30; else if(r.W.some(x=>x.startsWith(w)))sc+=15; else if(r.L.includes(w))sc+=6;
  else if(r.N.includes(w))sc+=3; else sc+=1;
 }
 return sc-r.W.length*0.5;            // shorter lines first among equals
}
const CARDS=new Map(), get=r=>CARDS.get(r.n)||(CARDS.set(r.n,card(r)),CARDS.get(r.n));
const PAGE=48; let ROWS=[], shown=0;
function more(){const g=$("grid"), f=document.createDocumentFragment();ROWS.slice(shown,shown+PAGE).forEach(r=>f.appendChild(get(r)));shown+=PAGE;g.appendChild(f)}
function draw(){
 stop();
 const q=$("q").value.toLowerCase().replace(/[^a-z0-9 ]/g,"").split(/\s+/).filter(Boolean), s=$("sort").value;
 let rows=DATA.filter(r=>match(r,q));
 const by=s=="az"?(a,b)=>a.l.localeCompare(b.l):s=="short"?(a,b)=>a.s-b.s:s=="long"?(a,b)=>b.s-a.s:(a,b)=>b.o-a.o;
 if(q.length){rows.forEach(r=>r._s=score(r,q));rows.sort((a,b)=>(b._s-a._s)||by(a,b))}else rows.sort(by);
 ROWS=rows;shown=0;$("grid").replaceChildren();more();
 $("count").textContent=`Reactions (${rows.length}${rows.length<DATA.length?" of "+DATA.length:""})`;
 $("empty").style.display=rows.length?"none":"block";
}
let T;$("q").oninput=()=>{clearTimeout(T);T=setTimeout(draw,90)};
const sent=document.createElement("div");sent.style.height="1px";$("grid").after(sent);
new IntersectionObserver(e=>{if(e[0].isIntersecting&&shown<ROWS.length)more()},{rootMargin:"1200px"}).observe(sent);$("sort").onchange=draw;
document.addEventListener("keydown",e=>{if(e.key=="/"&&document.activeElement!==$("q")){e.preventDefault();$("q").focus()}if(e.key=="Escape"){$("q").value="";on.clear();chips();draw()}});
chips();draw();
</script>
<script data-goatcounter="https://njfreactions.goatcounter.com/count" async src="//gc.zgo.at/count.js"></script>
</body></html>
"""

if __name__ == "__main__":
    build()
