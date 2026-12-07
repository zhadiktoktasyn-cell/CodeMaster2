
import os
import hmac
import secrets
import click
from pathlib import Path
import sqlite3
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session, flash, g, abort
from werkzeug.security import generate_password_hash, check_password_hash
import learning
import features
from localization import translate_html



app = Flask(__name__)
def local_secret():
    if key := os.environ.get("SECRET_KEY"):
        return key
    path = Path(app.instance_path) / "session_key"
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        with path.open("x", encoding="ascii") as file:
            file.write(secrets.token_hex(32))
    except FileExistsError:
        pass
    return path.read_text(encoding="ascii").strip()


app.secret_key = local_secret()
app.config["MAX_CONTENT_LENGTH"] = 128 * 1024
DATABASE = os.environ.get(
    "DATABASE_PATH",
    os.path.join(os.path.dirname(__file__), "codemaster.db"),
)
Path(DATABASE).parent.mkdir(parents=True, exist_ok=True)

@app.route("/compiler")
def compiler_page():
    return render_template("compiler.html")



QUESTIONS = [
    {"question": "Какой оператор выводит текст в Python?", "options": ["echo()", "print()", "console.log()", "write()"], "answer": 1, "explanation": "Функция print() выводит данные в консоль."},
    {"question": "Какой тип данных хранит целое число в Python?", "options": ["str", "float", "int", "bool"], "answer": 2, "explanation": "Тип int предназначен для целых чисел."},
    {"question": "Что вернёт выражение 3 > 5?", "options": ["True", "False", "3", "Ошибка"], "answer": 1, "explanation": "Число 3 не больше 5, поэтому результат False."},
    {"question": "Как создать список в Python?", "options": ["{}", "[]", "()", "<>"], "answer": 1, "explanation": "Списки создаются с помощью квадратных скобок."},
    {"question": "Какое ключевое слово объявляет функцию?", "options": ["function", "fun", "def", "define"], "answer": 2, "explanation": "В Python функции объявляются ключевым словом def."},
    {"question": "Какой тип данных обычно используют для числа с дробной частью?", "options": ["int", "float", "str", "bool"], "answer": 1, "explanation": "Тип float хранит числа с дробной частью."},
    {"question": "Чему равно выражение 7 % 2?", "options": ["3", "2", "1", "0"], "answer": 2, "explanation": "Оператор % возвращает остаток от деления."},
    {"question": "Какие значения принимает переменная i в цикле for i in range(3)?", "options": ["0, 1, 2", "1, 2, 3", "0, 1, 2, 3", "3"], "answer": 0, "explanation": "Правая граница range не включается."},
    {"question": "Как получить первый элемент списка items?", "options": ["items[1]", "items[0]", "items.first", "first(items)"], "answer": 1, "explanation": "Индексация списков начинается с нуля."},
    {"question": "Как добавить значение 5 в конец списка numbers?", "options": ["numbers.add(5)", "numbers.push(5)", "numbers.append(5)", "append(numbers, 5)"], "answer": 2, "explanation": "Метод append добавляет элемент в конец списка."},
    {"question": "Что вернёт len(\"code\")?", "options": ["3", "5", "Ошибка", "4"], "answer": 3, "explanation": "len возвращает количество символов в строке."},
    {"question": "Что делает оператор return в функции?", "options": ["Возвращает результат", "Повторяет цикл", "Создаёт список", "Печатает текст"], "answer": 0, "explanation": "return завершает функцию и передаёт результат вызывающему коду."},
    {"question": "Как получить значение по ключу name из словаря user?", "options": ["user.name", "user(name)", "user[\"name\"]", "user->name"], "answer": 2, "explanation": "Значение словаря читают по ключу в квадратных скобках."},
    {"question": "Какой оператор проверяет равенство двух значений?", "options": ["==", "=", ":=", "==="], "answer": 0, "explanation": "В Python оператор == сравнивает значения, а = присваивает значение."},
    {"question": "Когда продолжает выполняться цикл while?", "options": ["Один раз всегда", "Пока условие истинно", "Пока условие ложно", "Только после return"], "answer": 1, "explanation": "Цикл while повторяется, пока его условие истинно."},
]

CPP_QUESTIONS = [
    {"question": "С какой функции начинается выполнение программы C++?", "options": ["start()", "main()", "run()", "begin()"], "answer": 1, "explanation": "Точка входа программы на C++ — функция main()."},
    {"question": "Какой заголовок нужен для std::cout?", "options": ["<string>", "<iostream>", "<output>", "<stdio>"], "answer": 1, "explanation": "Потоки ввода и вывода подключаются заголовком iostream."},
    {"question": "Какой тип хранит целые числа?", "options": ["int", "string", "double", "bool"], "answer": 0, "explanation": "Для целых чисел используют тип int."},
    {"question": "Как вывести значение x через std::cout?", "options": ["std::cout >> x;", "print(x);", "std::cout << x;", "echo x;"], "answer": 2, "explanation": "Оператор << передаёт значение в поток вывода."},
    {"question": "Как записать проверку, что x равен 5?", "options": ["x = 5", "x == 5", "x := 5", "x equals 5"], "answer": 1, "explanation": "Оператор == сравнивает значения."},
    {"question": "Сколько раз выполнится цикл for (int i=0; i<3; i++)?", "options": ["2", "3", "4", "Бесконечно"], "answer": 1, "explanation": "Цикл выполняется для i, равных 0, 1 и 2."},
    {"question": "Какой символ обычно ставят в конце инструкции C++?", "options": [";", ":", ".", ","], "answer": 0, "explanation": "Большинство инструкций C++ завершаются точкой с запятой."},
    {"question": "Как считать значение x из стандартного ввода?", "options": ["std::cout << x;", "std::cin >> x;", "input(x);", "read << x;"], "answer": 1, "explanation": "Оператор >> считывает значение из std::cin."},
    {"question": "Какой тип хранит логическое значение true или false?", "options": ["char", "int", "bool", "float"], "answer": 2, "explanation": "Для логических значений используется bool."},
    {"question": "Как объявить массив из трёх целых чисел?", "options": ["int values[3];", "int values(3);", "array values = 3;", "int[3] values;"], "answer": 0, "explanation": "В простом объявлении массива размер указывают после имени в квадратных скобках."},
    {"question": "Что выполнится, если условие if окажется ложным и есть ветка else?", "options": ["Обе ветки", "Ветка else", "Ничего и программа остановится", "Только условие if"], "answer": 1, "explanation": "Ветка else выполняется, когда условие if ложно."},
    {"question": "Какой результат даст целочисленное выражение 7 / 2?", "options": ["3", "3.5", "4", "Ошибка"], "answer": 0, "explanation": "При делении двух int дробная часть отбрасывается."},
    {"question": "Какое слово используют, чтобы функция вернула значение?", "options": ["give", "return", "yield_value", "send"], "answer": 1, "explanation": "Ключевое слово return возвращает значение из функции."},
    {"question": "Какой заголовок объявляет std::string?", "options": ["<string>", "<text>", "<iostream>", "<char>"], "answer": 0, "explanation": "Тип std::string объявлен в заголовке string."},
    {"question": "Какой оператор увеличивает x на единицу?", "options": ["x =+ 1", "x++", "x == 1", "x <> 1"], "answer": 1, "explanation": "Постфиксный оператор ++ увеличивает значение на единицу."},
]

JS_QUESTIONS = [
    {"question": "Как вывести сообщение в консоль JavaScript?", "options": ["print()", "console.log()", "std::cout", "echo()"], "answer": 1, "explanation": "Для вывода в консоль JavaScript используют console.log()."},
    {"question": "Какое ключевое слово объявляет переменную, значение которой можно менять?", "options": ["let", "const", "static", "varname"], "answer": 0, "explanation": "Переменную с изменяемым значением обычно объявляют через let."},
    {"question": "Какое выражение строго сравнивает значения и типы?", "options": ["=", "==", "===", "!="], "answer": 2, "explanation": "Оператор === сравнивает и значение, и тип."},
    {"question": "Какими скобками записывают массив?", "options": ["{}", "[]", "()", "<>"], "answer": 1, "explanation": "Массив JavaScript записывают в квадратных скобках."},
    {"question": "Как объявить функцию?", "options": ["function greet() {}", "def greet():", "func greet()", "method greet()"], "answer": 0, "explanation": "Функцию можно объявить ключевым словом function."},
    {"question": "Чему равно выражение 5 === \"5\"?", "options": ["true", "false", "5", "Ошибка"], "answer": 1, "explanation": "Строгое сравнение учитывает тип: число и строка различаются."},
    {"question": "Чему равно [1, 2, 3].length?", "options": ["2", "3", "4", "undefined"], "answer": 1, "explanation": "Свойство length возвращает количество элементов массива."},
    {"question": "Что произойдёт при повторном присваивании переменной const?", "options": ["Значение изменится", "Будет ошибка", "Переменная станет let", "Ничего не произойдёт"], "answer": 1, "explanation": "Идентификатор, объявленный через const, нельзя переназначить."},
    {"question": "Сколько раз выполнится for (let i=0; i<3; i++)?", "options": ["2", "3", "4", "Бесконечно"], "answer": 1, "explanation": "Цикл выполняется для i, равных 0, 1 и 2."},
    {"question": "Какими символами ограничивают шаблонную строку?", "options": ["Одинарными кавычками", "Обратными кавычками", "Квадратными скобками", "Угловыми скобками"], "answer": 1, "explanation": "Шаблонные строки записывают в обратных кавычках."},
    {"question": "Как прочитать свойство name объекта user?", "options": ["user->name", "user[name] только", "user.name", "name(user)"], "answer": 2, "explanation": "Свойство объекта можно получить через точку: user.name."},
    {"question": "Что вернёт typeof 42?", "options": ["\"int\"", "\"number\"", "\"float\"", "\"integer\""], "answer": 1, "explanation": "В JavaScript числа имеют тип number."},
    {"question": "Как добавить элемент в конец массива items?", "options": ["items.append(x)", "items.push(x)", "items.add(x)", "push(items, x)"], "answer": 1, "explanation": "Метод push добавляет элемент в конец массива."},
    {"question": "Как вернуть значение из функции?", "options": ["send value", "return value", "print value", "break value"], "answer": 1, "explanation": "Ключевое слово return возвращает значение из функции."},
    {"question": "Что означает null в JavaScript?", "options": ["Ноль", "Отсутствующее значение, заданное явно", "Пустая строка", "Ложь"], "answer": 1, "explanation": "null обычно обозначает намеренное отсутствие значения."},
]


def course_questions(course):
    language = course["language"]
    if language == "cpp":
        return CPP_QUESTIONS
    if language == "javascript":
        return JS_QUESTIONS
    return QUESTIONS

def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DATABASE)
        g.db.row_factory = sqlite3.Row
        g.db.execute('PRAGMA foreign_keys=ON')
    return g.db

app.extensions["learning_db"] = get_db
app.register_blueprint(learning.bp)
app.register_blueprint(features.bp)


@app.before_request
def load_user():
    requested_language = request.args.get("lang")
    if requested_language in ("ru", "kk"):
        session["language"] = requested_language
    g.user = None
    if user_id := session.get("user_id"):
        g.user = get_db().execute("SELECT id,name,role FROM users WHERE id=?", (user_id,)).fetchone()
    if request.method == "POST":
        expected = session.get("csrf", "")
        submitted = request.form.get("csrf", "")
        if not expected or not hmac.compare_digest(expected.encode(), submitted.encode()):
            abort(400, "Форма устарела. Открой страницу заново.")


@app.after_request
def localize_response(response):
    if response.mimetype == "text/html" and session.get("language", "ru") == "kk":
        html = translate_html(response.get_data(as_text=True), "kk")
        html = html.replace('<html lang="ru">', '<html lang="kk">')
        response.set_data(html)
    return response


@app.get("/language/<language>")
def set_language(language):
    if language not in ("ru", "kk"):
        abort(404)
    session["language"] = language
    destination = request.args.get("next", "/")
    if not destination.startswith("/") or destination.startswith("//"):
        destination = "/"
    return redirect(destination)


def csrf_token():
    if "csrf" not in session:
        session["csrf"] = secrets.token_hex(32)
    return session["csrf"]


@app.teardown_appcontext
def close_db(error=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()

def init_db():
    db = sqlite3.connect(DATABASE)
    db.execute("""CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        email TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL,
        role TEXT NOT NULL DEFAULT 'student'
    )""")
    db.execute("""CREATE TABLE IF NOT EXISTS results (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        score INTEGER NOT NULL,
        total INTEGER NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(user_id) REFERENCES users(id)
    )""")
    result_columns = {column[1] for column in db.execute("PRAGMA table_info(results)")}
    if "course_id" not in result_columns:
        db.execute("ALTER TABLE results ADD COLUMN course_id INTEGER")
    demo = db.execute("SELECT id,password FROM users WHERE email=? AND role='admin'",
                      ("admin@codemaster.local",)).fetchone()
    if demo and check_password_hash(demo[1], "Admin123!"):
        db.execute("UPDATE users SET password=? WHERE id=?",
                   (generate_password_hash(secrets.token_hex(32)), demo[0]))
    db.commit()
    learning.init_learning(db)
    features.init_features(db)
    db.commit()
    db.close()

def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if g.user is None:
            flash("Сначала войдите в аккаунт.", "warning")
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapped

@app.context_processor
def inject_user():
    return {"current_user": g.user["name"] if g.user else None,
            "user_role": g.user["role"] if g.user else None,
            "language": session.get("language", "ru"), "csrf_token": csrf_token}

@app.route("/")
def index():
    return render_template("index.html", courses=learning.published_courses())

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        role = request.form.get("role", "student")
        if not name or not email or len(password) < 6 or role not in ("student", "teacher"):
            flash("Заполните все поля. Пароль должен содержать минимум 6 символов.", "danger")
        else:
            try:
                db = get_db()
                db.execute("INSERT INTO users(name,email,password,role) VALUES(?,?,?,?)",
                           (name, email, generate_password_hash(password), role))
                db.commit()
                flash("Аккаунт создан. Теперь войдите.", "success")
                return redirect(url_for("login", course=request.args.get("course", type=int)))
            except sqlite3.IntegrityError:
                db.rollback()
                flash("Пользователь с такой почтой уже существует.", "danger")
    return render_template("auth.html", mode="register")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        user = get_db().execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
        if user and check_password_hash(user["password"], password):
            language = session.get("language", "ru")
            session.clear()
            session["language"] = language
            session["user_id"] = user["id"]
            next_page = request.args.get("next", "")
            if next_page.startswith("/") and not next_page.startswith("//"):
                return redirect(next_page)
            if user["role"] == "teacher":
                return redirect(url_for("learning.studio"))
            if user["role"] == "student" and (course_id := request.args.get("course", type=int)):
                return redirect(url_for("learning.overview", course_id=course_id))
            return redirect(url_for("dashboard"))
        flash("Неверная почта или пароль.", "danger")
    return render_template("auth.html", mode="login")

@app.post("/logout")
def logout():
    language = session.get("language", "ru")
    session.clear()
    session["language"] = language
    flash("Вы вышли из аккаунта.", "success")
    return redirect(url_for("index"))

@app.route("/dashboard")
@login_required
def dashboard():
    db = get_db()
    results = db.execute("SELECT * FROM results WHERE user_id=? ORDER BY created_at DESC",
                         (session["user_id"],)).fetchall()
    total_tests = len(results)
    avg = round(sum(r["score"] / r["total"] * 100 for r in results) / total_tests) if total_tests else 0
    points = sum(r["score"] * 10 for r in results)
    return render_template("dashboard.html", results=results, total_tests=total_tests, avg=avg, points=points,
                           enrolled_courses=learning.my_courses(g.user["id"]))

@app.route("/courses")
def courses():
    return render_template("courses.html", courses=learning.published_courses())

@app.route("/quiz", methods=["GET", "POST"])
@login_required
def quiz():
    course_id = request.values.get("course_id", type=int)
    course = learning.course_record(course_id) if course_id else None
    questions = course_questions(course) if course else QUESTIONS
    if course:
        path = learning.course_path(course, g.user["id"])
        if not path["enrolled"]:
            flash("Сначала запишись на курс.", "warning")
            return redirect(url_for("learning.overview", course_id=course_id))
        if not path["theory_complete"]:
            flash("Сначала заверши теорию и задания в уроках курса.", "warning")
            return redirect(url_for("learning.overview", course_id=course_id))
    if request.method == "POST":
        score = sum(1 for i, q in enumerate(questions)
                    if request.form.get(f"q{i}") == str(q["answer"]))
        passed = score * 5 >= len(questions) * 4
        db = get_db()
        db.execute("INSERT INTO results(user_id,score,total,course_id) VALUES(?,?,?,?)",
                   (session["user_id"], score, len(questions), course_id))
        db.commit()
        return render_template("quiz_result.html", score=score, total=len(questions), questions=questions,
                               answers=request.form, course=course, passed=passed)
    return render_template("quiz.html", questions=questions, course=course)

@app.route("/admin")
@login_required
def admin():
    if g.user["role"] != "admin":
        flash("Доступ только для администратора.", "danger")
        return redirect(url_for("dashboard"))
    users = get_db().execute("SELECT id,name,email,role FROM users ORDER BY id DESC").fetchall()
    results = get_db().execute("""SELECT users.name, results.score, results.total, results.created_at
                                  FROM results JOIN users ON users.id=results.user_id
                                  ORDER BY results.created_at DESC LIMIT 20""").fetchall()
    return render_template("admin.html", users=users, results=results)

@app.post("/admin/users/<int:user_id>/role")
@login_required
def change_user_role(user_id):
    if g.user["role"] != "admin":
        abort(403)
    role = request.form.get("role")
    if role not in ("student", "teacher"):
        abort(400)
    if user_id == g.user["id"]:
        flash("Нельзя менять роль своей учётной записи.", "warning")
    else:
        db = get_db()
        db.execute("UPDATE users SET role=? WHERE id=?", (role, user_id))
        db.commit()
        flash("Роль пользователя обновлена.", "success")
    return redirect(url_for("admin"))

@app.cli.command("set-admin")
@click.argument("email")
@click.password_option()
def set_admin(email, password):
    """Set a password for the administrator account."""
    if len(password) < 10:
        raise click.ClickException("Пароль должен содержать минимум 10 символов.")
    connection = get_db()
    with connection:
        account = connection.execute("SELECT role FROM users WHERE email=?", (email,)).fetchone()
        if account and account["role"] != "admin":
            raise click.ClickException("Эта почта уже используется.")
        connection.execute("""
            INSERT INTO users(name,email,password,role) VALUES(?,?,?,'admin')
            ON CONFLICT(email) DO UPDATE SET password=excluded.password
        """, ("Администратор", email, generate_password_hash(password)))


init_db()

if __name__ == "__main__":
    app.run()

