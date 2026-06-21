from flask import Flask, render_template, request, redirect, url_for, session
import requests
import random
import html

app = Flask(__name__)
app.secret_key = "my-quiz-secret-key"  # needed for sessions to work

# ── Fetch questions from API ───────────────────────────────────
def fetch_questions(difficulty, amount):
    try:
        params = {
            "amount": amount,
            "difficulty": difficulty,
            "type": "multiple"
        }
        response = requests.get("https://opentdb.com/api.php", params=params, timeout=5)

        if response.status_code == 200:
            data = response.json()
            if data["response_code"] == 0:
                return data["results"]
        return None
    except Exception:
        return None

# ── Format questions into our format ───────────────────────────
def format_questions(api_questions):
    formatted = []
    labels = ["A", "B", "C", "D"]

    for q in api_questions:
        question_text = html.unescape(q["question"])
        correct = html.unescape(q["correct_answer"])

        all_answers = [html.unescape(a) for a in q["incorrect_answers"]]
        all_answers.append(correct)
        random.shuffle(all_answers)

        correct_index = all_answers.index(correct)
        correct_label = labels[correct_index]

        options = list(zip(labels, all_answers))  # [("A", "Paris"), ("B", "London")...]

        formatted.append({
            "question": question_text,
            "options": options,
            "answer": correct_label
        })

    return formatted

# ── Route 1: Start screen - choose difficulty ──────────────────
@app.route("/")
def home():
    return render_template("home.html")

# ── Route 2: Start the quiz ─────────────────────────────────────
@app.route("/start", methods=["POST"])
def start_quiz():
    difficulty = request.form["difficulty"]
    amount = int(request.form["amount"])

    api_questions = fetch_questions(difficulty, amount)

    if api_questions:
        questions = format_questions(api_questions)
    else:
        questions = []  # we'll add backup questions later

    # Store quiz data in the session
    session["questions"] = questions
    session["current_question"] = 0
    session["score"] = 0

    return redirect(url_for("question"))

# ── Route 3: Show current question ──────────────────────────────
@app.route("/question")
def question():
    questions = session.get("questions", [])
    current = session.get("current_question", 0)

    if current >= len(questions):
        return redirect(url_for("result"))

    question_data = questions[current]
    return render_template("question.html",
                           question=question_data,
                           current=current + 1,
                           total=len(questions))

# ── Route 4: Submit an answer ────────────────────────────────────
@app.route("/answer", methods=["POST"])
def answer():
    selected = request.form["selected"]
    questions = session.get("questions", [])
    current = session.get("current_question", 0)

    correct_answer = questions[current]["answer"]

    if selected == correct_answer:
        session["score"] = session.get("score", 0) + 1

    session["current_question"] = current + 1

    return redirect(url_for("question"))

# ── Route 5: Show final result ───────────────────────────────────
@app.route("/result")
def result():
    score = session.get("score", 0)
    total = len(session.get("questions", []))

    percentage = (score / total * 100) if total > 0 else 0

    if percentage >= 90:
        grade = "A (Excellent!)"
    elif percentage >= 80:
        grade = "B (Very Good!)"
    elif percentage >= 70:
        grade = "C (Good!)"
    elif percentage >= 60:
        grade = "D (Average)"
    else:
        grade = "F (Need improvement)"

    return render_template("result.html",
                           score=score,
                           total=total,
                           percentage=round(percentage, 1),
                           grade=grade)

if __name__ == "__main__":
    app.run(debug=True)