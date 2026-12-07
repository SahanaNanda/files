# =====================================================================
#  SIMPLE DOCUMENT QUESTION ANSWERING SYSTEM  (no NLP, no RAG)
#  Run:  python simple_qa.py          -> ask questions
#        python simple_qa.py --eval   -> run the tests
# =====================================================================
import sys  # lets us read what the user typed after the program name (e.g. --eval)
import os  # lets us build a file path that works from any folder

FILE_NAME = os.path.join(os.path.dirname(os.path.abspath(__file__)), "course_catalog.txt")  # the catalog, found next to this file

# ---------------------------------------------------------------------
# PART 1: BUILD THE KNOWLEDGE BASE (turn the document into facts)
# ---------------------------------------------------------------------
FACTS = []   # the knowledge base: a list of facts written as (subject, relation, object)
TITLES = {}  # a small dictionary that maps a lowercase title to its code, e.g. "algorithms" -> "CS201"
ALIASES = {}  # nicknames made from the first letters of a title, e.g. "ml" = "CS401" (Machine Learning)
SMALL_WORDS = ["to", "of", "and", "the", "a", "an"]  # words ignored when making a nickname

def build_knowledge_base():  # reads the document and fills FACTS, TITLES and ALIASES
    FACTS.clear()  # start from an empty list so building twice never creates duplicate facts
    TITLES.clear()  # same for the titles dictionary
    ALIASES.clear()  # and for the nicknames
    with open(FILE_NAME, encoding="utf-8-sig") as f:  # open the catalog (utf-8-sig also copes with a hidden BOM added by Notepad)
        for line in f:  # go through the document one line at a time
            line = line.strip()  # remove spaces and the newline at both ends of the line
            if line == "" or line.startswith("#"):  # if the line is empty or is a comment...
                continue  # ...skip it and move to the next line
            record = {}  # a dictionary to hold this one course, e.g. {"Course": "CS101", ...}
            for part in line.split("|"):  # cut the line at every "|" so we get "Course: CS101", "Title: ..." etc.
                key, value = part.split(":", 1)  # cut each part at the FIRST ":" into a label and its value
                record[key.strip()] = value.strip()  # store it, cleaning spaces, e.g. record["Credits"] = "3"
            code = record["Course"]  # shortcut: the course code, e.g. "CS101"
            FACTS.append((code, "title", record["Title"]))  # add fact: (CS101, title, Introduction to Programming)
            FACTS.append((code, "credits", int(record["Credits"])))  # add fact with credits turned into a number
            FACTS.append((code, "instructor", record["Instructor"]))  # add fact: who teaches it
            FACTS.append((code, "semester", record["Semester"]))  # add fact: Fall or Spring
            if record["Prereq"].lower() != "none":  # only add prerequisite facts if the course has some
                for p in record["Prereq"].split(";"):  # several prerequisites are separated by ";"
                    FACTS.append((code, "requires", p.strip()))  # add fact: (CS201, requires, CS102)
            TITLES[record["Title"].lower()] = code  # remember the title so we can find courses by name later
            TITLES[record["Title"].lower().rstrip("s")] = code  # also the singular form, e.g. "database" for "databases"
            words = [w for w in record["Title"].lower().split() if w not in SMALL_WORDS and len(w) > 1]  # meaningful words of the title
            if len(words) >= 2:  # a nickname only makes sense for titles with two or more words
                ALIASES["".join(w[0] for w in words)] = code  # e.g. "Machine Learning" -> "ml"

# ---------------------------------------------------------------------
# PART 2: SMALL HELPER FUNCTIONS FOR READING THE KNOWLEDGE BASE
# ---------------------------------------------------------------------
def get(subject, relation):  # "what is the <relation> of <subject>?"  e.g. get("CS201", "requires")
    return [o for (s, r, o) in FACTS if s == subject and r == relation]  # collect the object of every matching fact

def who_has(relation, obj):  # reverse lookup, e.g. who_has("requires", "CS101") = courses that need CS101
    return [s for (s, r, o) in FACTS if r == relation and o == obj]  # collect the subject of every matching fact

def all_courses():  # the list of every course code in the knowledge base
    return sorted(set(s for (s, r, o) in FACTS))  # take every subject, remove duplicates, sort A-Z

def name(code):  # a friendly name for printing, e.g. "CS201 (Algorithms)"
    return code + " (" + get(code, "title")[0] + ")"  # code plus its title in brackets

def names(codes):  # same as name() but for a whole list of codes
    if len(codes) == 0:  # if the list is empty...
        return "none"  # ...say "none"
    return ", ".join(name(c) for c in sorted(codes))  # otherwise join all the names with commas

# ---------------------------------------------------------------------
# PART 3: REASONING (the "AI" part: inference rules + search)
# ---------------------------------------------------------------------
def all_prereqs(course):  # RULE: if A requires B and B requires C, then A (indirectly) requires C
    found = []  # prerequisites discovered so far
    to_check = get(course, "requires")  # start with the direct prerequisites
    while len(to_check) > 0:  # keep going while there are courses left to examine (this is depth-first search)
        c = to_check.pop()  # take one course off the to-do list
        if c not in found:  # only handle it if we haven't seen it before (avoids repeating work)
            found.append(c)  # remember it as a prerequisite
            to_check.extend(get(c, "requires"))  # and add ITS prerequisites to the to-do list
    return found  # the full list: direct + indirect prerequisites

def all_unlocked(course):  # the same search going the other way: everything that depends on this course
    found = []  # courses discovered so far
    to_check = who_has("requires", course)  # start with courses that directly require it
    while len(to_check) > 0:  # keep going until nothing is left to examine
        c = to_check.pop()  # take one course off the to-do list
        if c not in found:  # skip courses we already handled
            found.append(c)  # remember it
            to_check.extend(who_has("requires", c))  # add the courses that depend on it
    return found  # direct + indirect dependants

def can_take(course, completed):  # RULE: a student may take a course if ALL its direct prerequisites are completed
    missing = []  # prerequisites the student does not have yet
    for p in get(course, "requires"):  # check each direct prerequisite
        if p not in completed:  # if the student hasn't completed it...
            missing.append(p)  # ...it is missing
    return missing  # empty list = eligible, otherwise these are the missing ones

# ---------------------------------------------------------------------
# PART 4: UNDERSTANDING THE QUESTION (simple keyword checks, no NLP)
# ---------------------------------------------------------------------
def clean(question):  # tidy the question so "CS 201", "cs-201" and "CS201?" are all read as CS201
    prefixes = set(c[:-3] for c in all_courses())  # the letter part of every known code, e.g. {"CS", "MATH"}
    words = question.replace("?", " ").replace(",", " ").replace("-", " ").split()  # remove punctuation and cut into words
    out = []  # the cleaned words
    for w in words:  # go through every word
        if out and w.isdigit() and len(w) == 3 and out[-1].upper() in prefixes:  # a known prefix followed by 3 digits, e.g. "CS" "201"
            out[-1] = out[-1] + w  # glue them together: "CS201"
        else:  # any other word
            out.append(w)  # keep it as it is
    return " ".join(out)  # put the words back together into one sentence

def find_courses(question):  # find which courses the question mentions, in the order they appear
    found = []  # will hold pairs of (position in the sentence, course code)
    upper = question.upper()  # codes in the KB are uppercase, so compare in uppercase
    lower = question.lower()  # titles in TITLES are lowercase, so compare in lowercase
    for code in all_courses():  # try every known course code...
        if code in upper:  # ...if it appears in the question
            found.append((upper.find(code), code))  # note where it appeared and which course it is
    for title in TITLES:  # also try every known course title
        if title in lower:  # if the title appears in the question
            found.append((lower.find(title), TITLES[title]))  # note its position and convert the title to its code
    for word in lower.split():  # also try each word as a possible nickname such as "ml" or "ai"
        word = word.strip(".!'\"")  # remove punctuation around the word
        if word in ALIASES:  # if it is a known nickname
            found.append((lower.find(word), ALIASES[word]))  # note its position and convert it to the code
    found.sort()  # put them in the order they appeared in the sentence
    result = []  # final list of codes without duplicates
    for position, code in found:  # go through the sorted pairs
        if code not in result:  # keep each code only once
            result.append(code)  # add it to the result
    return result  # e.g. ["CS301", "CS201", "CS203"]

def has_unknown_code(question):  # does the question mention something that LOOKS like a course code but isn't one?
    for word in question.upper().replace("?", " ").replace(",", " ").split():  # split the question into clean words
        looks_like_code = word[-3:].isdigit() and word[:-3].isalpha() and len(word) > 3  # letters followed by 3 digits, e.g. CS999
        if looks_like_code and word not in all_courses():  # it looks like a code but isn't in the catalog
            return True  # so tell the caller
    return False  # nothing suspicious found

# ---------------------------------------------------------------------
# PART 5: ANSWERING (choose the right fact/rule and fill a sentence)
# ---------------------------------------------------------------------
def answer(question):  # takes the user's question text and returns an answer text
    question = clean(question)  # tidy the text first (e.g. "CS 201" becomes "CS201")
    q = question.lower()  # work in lowercase so "Fall" and "fall" are treated the same
    padded = " " + q + " "  # spaces on both sides let us look for whole words like " all "
    courses = find_courses(question)  # which courses does the question mention?
    asks_list = "which" in q or "list" in q or "courses" in q or "classes" in q  # does it ask for a LIST of courses?

    # ---- questions that list courses and don't need a specific course ----
    if "no prereq" in q or "without prereq" in q:  # "Which courses have no prerequisites?"
        result = [c for c in all_courses() if len(get(c, "requires")) == 0]  # keep courses with zero 'requires' facts
        return "Courses with no prerequisites: " + names(result) + "."  # fill the answer sentence

    if "credit" in q and asks_list and len(courses) == 0:  # "Which courses have 4 credits?" / "the 3 credit courses"
        for word in q.split():  # look at each word of the question
            if word.isdigit():  # find the number in it (e.g. "4")
                result = [c for c in all_courses() if int(word) in get(c, "credits")]  # courses whose credits match
                return "Courses worth " + word + " credits: " + names(result) + "."  # answer sentence

    if ("fall" in q or "spring" in q) and asks_list and len(courses) == 0:  # "List the courses offered in Fall"
        term = "Fall" if "fall" in q else "Spring"  # decide which semester is meant
        return "Courses offered in " + term + ": " + names(who_has("semester", term)) + "."  # answer sentence

    if ("teach" in q or "taught" in q) and asks_list and len(courses) == 0:  # "Which courses does Dr. Rao teach?"
        for teacher in set(o for (s, r, o) in FACTS if r == "instructor"):  # try every instructor in the KB
            short = teacher.lower().replace("dr. ", "")  # the name without the title, e.g. "rao"
            if teacher.lower() in q or short in q.replace(".", " ").split():  # full name OR just the surname is in the question
                return teacher + " teaches " + names(who_has("instructor", teacher)) + "."  # answer sentence
        return "I don't know: that instructor is not in the catalog."  # no known instructor was named

    # ---- from here on a specific course must be mentioned ----
    if has_unknown_code(question) and len(courses) == 0:  # e.g. "CS999" -> looks like a code but doesn't exist
        return "I don't know: that course is not in the catalog."  # refuse instead of guessing
    if len(courses) == 0:  # no course at all, and not a list question above
        return "I don't know: I can only answer questions about the courses in the catalog. Use a course code like CS201 or a title like Algorithms."  # refuse with a hint

    first = courses[0]  # the first course mentioned (the main subject of most questions)

    if "what can i take" in q or "what could i take" in q or "what courses can i take" in q:  # "What can I take after CS101?"
        found = all_unlocked(first)  # everything that comes after this course
        return "After " + name(first) + " you can work towards: " + names(found) + "."  # answer sentence

    if "can i take" in q or "could i take" in q:  # "Can I take CS201 if I have completed CS102 and MATH102?"
        missing = can_take(first, courses[1:])  # the other courses mentioned are the ones already completed
        if len(missing) == 0:  # nothing missing
            return "Yes, you can take " + name(first) + "."  # eligible
        return "No, you cannot take " + name(first) + " yet. Missing: " + names(missing) + "."  # list what is missing

    if q.startswith("is ") and ("prerequisite" in q or "needed" in q or "required" in q) and len(courses) == 2:  # "Is CS101 needed for CS401?"
        a, b = courses[0], courses[1]  # a = the possible prerequisite, b = the course it might be needed for
        if a in get(b, "requires"):  # a is listed directly as a prerequisite of b
            return "Yes. " + a + " is a direct prerequisite of " + b + "."  # direct answer
        if a in all_prereqs(b):  # a is found only by following the chain
            return "Yes. " + a + " is an indirect prerequisite of " + b + "."  # indirect answer
        return "No. " + a + " is not a prerequisite of " + b + "."  # not related

    if "total" in q and "credit" in q:  # "What are the total credits needed for CS201 including prerequisites?"
        needed = all_prereqs(first) + [first]  # all prerequisites plus the course itself
        total = sum(get(c, "credits")[0] for c in needed)  # add up the credits of every one of them
        return "Completing " + name(first) + " and its prerequisites takes " + str(total) + " credits."  # answer sentence

    if any(w in padded for w in [" all ", " every ", " entire ", " complete "]) and "prereq" in q:  # "What are all the prerequisites of CS301?"
        found = all_prereqs(first)  # use the inference rule (follows chains)
        return name(first) + " requires (directly or indirectly): " + names(found) + "."  # answer sentence

    if q.startswith("which") and "require" in q:  # "Which courses require CS101?"
        found = all_unlocked(first)  # everything that depends on it, directly or indirectly
        return names(found) + " depend on " + name(first) + "."  # answer sentence

    if "lead" in q or "unlock" in q or "after" in q or "next" in q:  # "What does CS101 lead to?"
        found = all_unlocked(first)  # everything that comes after this course
        if len(found) == 0:  # nothing depends on it
            return "No course in the catalog requires " + name(first) + "."  # say so
        return name(first) + " leads to: " + names(found) + "."  # answer sentence

    if "prereq" in q or "require" in q or "need" in q or "before" in q:  # "What are the prerequisites of CS201?"
        found = get(first, "requires")  # direct prerequisites only
        if len(found) == 0:  # none stored
            return name(first) + " has no prerequisites."  # say so
        return name(first) + " requires " + names(found) + "."  # answer sentence

    if "credit" in q:  # "How many credits is CS402?"
        return name(first) + " is worth " + str(get(first, "credits")[0]) + " credits."  # simple lookup
    if "who" in q or "teach" in q or "instructor" in q or "professor" in q or "lecturer" in q:  # "Who teaches Databases?"
        return name(first) + " is taught by " + get(first, "instructor")[0] + "."  # simple lookup
    if "when" in q or "semester" in q or "offered" in q:  # "When is Operating Systems offered?"
        return name(first) + " is offered in " + get(first, "semester")[0] + "."  # simple lookup
    if "title" in q or "name" in q:  # "What is the title of CS201?"
        return first + " is titled " + get(first, "title")[0] + "."  # simple lookup

    if "about" in q or "tell me" in q or "describe" in q or "detail" in q or "info" in q or q.startswith("what is") or q.startswith("what's"):  # "Tell me about CS201"
        found = get(first, "requires")  # direct prerequisites for the summary
        needs = "no prerequisites" if len(found) == 0 else "requires " + names(found)  # wording for the prerequisite part
        return (name(first) + ": " + str(get(first, "credits")[0]) + " credits, taught by " + get(first, "instructor")[0]
                + ", offered in " + get(first, "semester")[0] + ", " + needs + ".")  # one-line profile of the course

    return "I don't know how to answer that. Try asking about prerequisites, credits, instructors, semesters or eligibility, e.g. 'What are the prerequisites of CS201?'"  # nothing matched: refuse politely with a hint

# ---------------------------------------------------------------------
# PART 6: EVALUATION (test the system with questions whose answers we know)
# ---------------------------------------------------------------------
TESTS = [  # each test: (question, words that MUST be in the answer, words that must NOT be)
    ("What is the title of CS201?", ["Algorithms"], []),
    ("How many credits is CS402?", ["6"], []),
    ("Who teaches Databases?", ["Dr. Sen"], []),
    ("When is Operating Systems offered?", ["Spring"], []),
    ("Which courses have 4 credits?", ["CS102", "MATH101", "CS201", "CS301"], ["CS101"]),
    ("Which courses does Dr. Rao teach?", ["CS101", "CS102", "CS302"], ["CS201"]),
    ("List the courses offered in Fall", ["CS101", "CS201", "CS402"], ["CS102"]),
    ("Which courses have no prerequisites?", ["CS101", "MATH101"], ["CS102"]),
    ("What are the prerequisites of CS201?", ["CS102", "MATH102"], ["CS101"]),
    ("Prerequisites for CS101?", ["no prerequisites"], []),
    ("What are all the prerequisites of CS301?", ["CS201", "CS203", "CS102", "MATH102", "CS101", "MATH101"], ["CS302"]),
    ("Which courses require CS101?", ["CS102", "CS401", "CS402"], ["MATH"]),
    ("Is CS101 a prerequisite for CS401?", ["Yes", "indirect"], []),
    ("Is MATH101 a prerequisite of CS102?", ["No"], []),
    ("Is CS102 a prerequisite for CS201?", ["Yes", "direct"], []),
    ("Can I take CS201 if I have completed CS102 and MATH102?", ["Yes"], []),
    ("Can I take CS201 if I have completed CS102?", ["No", "MATH102"], []),
    ("Can I take CS301 if I have completed CS201?", ["No", "CS203"], []),
    ("What is the total credits needed for CS201 including prerequisites?", ["18"], []),
    ("What is the prerequisite of CS999?", ["don't know"], []),
    ("Who is the head of the department?", ["don't know"], []),
    ("Which courses does Dr. Smith teach?", ["don't know"], []),
    ("Tell me a joke", ["don't know"], []),
    ("Tell me about CS201", ["Algorithms", "4 credits", "Dr. Menon", "Fall", "CS102"], []),
    ("What is Machine Learning?", ["CS401", "3 credits", "CS302"], []),
    ("CS 201 prerequisites", ["CS102", "MATH102"], ["CS101"]),
    ("What do I need before Algorithms?", ["CS102", "MATH102"], ["CS101"]),
    ("What are the prerequisites of ML?", ["CS302"], ["CS201"]),
    ("What are the prerequisites of Operating System?", ["CS201", "CS203"], []),
    ("What does CS101 lead to?", ["CS102", "CS401"], ["MATH"]),
    ("What can I take after CS101?", ["CS102", "CS203", "CS401"], ["MATH"]),
    ("Which courses does Rao teach?", ["CS101", "CS102", "CS302"], ["CS201"]),
    ("Courses taught by Dr. Menon", ["CS201", "CS203"], ["CS101"]),
    ("Show me the courses in Spring", ["CS102", "CS301", "CS401"], ["CS101"]),
    ("What are the 3 credit courses?", ["CS101", "MATH102", "CS302"], ["CS201"]),
    ("Who is the professor for CS 301?", ["Dr. Sen"], []),
    ("Is CS102 needed for CS201?", ["Yes", "direct"], []),
    ("Prerequisites of CS 401", ["CS302"], []),
    ("What is CS 999?", ["don't know"], []),
]

def evaluate():  # runs every test and prints the accuracy
    correct = 0  # counts how many tests pass
    for question, must, must_not in TESTS:  # go through each test
        reply = answer(question)  # ask the system
        good = all(m.lower() in reply.lower() for m in must)  # every required word is present?
        good = good and not any(m.lower() in reply.lower() for m in must_not)  # and no forbidden word is present?
        if good:  # the test passed
            correct += 1  # count it
        else:  # the test failed, so show details to help fix it
            print("FAILED:", question, "->", reply)  # print the question and the wrong answer
    print("Accuracy:", correct, "/", len(TESTS), "=", round(100 * correct / len(TESTS)), "%")  # final score
    return correct == len(TESTS)  # True only if every test passed (used by the automatic checker)

# ---------------------------------------------------------------------
# PART 7: MAIN PROGRAM
# ---------------------------------------------------------------------
if __name__ == "__main__":  # True only when run as "python simple_qa.py", not when imported by the website
    build_knowledge_base()  # read the document and build the knowledge base
    print("Knowledge base built:", len(FACTS), "facts about", len(all_courses()), "courses.")  # tell the user it worked

    if "--eval" in sys.argv:  # if the program was started with --eval...
        sys.exit(0 if evaluate() else 1)  # ...run the tests; exit code 1 signals failure to automation
    else:  # otherwise start the question-and-answer loop
        print("Ask a question (type quit to stop).")  # instructions
        while True:  # repeat forever until the user quits
            try:  # protect against the input stream ending
                question = input("\n> ")  # read the user's question from the keyboard
            except EOFError:  # input ended (e.g. piped input finished)
                break  # leave the loop
            if question.strip().lower() == "quit":  # user wants to stop
                break  # leave the loop
            print(answer(question))  # compute and show the answer
