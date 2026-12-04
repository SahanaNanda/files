# Fun Streamlit website for the Course Catalog Question Answering System
# The AI (facts + rules + search) lives in simple_qa.py. This file only adds the look and the characters.
import html  # makes answer text safe to place inside HTML
import time  # for a tiny "thinking" pause
import streamlit as st  # turns this Python file into a web page
import simple_qa as qa  # our question-answering code

st.set_page_config(page_title="Course Catalog Q&A", page_icon="🎓", layout="centered")  # tab title and icon


@st.cache_resource  # build the knowledge base only once
def load_kb():
    qa.build_knowledge_base()  # read course_catalog.txt and fill the facts
    return len(qa.FACTS), len(qa.all_courses())  # counts to show on the page


facts, courses = load_kb()  # build (or reuse) the knowledge base

# ---------------------------------------------------------------- the characters
CHARACTERS = {  # each character has an emoji, a name, a job description, and colors
    "owl":   {"emoji": "🦉", "name": "Professor Owl", "role": "inference + search", "color": "#8e6bff", "bg": "#efe9ff"},
    "fox":   {"emoji": "🦊", "name": "Advisor Fox",   "role": "eligibility rule",   "color": "#ff8a3d", "bg": "#fff0e3"},
    "robot": {"emoji": "🤖", "name": "Robo Lookup",   "role": "fact lookup",        "color": "#1fb5c9", "bg": "#e1f8fb"},
    "cat":   {"emoji": "🐱", "name": "Honest Cat",    "role": "says 'I don't know'", "color": "#ff6b9d", "bg": "#ffe4ee"},
}


def pick_character(question, reply):  # decide who answers (only for display; the real work is in simple_qa.py)
    q = question.lower()
    if reply.startswith("I don't know"):  # the system refused to guess
        return "cat"
    if "can i take" in q or "could i take" in q:  # eligibility rule
        return "fox"
    if (" all " in " " + q + " " and "prereq" in q) or ("prerequisite" in q and q.startswith("is ")) \
            or (q.startswith("which") and "require" in q) or ("total" in q and "credit" in q):
        return "owl"  # these use inference and graph search
    return "robot"  # everything else is a simple lookup


# ---------------------------------------------------------------- the look (colors and bubbles)
st.markdown("""
<style>
.banner {background: linear-gradient(120deg, #ff6b9d, #8e6bff, #1fb5c9); border-radius: 22px;
         padding: 22px 18px; text-align: center; color: white; margin-bottom: 14px;
         box-shadow: 0 6px 18px rgba(142,107,255,.35);}
.banner h1 {margin: 0; font-size: 1.9rem; color: white;}
.banner p {margin: 6px 0 0 0; opacity: .95;}
.row {display: flex; align-items: flex-end; gap: 10px; margin: 12px 0;}
.row.user {flex-direction: row-reverse;}
.avatar {min-width: 46px; height: 46px; border-radius: 50%; display: flex; align-items: center;
         justify-content: center; font-size: 26px; box-shadow: 0 2px 6px rgba(0,0,0,.15);}
.bubble {max-width: 78%; padding: 10px 14px; border-radius: 18px; border: 2px solid; line-height: 1.45;
         color: #3b2f4a; animation: pop .35s ease-out;}
.row.user .bubble {background: #ffe08a; border-color: #ffc933; border-bottom-right-radius: 4px;}
.row.bot .bubble {border-bottom-left-radius: 4px;}
.who {font-weight: 700; font-size: .85rem; margin-bottom: 3px;}
.tag {font-weight: 500; font-size: .72rem; background: rgba(255,255,255,.75); padding: 1px 8px;
      border-radius: 10px; margin-left: 4px;}
.chips {display: flex; flex-wrap: wrap; gap: 8px; justify-content: center; margin: 6px 0 14px 0;}
.chip {border-radius: 14px; padding: 4px 12px; font-size: .85rem; font-weight: 600; color: #3b2f4a; border: 2px solid;}
@keyframes pop {0% {transform: scale(.85); opacity: 0;} 100% {transform: scale(1); opacity: 1;}}
</style>
""", unsafe_allow_html=True)

st.markdown(f"""
<div class="banner"><h1>🎓 Course Catalog Q&amp;A 📚</h1>
<p>Ask a question and one of my friends will answer! ✨<br>
<small>{facts} facts · {courses} courses · rule-based AI (no NLP, no RAG)</small></p></div>
""", unsafe_allow_html=True)

chips = "".join(  # a row of colored name tags for the four characters
    f'<span class="chip" style="background:{c["bg"]};border-color:{c["color"]}">{c["emoji"]} {c["name"]}</span>'
    for c in CHARACTERS.values())
st.markdown(f'<div class="chips">{chips}</div>', unsafe_allow_html=True)

# ---------------------------------------------------------------- chat memory
if "history" not in st.session_state:  # list of (question, answer, character) so far
    st.session_state.history = []


def ask(question):  # called by the example buttons
    st.session_state.pending = question


EXAMPLES = [  # one-tap example questions (a mix so every character gets a turn)
    ("🦉 All prerequisites of Machine Learning", "What are all the prerequisites of Machine Learning?"),
    ("🦊 Can I take CS301 after CS201?", "Can I take CS301 if I have completed CS201?"),
    ("🤖 Who teaches Databases?", "Who teaches Databases?"),
    ("🐱 Tell me about CS999", "What is the prerequisite of CS999?"),
    ("🦉 Is CS101 needed for CS401?", "Is CS101 a prerequisite for CS401?"),
    ("🤖 Courses worth 4 credits", "Which courses have 4 credits?"),
]
st.caption("👇 Tap an example, or type your own question at the bottom")
cols = st.columns(2)  # two columns of buttons
for i, (label, text) in enumerate(EXAMPLES):
    cols[i % 2].button(label, key=f"ex{i}", on_click=ask, args=(text,), width="stretch")

# ---------------------------------------------------------------- handle a new question
typed = st.chat_input("Ask me about the courses... 💬")  # the input bar pinned at the bottom
question = typed or st.session_state.pop("pending", None)  # a typed question or a tapped example

if question and question.strip():
    reply = qa.answer(question)  # the real AI work happens here
    who = pick_character(question, reply)  # choose which character speaks
    with st.spinner(f'{CHARACTERS[who]["emoji"]} {CHARACTERS[who]["name"]} is thinking...'):
        time.sleep(0.6)  # tiny pause so it feels alive
    st.session_state.history.append((question, reply, who))  # remember it
    if reply.startswith("Yes"):  # celebrate a "Yes" answer
        st.toast("Yay! 🎉", icon="🎉")

# ---------------------------------------------------------------- show the conversation
if not st.session_state.history:  # greeting before any question
    o = CHARACTERS["owl"]
    st.markdown(f'<div class="row bot"><div class="avatar" style="background:{o["color"]}">{o["emoji"]}</div>'
                f'<div class="bubble" style="background:{o["bg"]};border-color:{o["color"]}">'
                f'<div class="who">{o["name"]}</div>Hello, student! 👋 Ask me anything about the courses. '
                f'I can look up facts, work out hidden prerequisites, and check if you can enrol!</div></div>',
                unsafe_allow_html=True)

for q, a, who in st.session_state.history:  # draw each message as a bubble
    c = CHARACTERS[who]
    st.markdown(
        f'<div class="row user"><div class="avatar" style="background:#ffc933">🧑‍🎓</div>'
        f'<div class="bubble">{html.escape(q)}</div></div>'
        f'<div class="row bot"><div class="avatar" style="background:{c["color"]}">{c["emoji"]}</div>'
        f'<div class="bubble" style="background:{c["bg"]};border-color:{c["color"]}">'
        f'<div class="who">{c["name"]} <span class="tag">{c["role"]}</span></div>{html.escape(a)}</div></div>',
        unsafe_allow_html=True)

if st.session_state.history and st.button("🧹 Clear chat"):  # start over
    st.session_state.history = []
    st.rerun()

# ---------------------------------------------------------------- extras
with st.expander("📖 Peek inside the knowledge base"):  # the facts as a table
    st.dataframe([{"subject": s, "relation": r, "object": str(o)} for (s, r, o) in qa.FACTS], width="stretch")

with st.expander("🧪 Run the built-in tests"):  # evaluation
    if st.button("Run tests"):
        passed, rows = 0, []
        for q, must, must_not in qa.TESTS:
            reply = qa.answer(q)
            ok = all(m.lower() in reply.lower() for m in must) and not any(m.lower() in reply.lower() for m in must_not)
            passed += ok
            rows.append({"question": q, "answer": reply, "pass": "✅" if ok else "❌"})
        st.write(f"**Accuracy: {passed} / {len(qa.TESTS)}**")
        st.dataframe(rows, width="stretch")
        if passed == len(qa.TESTS):  # all green: celebrate!
            st.balloons()
