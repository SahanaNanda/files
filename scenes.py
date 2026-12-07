# scenes.py - the "movie" part: characters, who answers what, and the animated scene (HTML + CSS + JS).
# The real AI (facts, rules, search) is still in simple_qa.py. This file only decides how answers LOOK.
import base64  # to embed optional character images inside the HTML
import html    # to make text safe inside HTML
import json    # to pass text safely into JavaScript
import os      # to look for optional image files

ASSETS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")  # optional folder: assets/gojo.png ...

CHARACTERS = {  # fan-made, unofficial tribute: colors, motifs and lines are original; no official art is included
    "gojo":   {"name": "Gojo Satoru",     "emoji": "🕶️", "ini": "GS", "role": "Inference + Search",
               "domain": "INFERENCE", "fx": "gojo",   "c1": "#0a1a4a", "c2": "#5b8cff", "glow": "#7fd0ff"},
    "nanami": {"name": "Nanami Kento",    "emoji": "👔", "ini": "NK", "role": "Fact Lookup",
               "domain": "LOOKUP",    "fx": "nanami", "c1": "#2a1604", "c2": "#ff9f2e", "glow": "#ffc766"},
    "megumi": {"name": "Megumi Fushiguro", "emoji": "🐺", "ini": "MF", "role": "Eligibility Rule",
               "domain": "ELIGIBILITY", "fx": "megumi", "c1": "#070d24", "c2": "#3a5bd9", "glow": "#6f8cff"},
    "shoko":  {"name": "Shoko Ieiri",     "emoji": "🩺", "ini": "SI", "role": "Records and Lists",
               "domain": "RECORDS",   "fx": "shoko",  "c1": "#062a24", "c2": "#2ed3a8", "glow": "#7ff0cf"},
    "geto":   {"name": "Geto Suguru",     "emoji": "🌀", "ini": "GS", "role": "Honest Refusal",
               "domain": "UNKNOWN",   "fx": "geto",   "c1": "#1a0a2a", "c2": "#8a3ffc", "glow": "#b266ff"},
}

FLAVOR = {  # a short in-character intro line before the real answer (original wording)
    "gojo":   ["Relax. Even the hard ones take me a second.", "Leave it to me. I'll connect all the dots.",
               "A whole chain of courses? Child's play."],
    "nanami": ["Let's keep this efficient. I don't do overtime.", "A simple fact. Here it is.",
               "Understood. Short and precise."],
    "megumi": ["Let me check the rules before you enrol.", "Prerequisites matter. Here is where you stand.",
               "Don't register blindly. Look at this."],
    "shoko":  ["Let me pull up the records for you.", "Here's the list. Take care of yourself, too.",
               "Checking the files. One moment."],
    "geto":   ["That isn't in my collection.", "I can't claim what I don't hold.",
               "No record of that. I won't invent one."],
}


def pick_character(question, reply):  # decide who answers (display only; the answer itself comes from simple_qa.py)
    q = question.lower()
    if reply.startswith("I don't know"):  # the system refused to guess
        return "geto"
    if ("can i take" in q or "could i take" in q) and not q.startswith("what"):  # eligibility rule ("What can I take...?" is a different question)
        return "megumi"
    if (" all " in " " + q + " " and "prereq" in q) or ("prerequisite" in q and q.startswith("is ")) \
            or (q.startswith("which") and "require" in q) or ("total" in q and "credit" in q) \
            or "lead" in q or "what can i take" in q or ("needed" in q and q.startswith("is ")):
        return "gojo"  # inference + graph search
    if q.startswith("which") or q.startswith("list") or "courses" in q:  # list questions
        return "shoko"
    return "nanami"  # simple lookups


def flavor_for(key, question):  # pick one of the character's lines, the same one every time for the same question
    lines = FLAVOR[key]
    return lines[sum(ord(ch) for ch in question) % len(lines)]


def portrait_html(key):  # an optional image if the student added one, otherwise an emoji portrait
    for ext in ("png", "jpg", "jpeg", "webp"):
        path = os.path.join(ASSETS, key + "." + ext)
        if os.path.exists(path):
            with open(path, "rb") as f:
                data = base64.b64encode(f.read()).decode()
            mime = "jpeg" if ext in ("jpg", "jpeg") else ext
            return f'<img src="data:image/{mime};base64,{data}" alt="">'
    c = CHARACTERS[key]
    return f'<div class="emoji">{c["emoji"]}</div><div class="ini">{c["ini"]}</div>'


def js_text(text):  # turn text into a safe JavaScript string
    return json.dumps(text).replace("</", "<\\/")


TEMPLATE = """
<!DOCTYPE html><html><head><meta charset="utf-8"><style>
*{box-sizing:border-box;margin:0;padding:0}
html,body{height:100%;background:transparent;font-family:'Trebuchet MS','Segoe UI',Arial,sans-serif}
.stage{position:relative;height:100vh;border-radius:14px;overflow:hidden;background:#05050a;color:#fff;
  --c1:__C1__;--c2:__C2__;--glow:__GLOW__}
.bg{position:absolute;inset:0;background:radial-gradient(circle at 24% 55%,var(--c2) 0%,transparent 48%),
  linear-gradient(120deg,var(--c1),#06060d 70%);opacity:.9;animation:breathe 5s ease-in-out infinite alternate}
.rays{position:absolute;inset:-60%;background:repeating-conic-gradient(from 0deg,rgba(255,255,255,.075) 0 1.4deg,
  transparent 1.4deg 7deg);animation:spin 45s linear infinite}
.fx{position:absolute;inset:0;pointer-events:none}
.fx-gojo::before,.fx-gojo::after{content:"";position:absolute;border-radius:50%;filter:blur(2px);animation:pulse 2.2s ease-in-out infinite alternate}
.fx-gojo::before{width:120px;height:120px;left:9%;top:24%;background:radial-gradient(circle,#fff 0,#6fc3ff 35%,transparent 70%)}
.fx-gojo::after{width:90px;height:90px;left:30%;top:42%;background:radial-gradient(circle,#fff 0,#c46bff 35%,transparent 70%);animation-delay:.6s}
.fx-geto{background:conic-gradient(from 0deg at 25% 55%,transparent,rgba(138,63,252,.35),transparent,rgba(60,0,110,.4),transparent);animation:spin2 12s linear infinite}
.fx-nanami{background:linear-gradient(105deg,transparent 69.4%,rgba(255,200,90,.95) 70%,transparent 70.7%),
  linear-gradient(105deg,rgba(255,160,40,.12) 0 70%,transparent 70%);animation:flicker 3s ease-in-out infinite}
.fx-shoko::before,.fx-shoko::after{content:"";position:absolute;background:rgba(127,240,207,.16);left:14%;top:30%;animation:pulse 3s ease-in-out infinite alternate}
.fx-shoko::before{width:150px;height:44px;transform:translate(0,53px)}
.fx-shoko::after{width:44px;height:150px;transform:translate(53px,0)}
.fx-megumi{background:repeating-radial-gradient(circle at 24% 58%,rgba(90,130,255,0) 0 20px,rgba(90,130,255,.22) 24px,rgba(90,130,255,0) 30px);animation:breathe 3s ease-in-out infinite alternate}
.vig{position:absolute;inset:0;background:radial-gradient(ellipse at center,transparent 52%,rgba(0,0,0,.78));pointer-events:none;z-index:3}
.bar{position:absolute;left:0;right:0;background:#000;z-index:6;display:flex;align-items:center;justify-content:space-between;
  padding:0 14px;font:600 11px 'Courier New',monospace;letter-spacing:2px;color:#cfd2ff}
.top{top:0;height:38px;animation:barTop .8s ease-out}
.bottom{bottom:0;height:42px;animation:barBot .8s ease-out}
.rec{color:#ff4d6d}.rec b{animation:blink 1s steps(2) infinite}
.replay{cursor:pointer;color:var(--glow)}
.q{position:absolute;top:50px;left:14px;right:14px;z-index:5;background:rgba(0,0,0,.5);border-left:4px solid var(--glow);
  padding:6px 10px;font-size:13px;opacity:0;animation:fadein .5s 1.7s forwards}
.q span{color:var(--glow);font-weight:700;margin-right:6px}
.ghost{position:absolute;right:4%;top:104px;font-size:60px;font-weight:900;letter-spacing:6px;color:transparent;
  -webkit-text-stroke:1.5px rgba(255,255,255,.28);transform:rotate(-5deg);z-index:2;opacity:0;animation:ghostin 1s 1.8s forwards}
.char{position:absolute;left:5%;top:98px;z-index:4;text-align:center;transform:translateX(-160%);
  animation:slidein .8s cubic-bezier(.2,1.3,.4,1) 1.5s forwards}
.portrait{width:150px;height:150px;border-radius:50%;overflow:hidden;position:relative;margin:0 auto;
  background:radial-gradient(circle at 35% 30%,var(--c2),var(--c1));border:3px solid var(--glow);
  box-shadow:0 0 28px var(--glow),inset 0 0 22px rgba(0,0,0,.5);display:flex;align-items:center;justify-content:center}
.portrait img{width:100%;height:100%;object-fit:cover;object-position:center 20%}
.emoji{font-size:70px;filter:drop-shadow(0 4px 6px rgba(0,0,0,.6));animation:float 3s ease-in-out infinite alternate}
.ini{position:absolute;bottom:10px;left:50%;transform:translateX(-50%);font-weight:900;font-size:13px;letter-spacing:2px;color:var(--glow);opacity:.9}
.plate{margin-top:10px;background:linear-gradient(90deg,transparent,rgba(0,0,0,.75),transparent);padding:4px 18px}
.plate b{display:block;font-size:17px;letter-spacing:1px;text-shadow:0 0 10px var(--glow)}
.plate small{font-size:11px;letter-spacing:2px;color:var(--glow);text-transform:uppercase}
.subs{position:absolute;left:50%;transform:translateX(-50%);bottom:52px;width:92%;min-height:72px;max-height:46%;overflow:auto;
  background:rgba(0,0,0,.62);border:1px solid rgba(255,255,255,.2);border-radius:10px;padding:10px 14px;
  font-size:16px;line-height:1.4;z-index:7;opacity:0;animation:fadein .4s 2.1s forwards}
.spk{color:var(--glow);font-weight:800;margin-right:8px}
#sub.flavor{font-style:italic;color:#e8e8ff}
.cur{display:inline-block;width:8px;height:1em;background:var(--glow);vertical-align:-2px;margin-left:2px;animation:blink .8s steps(2) infinite}
.card{position:absolute;inset:0;background:#000;z-index:9;display:flex;flex-direction:column;align-items:center;
  justify-content:center;animation:cardout .6s 1.5s forwards}
.t1{font:600 12px 'Courier New',monospace;letter-spacing:10px;color:var(--glow);animation:fadein .6s .1s both}
.t2{font-size:28px;font-weight:900;letter-spacing:4px;margin-top:10px;text-shadow:0 0 18px var(--glow);animation:fadein .8s .4s both;text-align:center;padding:0 12px}
@keyframes spin{to{transform:rotate(360deg)}}@keyframes spin2{to{filter:hue-rotate(40deg)}}
@keyframes breathe{from{opacity:.65}to{opacity:1}}
@keyframes pulse{from{transform:scale(.85);opacity:.7}to{transform:scale(1.15);opacity:1}}
@keyframes flicker{0%,100%{opacity:1}50%{opacity:.7}}
@keyframes float{from{transform:translateY(-3px)}to{transform:translateY(4px)}}
@keyframes blink{50%{opacity:0}}
@keyframes fadein{from{opacity:0}to{opacity:1}}
@keyframes ghostin{from{opacity:0;transform:translateX(40px) rotate(-5deg)}to{opacity:1;transform:translateX(0) rotate(-5deg)}}
@keyframes slidein{to{transform:translateX(0)}}
@keyframes cardout{to{opacity:0;visibility:hidden}}
@keyframes barTop{from{transform:translateY(-100%)}}
@keyframes barBot{from{transform:translateY(100%)}}
@media (max-width:540px){.portrait{width:100px;height:100px}.emoji{font-size:46px}.ghost{display:none}
  .subs{font-size:13px}.plate b{font-size:14px}.t2{font-size:20px}.q{font-size:11px}}
@media (prefers-reduced-motion:reduce){*{animation-duration:.01s!important;animation-delay:0s!important}}
</style></head><body>
<div class="stage">
  <div class="bg"></div><div class="rays"></div><div class="fx fx-__FX__"></div><div class="vig"></div>
  <div class="bar top"><span class="rec"><b>●</b> REC</span><span>SCENE __NO__</span><span id="tc">00:00:00</span></div>
  <div class="q"><span>🎬 Q</span>__QUESTION__</div>
  <div class="ghost">__DOMAIN__</div>
  <div class="char"><div class="portrait">__PORTRAIT__</div>
    <div class="plate"><b>__NAME__</b><small>__ROLE__</small></div></div>
  <div class="subs"><span class="spk">__NAME__:</span><span id="sub"></span><span class="cur"></span></div>
  <div class="bar bottom"><span>A FAN-MADE SCREENING</span><span class="replay" onclick="location.reload()">↻ REPLAY</span></div>
  <div class="card"><div class="t1">__CARDTOP__</div><div class="t2">__CARDTITLE__</div></div>
</div>
<script>
const FLAVOR = __FLAVOR__, ANSWER = __ANSWER__;
const sub = document.getElementById('sub');
function type(text, cls, speed, done) {
  sub.className = cls; let i = 0;
  (function step() {
    if (i <= text.length) { sub.textContent = text.slice(0, i++); setTimeout(step, speed); }
    else if (done) { setTimeout(done, 750); }
  })();
}
setTimeout(function () {
  if (FLAVOR) { type(FLAVOR, 'flavor', 26, function () { type(ANSWER, 'answer', 15); }); }
  else { type(ANSWER, 'answer', 15); }
}, 2100);
let s = 0; const tc = document.getElementById('tc');
setInterval(function () { s++; tc.textContent = '00:' + String(Math.floor(s / 60)).padStart(2, '0') + ':' + String(s % 60).padStart(2, '0'); }, 1000);
</script></body></html>
"""


def scene_html(key, question, answer, scene_no, flavor=None, card_title=None):  # build one animated movie scene
    c = CHARACTERS[key]
    out = TEMPLATE
    for token, value in {
        "__C1__": c["c1"], "__C2__": c["c2"], "__GLOW__": c["glow"], "__FX__": c["fx"],
        "__NO__": f"{scene_no:02d}", "__QUESTION__": html.escape(question), "__DOMAIN__": c["domain"],
        "__PORTRAIT__": portrait_html(key), "__NAME__": html.escape(c["name"]), "__ROLE__": c["role"],
        "__CARDTOP__": f"SCENE {scene_no:02d}", "__CARDTITLE__": html.escape(card_title or c["domain"]),
        "__FLAVOR__": js_text(flavor) if flavor else "null", "__ANSWER__": js_text(answer),
    }.items():
        out = out.replace(token, value)
    return out


def reel_card_html(key, question, answer, scene_no):  # a small static card for the film reel of past scenes
    c = CHARACTERS[key]
    return (f'<div style="border-left:5px solid {c["glow"]};background:#161628;border-radius:10px;padding:8px 12px;margin:8px 0">'
            f'<div style="font-size:12px;color:{c["glow"]};letter-spacing:1px">SCENE {scene_no:02d} · {c["emoji"]} {html.escape(c["name"])}</div>'
            f'<div style="font-size:13px;opacity:.8;margin:2px 0">🎬 {html.escape(question)}</div>'
            f'<div style="font-size:14px">{html.escape(answer)}</div></div>')
