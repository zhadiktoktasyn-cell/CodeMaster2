import json
import os
import time
import urllib.error
import urllib.request

from flask import Blueprint, abort, current_app, flash, g, jsonify, redirect, render_template, request, session, url_for
import learning

bp = Blueprint("features", __name__)

EXERCISES = [
    {
        "slug": "sum-two-numbers",
        "title": "Сумма двух чисел",
        "level": "Начальный",
        "body": "Прочитай два целых числа из ввода и выведи их сумму. Числа вводятся в отдельных строках.",
        "starter": "a = int(input())\nb = int(input())\n# Выведи сумму чисел",
        "tests": [
            {"input": "2\n3", "output": "5"},
            {"input": "-4\n10", "output": "6"},
            {"input": "0\n0", "output": "0"},
        ],
    },
    {
        "slug": "even-or-odd",
        "title": "Чётное или нечётное",
        "level": "Начальный",
        "body": "Прочитай целое число. Выведи «Чётное», если оно делится на 2, иначе выведи «Нечётное».",
        "starter": "number = int(input())\n# Проверь остаток от деления на 2",
        "tests": [
            {"input": "8", "output": "Чётное"},
            {"input": "-3", "output": "Нечётное"},
            {"input": "0", "output": "Чётное"},
        ],
    },
    {
        "slug": "largest-of-three",
        "title": "Наибольшее из трёх",
        "level": "Начальный",
        "body": "Прочитай три целых числа, каждое в отдельной строке, и выведи наибольшее.",
        "starter": "a = int(input())\nb = int(input())\nc = int(input())\n# Найди и выведи наибольшее число",
        "tests": [
            {"input": "2\n9\n4", "output": "9"},
            {"input": "-5\n-2\n-8", "output": "-2"},
            {"input": "7\n7\n1", "output": "7"},
        ],
    },
    {
        "slug": "sum-list",
        "title": "Сумма элементов списка",
        "level": "Начальный",
        "body": "Прочитай числа из второй строки и выведи их сумму. В первой строке указано количество чисел.",
        "starter": "n = int(input())\nnumbers = list(map(int, input().split()))\n# Выведи сумму чисел списка\n",
        "tests": [
            {"input": "4\n1 2 3 4", "output": "10"},
            {"input": "3\n-5 2 1", "output": "-2"},
            {"input": "1\n0", "output": "0"},
        ],
    },
    {
        "slug": "factorial",
        "title": "Факториал числа",
        "level": "Начальный",
        "body": "Прочитай неотрицательное целое число n и выведи n!. Для нуля факториал равен 1.",
        "starter": "n = int(input())\nresult = 1\n# Перемножь числа от 1 до n\nprint(result)\n",
        "tests": [
            {"input": "0", "output": "1"},
            {"input": "5", "output": "120"},
            {"input": "7", "output": "5040"},
        ],
    },
    {
        "slug": "reverse-string",
        "title": "Разворот строки",
        "level": "Начальный",
        "body": "Прочитай строку и выведи её символы в обратном порядке.",
        "starter": "text = input()\n# Выведи строку наоборот\n",
        "tests": [
            {"input": "python", "output": "nohtyp"},
            {"input": "CodeMaster", "output": "retsaM edoC"},
            {"input": "a", "output": "a"},
        ],
    },
    {
        "slug": "count-vowels",
        "title": "Подсчёт гласных",
        "level": "Начальный",
        "body": "Прочитай строку и посчитай английские гласные a, e, i, o, u без учёта регистра.",
        "starter": "text = input().lower()\nvowels = \"aeiou\"\n# Посчитай гласные\n",
        "tests": [
            {"input": "education", "output": "5"},
            {"input": "PYTHON", "output": "1"},
            {"input": "rhythm", "output": "0"},
        ],
    },
    {
        "slug": "fizzbuzz",
        "title": "FizzBuzz",
        "level": "Начальный",
        "body": "Для чисел от 1 до n выведи Fizz при делимости на 3, Buzz на 5, FizzBuzz на оба числа, иначе само число.",
        "starter": "n = int(input())\nfor i in range(1, n + 1):\n    # Добавь условия и вывод\n    pass\n",
        "tests": [
            {"input": "5", "output": "1\n2\nFizz\n4\nBuzz"},
            {"input": "3", "output": "1\n2\nFizz"},
            {"input": "15", "output": "1\n2\nFizz\n4\nBuzz\nFizz\n7\n8\nFizz\nBuzz\n11\nFizz\n13\n14\nFizzBuzz"},
        ],
    },
]

LANGUAGE_EXERCISES = {
    "cpp": [
        {"slug": "cpp-hello", "title": "Первый вывод", "level": "Начальный", "body": "Выведи на экран строку Hello, programmer! и заверши программу с кодом 0.", "starter": "#include <iostream>\n\nint main() {\n    // Выведи приветствие\n    return 0;\n}\n"},
        {"slug": "cpp-sum", "title": "Сумма двух чисел", "level": "Начальный", "body": "Считай два целых числа и выведи их сумму.", "starter": "#include <iostream>\n\nint main() {\n    int a, b;\n    // Считай числа и выведи сумму\n    return 0;\n}\n"},
        {"slug": "cpp-even", "title": "Проверка чётности", "level": "Начальный", "body": "Считай целое число и выведи Even, если оно делится на 2, иначе Odd.", "starter": "#include <iostream>\n\nint main() {\n    int number;\n    std::cin >> number;\n    // Добавь проверку if\n    return 0;\n}\n"},
        {"slug": "cpp-maximum", "title": "Наибольшее из трёх", "level": "Начальный", "body": "Считай три целых числа и выведи наибольшее из них.", "starter": "#include <iostream>\n\nint main() {\n    int a, b, c;\n    std::cin >> a >> b >> c;\n    // Найди максимум\n    return 0;\n}\n"},
        {"slug": "cpp-loop-sum", "title": "Сумма от 1 до N", "level": "Начальный", "body": "Считай N и вычисли сумму целых чисел от 1 до N с помощью цикла.", "starter": "#include <iostream>\n\nint main() {\n    int n;\n    std::cin >> n;\n    int sum = 0;\n    // Добавь цикл for\n    std::cout << sum;\n    return 0;\n}\n"},
        {"slug": "cpp-function", "title": "Функция квадрата", "level": "Начальный", "body": "Создай функцию square, которая принимает целое число и возвращает его квадрат.", "starter": "#include <iostream>\n\nint square(int value) {\n    // Верни квадрат числа\n}\n\nint main() {\n    std::cout << square(5);\n    return 0;\n}\n"},
    ],
    "javascript": [
        {"slug": "js-hello", "title": "Первый вывод", "level": "Начальный", "body": "Создай функцию solve, которая возвращает строку Hello, programmer!.", "starter": "function solve(input) {\n  // Верни строку приветствия\n}\n"},
        {"slug": "js-sum", "title": "Сумма двух чисел", "level": "Начальный", "body": "В input передаются два числа через пробел. Верни их сумму как строку.", "starter": "function solve(input) {\n  const [a, b] = input.split(\" \").map(Number);\n  // Верни сумму\n}\n"},
        {"slug": "js-even", "title": "Проверка чётности", "level": "Начальный", "body": "В input передано целое число. Верни Even, если оно делится на 2, иначе Odd.", "starter": "function solve(input) {\n  const number = Number(input);\n  // Добавь проверку if\n}\n"},
        {"slug": "js-maximum", "title": "Наибольшее из трёх", "level": "Начальный", "body": "В input передаются три числа через пробел. Верни наибольшее число как строку.", "starter": "function solve(input) {\n  const values = input.split(\" \").map(Number);\n  // Найди максимум\n}\n"},
        {"slug": "js-array-sum", "title": "Сумма массива", "level": "Начальный", "body": "В input переданы целые числа через пробел. Верни сумму всех чисел.", "starter": "function solve(input) {\n  const values = input.split(\" \").map(Number);\n  // Посчитай сумму\n}\n"},
        {"slug": "js-greeting", "title": "Персональное приветствие", "level": "Начальный", "body": "В input передано имя. Верни строку Привет, имя! с этим именем.", "starter": "function solve(input) {\n  // Собери и верни приветствие\n}\n"},
    ],
}


def init_features(connection):
    connection.execute("""CREATE TABLE IF NOT EXISTS code_submissions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id),
        exercise_slug TEXT NOT NULL,
        exercise_title TEXT NOT NULL,
        code TEXT NOT NULL,
        score INTEGER NOT NULL,
        total INTEGER NOT NULL,
        language TEXT NOT NULL DEFAULT 'python',
        course_id INTEGER REFERENCES courses(id),
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )""")
    columns = {column[1] for column in connection.execute("PRAGMA table_info(code_submissions)")}
    if "course_id" not in columns:
        connection.execute("ALTER TABLE code_submissions ADD COLUMN course_id INTEGER REFERENCES courses(id)")
    if "language" not in columns:
        connection.execute("ALTER TABLE code_submissions ADD COLUMN language TEXT NOT NULL DEFAULT 'python'")
    connection.execute("""CREATE TABLE IF NOT EXISTS lab_submissions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id),
        course_id INTEGER NOT NULL REFERENCES courses(id),
        project_title TEXT NOT NULL,
        code TEXT NOT NULL,
        notes TEXT NOT NULL DEFAULT '',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )""")


def signed_in():
    if g.user is None:
        return redirect(url_for("login", next=request.full_path))
    return None


@bp.get("/practice")
def practice_index():
    return render_template("practice_home.html")


def course_language(course):
    language = course["language"] if "language" in course.keys() else ""
    if language in ("python", "cpp", "javascript"):
        return language
    title = course["title"].lower()
    if "python" in title:
        return "python"
    if "c++" in title:
        return "cpp"
    if "javascript" in title or "js" in title:
        return "javascript"
    return None


@bp.get("/practice/<language>")
def language_practice(language):
    if language == "python":
        return redirect(url_for("features.coding_list", course_id=request.args.get("course_id", type=int)))
    if language not in LANGUAGE_EXERCISES:
        abort(404)
    response = signed_in()
    if response:
        return response
    course_id = request.args.get("course_id", type=int)
    course = learning.course_record(course_id) if course_id else None
    if course:
        path = learning.course_path(course, g.user["id"])
        if course_language(course) != language:
            abort(404)
        if not path["enrolled"] or not path["test_passed"]:
            flash("Сначала пройди теорию и контрольный тест курса.", "warning")
            return redirect(url_for("learning.overview", course_id=course_id))
    query = current_app.extensions["learning_db"]().execute(
        "SELECT exercise_slug,COUNT(*) AS attempts FROM code_submissions WHERE user_id=? AND language=? AND course_id IS ? GROUP BY exercise_slug",
        (g.user["id"], language, course_id),
    )
    submitted = {row["exercise_slug"] for row in query}
    return render_template("language_practice.html", language=language,
                           exercises=LANGUAGE_EXERCISES[language], submitted=submitted,
                           course=course, course_id=course_id)


@bp.get("/practice/<language>/<slug>")
def manual_coding_task(language, slug):
    if language not in LANGUAGE_EXERCISES:
        abort(404)
    response = signed_in()
    if response:
        return response
    exercise = next((task for task in LANGUAGE_EXERCISES[language] if task["slug"] == slug), None)
    if exercise is None:
        abort(404)
    course_id = request.args.get("course_id", type=int)
    course = learning.course_record(course_id) if course_id else None
    if course:
        path = learning.course_path(course, g.user["id"])
        if course_language(course) != language:
            abort(404)
        if not path["enrolled"] or not path["test_passed"]:
            flash("Сначала пройди контрольный тест курса.", "warning")
            return redirect(url_for("learning.overview", course_id=course_id))
    return render_template("manual_task.html", exercise=exercise, language=language,
                           course=course, course_id=course_id)


@bp.post("/practice/<language>/<slug>/submit")
def submit_manual_task(language, slug):
    if language not in LANGUAGE_EXERCISES:
        abort(404)
    response = signed_in()
    if response:
        return response
    if g.user["role"] not in ("student", "admin"):
        abort(403)
    exercise = next((task for task in LANGUAGE_EXERCISES[language] if task["slug"] == slug), None)
    if exercise is None:
        abort(404)
    code = request.form.get("code", "").strip()
    if len(code) < 10 or len(code) > 12000:
        flash("Вставь код решения длиной от 10 до 12 000 символов.", "warning")
        return redirect(url_for("features.manual_coding_task", language=language, slug=slug,
                                course_id=request.form.get("course_id", type=int)))
    course_id = request.form.get("course_id", type=int)
    if course_id:
        course = learning.course_record(course_id)
        path = learning.course_path(course, g.user["id"])
        if course_language(course) != language or not path["enrolled"] or not path["test_passed"]:
            abort(403)
    connection = current_app.extensions["learning_db"]()
    connection.execute("""INSERT INTO code_submissions
        (user_id,exercise_slug,exercise_title,code,score,total,language,course_id)
        VALUES(?,?,?,?,?,?,?,?)""",
        (g.user["id"], exercise["slug"], exercise["title"], code, 0, 0, language, course_id))
    connection.commit()
    flash("Код отправлен преподавателю на проверку.", "success")
    return redirect(url_for("features.language_practice", language=language, course_id=course_id))


@bp.get("/practice/code")
def coding_list():
    response = signed_in()
    if response:
        return response
    course_id = request.args.get("course_id", type=int)
    course = learning.course_record(course_id) if course_id else None
    path = None
    task_scores = {}
    if course:
        path = learning.course_path(course, g.user["id"])
        if "python" not in course["title"].lower():
            abort(404)
        if not path["enrolled"] or not path["test_passed"]:
            flash("Сначала заверши теорию и сдай контрольный тест курса.", "warning")
            return redirect(url_for("learning.overview", course_id=course_id))
        task_scores = {
            row["exercise_slug"]: row["best"] for row in current_app.extensions["learning_db"]().execute(
                "SELECT exercise_slug,MAX(score) AS best FROM code_submissions WHERE user_id=? AND course_id=? GROUP BY exercise_slug",
                (g.user["id"], course_id),
            )
        }
    return render_template("coding_list.html", exercises=EXERCISES, course=course,
                           course_id=course_id, task_scores=task_scores)


@bp.get("/practice/code/<slug>")
def coding_task(slug):
    response = signed_in()
    if response:
        return response
    exercise = next((item for item in EXERCISES if item["slug"] == slug), None)
    if exercise is None:
        abort(404)
    course_id = request.args.get("course_id", type=int)
    course = learning.course_record(course_id) if course_id else None
    if course:
        path = learning.course_path(course, g.user["id"])
        if "python" not in course["title"].lower():
            abort(404)
        if not path["enrolled"] or not path["test_passed"]:
            flash("Сначала сдай контрольный тест курса.", "warning")
            return redirect(url_for("learning.overview", course_id=course_id))
    return render_template("coding_task.html", exercise=exercise, course=course, course_id=course_id)


@bp.post("/practice/code/<slug>/submit")
def save_submission(slug):
    response = signed_in()
    if response:
        return response
    if g.user["role"] not in ("student", "admin"):
        abort(403)
    exercise = next((item for item in EXERCISES if item["slug"] == slug), None)
    if exercise is None:
        abort(404)
    code = request.form.get("code", "")
    try:
        score = int(request.form.get("score", "-1"))
        total = int(request.form.get("total", "-1"))
    except ValueError:
        abort(400)
    if not code.strip() or len(code) > 12000 or total != len(exercise["tests"]) or not 0 <= score <= total:
        abort(400)
    connection = current_app.extensions["learning_db"]()
    course_id = request.form.get("course_id", type=int)
    if course_id:
        course = learning.course_record(course_id)
        path = learning.course_path(course, g.user["id"])
        if not path["enrolled"] or not path["test_passed"] or "python" not in course["title"].lower():
            abort(403)
    connection.execute("""INSERT INTO code_submissions
        (user_id, exercise_slug, exercise_title, code, score, total, language, course_id)
        VALUES (?, ?, ?, ?, ?, ?, 'python', ?)""",
        (g.user["id"], slug, exercise["title"], code, score, total, course_id))
    connection.commit()
    return jsonify({"saved": True, "message": "Попытка отправлена и сохранена для преподавателя."})


@bp.get("/teach/results")
def teacher_results():
    response = signed_in()
    if response:
        return response
    if g.user["role"] not in ("teacher", "admin"):
        abort(403)
    connection = current_app.extensions["learning_db"]()
    teacher_filter = "" if g.user["role"] == "admin" else "WHERE courses.owner_id=? OR courses.owner_id IS NULL"
    params = () if g.user["role"] == "admin" else (g.user["id"],)
    rows = connection.execute(f"""
        SELECT code_submissions.*, users.name AS student_name, users.email AS student_email
              ,courses.title AS course_title
        FROM code_submissions JOIN users ON users.id=code_submissions.user_id
        LEFT JOIN courses ON courses.id=code_submissions.course_id
        {teacher_filter}
        ORDER BY code_submissions.created_at DESC, code_submissions.id DESC LIMIT 200
    """, params).fetchall()
    course_results = connection.execute(f"""
        SELECT results.*, users.name AS student_name, users.email AS student_email,
               courses.title AS course_title
        FROM results JOIN users ON users.id=results.user_id
        LEFT JOIN courses ON courses.id=results.course_id
        {teacher_filter}
        ORDER BY results.created_at DESC, results.id DESC LIMIT 200
    """, params).fetchall()
    labs = connection.execute(f"""
        SELECT lab_submissions.*, users.name AS student_name, users.email AS student_email,
               courses.title AS course_title
        FROM lab_submissions
        JOIN users ON users.id=lab_submissions.user_id
        JOIN courses ON courses.id=lab_submissions.course_id
        {teacher_filter}
        ORDER BY lab_submissions.created_at DESC, lab_submissions.id DESC LIMIT 200
    """, params).fetchall()
    if g.user["role"] == "admin":
        enrolled = current_app.extensions["learning_db"]().execute("""
            SELECT c.*,u.id AS student_id,u.name AS student_name,u.email AS student_email
            FROM courses c JOIN enrollments e ON e.course_id=c.id
            JOIN users u ON u.id=e.user_id
            ORDER BY c.title,u.name
        """).fetchall()
    else:
        enrolled = current_app.extensions["learning_db"]().execute("""
            SELECT c.*,u.id AS student_id,u.name AS student_name,u.email AS student_email
            FROM courses c JOIN enrollments e ON e.course_id=c.id
            JOIN users u ON u.id=e.user_id
            WHERE c.owner_id=? OR c.owner_id IS NULL
            ORDER BY c.title,u.name
        """, (g.user["id"],)).fetchall()
    progress_rows = [{
        "student_name": item["student_name"],
        "student_email": item["student_email"],
        "course_title": item["title"],
        "path": learning.course_path(item, item["student_id"]),
    } for item in enrolled]
    return render_template("teacher_results.html", submissions=rows, lab_submissions=labs,
                           course_results=course_results, progress_rows=progress_rows)


def lab_brief(course):
    language = course_language(course)
    if language == "javascript":
        return {
            "title": "Лаборатория: интерактивный список задач",
            "description": "Собери небольшое веб-приложение, в котором пользователь добавляет задачи и отмечает выполненные.",
            "requirements": ["Добавление новой задачи", "Отметка выполнения", "Понятное сообщение, если поле пустое"],
            "starter": "const tasks = [];\n\nfunction addTask(text) {\n  // Добавь задачу в список\n}\n",
        }
    if language == "cpp":
        return {
            "title": "Лаборатория: консольный калькулятор",
            "description": "Напиши программу-калькулятор, которая читает два числа и знак операции, затем выводит результат.",
            "requirements": ["Поддержка +, -, * и /", "Проверка деления на ноль", "Сообщение при неизвестной операции"],
            "starter": "#include <iostream>\n\nint main() {\n    // Введи числа и операцию\n    return 0;\n}\n",
        }
    return {
        "title": "Лаборатория: тренажёр задач на Python",
        "description": "Собери консольный тренажёр: покажи вопрос, прими ответ, посчитай баллы и выведи итог.",
        "requirements": ["Не менее трёх вопросов", "Подсчёт правильных ответов", "Проверка пустого ввода"],
        "starter": "questions = [\n    (\"Сколько будет 2 + 2?\", \"4\"),\n]\nscore = 0\n\n# Добавь цикл проверки вопросов\n",
    }


@bp.route("/courses/<int:course_id>/lab", methods=["GET", "POST"])
def course_lab(course_id):
    response = signed_in()
    if response:
        return response
    course = learning.course_record(course_id)
    path = learning.course_path(course, g.user["id"])
    if not path["enrolled"]:
        flash("Сначала запишись на курс.", "warning")
        return redirect(url_for("learning.overview", course_id=course_id))
    if not path["lab_unlocked"]:
        flash("Лаборатория откроется после теории, контрольного теста и практики.", "warning")
        return redirect(url_for("learning.overview", course_id=course_id))
    brief = lab_brief(course)
    if request.method == "POST":
        code = request.form.get("code", "").strip()
        notes = request.form.get("notes", "").strip()[:1500]
        if len(code) < 10 or len(code) > 12000:
            flash("Добавь решение длиной от 10 до 12 000 символов.", "warning")
        else:
            connection = current_app.extensions["learning_db"]()
            connection.execute("""INSERT INTO lab_submissions
                (user_id,course_id,project_title,code,notes) VALUES(?,?,?,?,?)""",
                (g.user["id"], course_id, brief["title"], code, notes))
            connection.commit()
            flash("Решение лабораторной сохранено. Преподаватель сможет его посмотреть.", "success")
            return redirect(url_for("learning.overview", course_id=course_id))
    return render_template("course_lab.html", course=course, path=path, brief=brief)


@bp.post("/ai/help")
def ai_help():
    response = signed_in()
    if response:
        return jsonify({"error": "Сначала войди в аккаунт."}), 401
    now = int(time.time())
    calls = [stamp for stamp in session.get("ai_calls", []) if now - stamp < 60]
    if len(calls) >= 8:
        return jsonify({"error": "Подожди минуту перед следующими вопросами."}), 429
    question = request.form.get("question", "").strip()[:1500]
    code = request.form.get("code", "")[:5000]
    task = request.form.get("task", "")[:300]
    if not question:
        return jsonify({"error": "Напиши вопрос для ИИ-помощника."}), 400
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        return jsonify({"error": "ИИ пока не подключён: добавь GEMINI_API_KEY в настройки сервера."}), 503
    calls.append(now)
    session["ai_calls"] = calls
    model = os.environ.get("GEMINI_MODEL", "gemini-3.8-flash")
    language = session.get("language", "ru")
    if language == "kk":
        prompt = f"Тапсырма: {task}\nОқушының сұрағы: {question}\nОқушының коды:\n{code or '(код берілмеген)'}"
        instructions = (
            "Сен жаңадан бағдарламалауды үйреніп жүрген оқушыларға көмектесетін мейірімді тәлімгерсің. "
            "Қазақ тілінде қысқа әрі түсінікті жауап бер. Алдымен негізгі ойды түсіндіріп, қатені көрсет, "
            "содан кейін шағын ишара ұсын. Оқушы бүкіл тапсырманы орындап беруді сұраса, толық дайын шешімді берме. "
            "Жеке деректерді сұрама."
        )
    else:
        prompt = f"Задание: {task}\nВопрос ученика: {question}\nКод ученика:\n{code or '(код не приложен)'}"
        instructions = (
            "Ты доброжелательный наставник для начинающих программистов. Отвечай по-русски, коротко и понятно. "
            "Сначала объясняй идею и указывай на ошибку, затем давай небольшую подсказку. "
            "Не выдавай полное готовое решение учебного задания, если ученик просит решить всё за него. "
            "Не запрашивай личные данные."
        )
    payload = json.dumps({
        "systemInstruction": {"parts": [{"text": instructions}]},
        "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        "generationConfig": {"maxOutputTokens": 400, "temperature": 0.5},
    }).encode("utf-8")
    req = urllib.request.Request(
        f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
        data=payload,
        headers={"x-goog-api-key": api_key, "Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=25) as result:
            data = json.loads(result.read(100000).decode("utf-8"))
        answer = "\n".join(
            part.get("text", "")
            for candidate in data.get("candidates", [])
            for part in candidate.get("content", {}).get("parts", [])
            if part.get("text")
        ).strip()
        if not answer:
            raise ValueError("Пустой ответ от модели")
    except urllib.error.HTTPError as error:
        current_app.logger.warning("AI provider returned HTTP %s", error.code)
        if error.code == 429:
            return jsonify({"error": "Бесплатный лимит ИИ временно исчерпан. Попробуй позже."}), 429
        return jsonify({"error": "Gemini отклонил запрос. Проверь ключ и название модели."}), 502
    except (urllib.error.URLError, TimeoutError, ValueError, json.JSONDecodeError) as error:
        current_app.logger.warning("AI request failed: %s", type(error).__name__)
        return jsonify({"error": "Не удалось получить ответ ИИ. Попробуй ещё раз позже."}), 502
    return jsonify({"answer": answer})
