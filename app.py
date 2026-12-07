# Cinematic Streamlit website for the Course Catalog Question Answering System
# The AI (facts + rules + search) lives in simple_qa.py. The movie look lives in scenes.py. This file glues them together.
import inspect  # lets us check which features this version of Streamlit has
import streamlit as st  # turns this Python file into a web page

st.set_page_config(page_title="Course Catalog Cinema", page_icon="🎬", layout="centered")  # tab title and icon

try:  # load our own files; if one is missing, explain it on the page instead of crashing
    import simple_qa as qa  # our question-answering code
    import scenes  # characters and the animated scene builder
except Exception as error:  # something is missing or broken
    st.error(f"Could not load a project file: {error}")  # show the real error message
    st.info("Check that app.py, simple_qa.py, scenes.py and course_catalog.txt are all in the TOP level of the repository.")
    st.stop()  # stop here so the rest of the page does not crash

# Older Streamlit versions use use_container_width=True, newer ones use width="stretch". Pick the one that exists.
STRETCH = {"width": "stretch"} if "width" in inspect.signature(st.button).parameters else {"use_container_width": True}


def show_scene(scene):  # show the animated scene with whichever method this Streamlit version supports
    if hasattr(st, "iframe"):  # newest Streamlit
        st.iframe(scene.strip(), height=500)
    else:  # older Streamlit
        import streamlit.components.v1 as components
        components.html(scene.strip(), height=500)


@st.cache_resource  # build the knowledge base only once
def load_kb():
    qa.build_knowledge_base()  # read course_catalog.txt and fill the facts
    return len(qa.FACTS), len(qa.all_courses())  # counts to show on the page


facts, courses = load_kb()  # build (or reuse) the knowledge base

st.markdown("""
<style>
.title {text-align:center;font-size:2rem;font-weight:900;letter-spacing:3px;margin:0;
        background:linear-gradient(90deg,#7fd0ff,#b266ff,#ffc766);-webkit-background-clip:text;
        background-clip:text;color:transparent;}
.sub {text-align:center;font-size:.8rem;letter-spacing:4px;color:#a9acd6;margin-bottom:10px;}
</style>
<div class="title">🎬 COURSE CATALOG CINEMA</div>
<div class="sub">ASK A QUESTION · WATCH THE SCENE</div>
""", unsafe_allow_html=True)

# ---------------------------------------------------------------- memory of past scenes
if "history" not in st.session_state:  # list of (question, answer, character)
    st.session_state.history = []


def ask(question):  # called when an example button is tapped
    st.session_state.pending = question


typed = st.chat_input("Ask a question about the courses... 🎞️")  # input bar pinned at the bottom
question = typed or st.session_state.pop("pending", None)  # a typed question or a tapped example

if question and question.strip():  # a new question arrived
    reply = qa.answer(question)  # the real AI work happens here
    st.session_state.history.append((question, reply, scenes.pick_character(question, reply)))

# ---------------------------------------------------------------- the main scene
if st.session_state.history:  # show the newest scene
    q, a, who = st.session_state.history[-1]
    html_scene = scenes.scene_html(who, q, a, len(st.session_state.history), scenes.flavor_for(who, q))
else:  # opening scene before any question
    html_scene = scenes.scene_html(
        "gojo", "Ask me anything about the courses!",
        f"Welcome to the course catalog. I know {facts} facts about {courses} courses. "
        "Tap an example below, or type your own question.",
        0, None, "OPENING SCENE")
show_scene(html_scene)  # show the animated scene

# ---------------------------------------------------------------- example buttons
st.caption("🎟️ Tap a scene to start:")
EXAMPLES = [
    ("🕶️ All prerequisites of Machine Learning", "What are all the prerequisites of Machine Learning?"),
    ("🐺 Can I take CS301 after CS201?", "Can I take CS301 if I have completed CS201?"),
    ("👔 Who teaches Databases?", "Who teaches Databases?"),
    ("🩺 Courses worth 4 credits", "Which courses have 4 credits?"),
    ("🕶️ Is CS101 needed for CS401?", "Is CS101 a prerequisite for CS401?"),
    ("🌀 Ask about CS999", "What is the prerequisite of CS999?"),
]
cols = st.columns(2)  # two columns of buttons
for i, (label, text) in enumerate(EXAMPLES):
    cols[i % 2].button(label, key=f"ex{i}", on_click=ask, args=(text,), **STRETCH)

# ---------------------------------------------------------------- the cast, film reel, extras
with st.expander("🎭 Meet the cast"):  # who answers what
    for key, c in scenes.CHARACTERS.items():
        st.markdown(f"**{c['emoji']} {c['name']}** answers: *{c['role']}*")
    st.caption("Fan-made, unofficial tribute. Characters belong to their creators. "
               "To show your own images, add files like assets/gojo.png to the repository.")

if st.session_state.history:
    with st.expander(f"🎞️ Film reel ({len(st.session_state.history)} scenes)"):  # all earlier scenes
        for n in range(len(st.session_state.history), 0, -1):
            q, a, who = st.session_state.history[n - 1]
            st.markdown(scenes.reel_card_html(who, q, a, n), unsafe_allow_html=True)
        if st.button("🧹 Clear the reel"):
            st.session_state.history = []
            st.rerun()

with st.expander("📖 Peek inside the knowledge base"):  # the facts as a table
    st.dataframe([{"subject": s, "relation": r, "object": str(o)} for (s, r, o) in qa.FACTS], **STRETCH)

with st.expander("🧪 Run the built-in tests"):  # evaluation
    if st.button("Run tests"):
        passed, rows = 0, []
        for q, must, must_not in qa.TESTS:
            reply = qa.answer(q)
            ok = all(m.lower() in reply.lower() for m in must) and not any(m.lower() in reply.lower() for m in must_not)
            passed += ok
            rows.append({"question": q, "answer": reply, "pass": "✅" if ok else "❌"})
        st.write(f"**Accuracy: {passed} / {len(qa.TESTS)}**")
        st.dataframe(rows, **STRETCH)
        if passed == len(qa.TESTS):  # all green: celebrate!
            st.balloons()
