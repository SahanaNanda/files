# Streamlit website for the Course Catalog Question Answering System
import streamlit as st  # the library that turns this Python file into a web page
import simple_qa as qa  # our own question-answering code (the file you already wrote)

st.set_page_config(page_title="Course Catalog Q&A", page_icon="🎓")  # browser tab title and icon


@st.cache_resource  # run this only once and remember the result (the knowledge base is built once)
def load_kb():
    qa.build_knowledge_base()  # read course_catalog.txt and fill the facts
    return len(qa.FACTS), len(qa.all_courses())  # return the counts to show on the page


facts, courses = load_kb()  # build (or reuse) the knowledge base

st.title("🎓 Course Catalog Question Answering")  # big heading
st.caption(f"Knowledge base: {facts} facts about {courses} courses. Rule-based AI: no NLP, no RAG.")  # small text

EXAMPLES = [  # one-tap example questions
    "What are all the prerequisites of Machine Learning?",
    "Can I take CS301 if I have completed CS201?",
    "Is CS101 a prerequisite for CS401?",
    "Which courses does Dr. Rao teach?",
    "What is the prerequisite of CS999?",
]

if "question" not in st.session_state:  # remember the text box value between clicks
    st.session_state.question = ""

st.write("Try an example:")  # label
for example in EXAMPLES:  # one button per example
    if st.button(example, width="stretch"):  # if the button was pressed...
        st.session_state.question = example  # ...put that question in the text box

question = st.text_input("Or type your own question:", key="question")  # the input box

if question.strip():  # only answer when something was typed
    st.success(qa.answer(question))  # show the answer in a green box

with st.expander("Show the knowledge base (all facts)"):  # collapsible section
    st.dataframe(  # show the facts as a table
        [{"subject": s, "relation": r, "object": str(o)} for (s, r, o) in qa.FACTS],
        width="stretch",
    )

with st.expander("Run the built-in tests"):  # collapsible section
    if st.button("Run tests"):  # button to start the evaluation
        passed = 0  # count of passed tests
        rows = []  # table rows to display
        for q, must, must_not in qa.TESTS:  # go through every test
            reply = qa.answer(q)  # ask the system
            ok = all(m.lower() in reply.lower() for m in must) and not any(m.lower() in reply.lower() for m in must_not)
            passed += ok  # count it if it passed
            rows.append({"question": q, "answer": reply, "pass": "✅" if ok else "❌"})
        st.write(f"**Accuracy: {passed} / {len(qa.TESTS)}**")  # show the score
        st.dataframe(rows, width="stretch")  # show every test result
