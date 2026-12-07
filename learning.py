import json
from pathlib import Path

from flask import Blueprint, abort, current_app, flash, g, redirect, render_template, request, url_for

bp = Blueprint("learning", __name__)
ROOT = Path(__file__).resolve().parent

PROGRAM = """
    SELECT m.id AS module_id, m.title AS module_title,
           l.id AS lesson_id, l.title AS lesson_title,
           s.id AS step_id, s.title AS step_title, s.revision, s.answer != '' AS task, s.choices IS NOT NULL AS quiz
    FROM modules m
    LEFT JOIN lessons l ON l.module_id=m.id
    LEFT JOIN steps s ON s.lesson_id=l.id
    WHERE m.course_id=? ORDER BY m.id, l.id, s.id
"""


def add_modules(connection, course_id, modules):
    for module_title, lessons in modules:
        module_id = connection.execute("INSERT INTO modules(course_id,title) VALUES(?,?)",
                                       (course_id, module_title)).lastrowid
        for lesson_title, steps in lessons:
            lesson_id = connection.execute("INSERT INTO lessons(module_id,title) VALUES(?,?)",
                                           (module_id, lesson_title)).lastrowid
            for title, body, answer, *choices in steps:
                connection.execute("""
                    INSERT INTO steps(lesson_id,title,body,answer,choices) VALUES(?,?,?,?,?)
                """, (lesson_id, title, body, answer,
                      json.dumps(choices[0], ensure_ascii=False) if choices else None))


def init_learning(connection):
    connection.executescript((ROOT / "learning.sql").read_text(encoding="utf-8"))
    with connection:
        connection.execute("BEGIN IMMEDIATE")
        columns = {column[1] for column in connection.execute("PRAGMA table_info(steps)")}
        if "choices" not in columns:
            connection.execute("ALTER TABLE steps ADD COLUMN choices TEXT")
        course_columns = {column[1] for column in connection.execute("PRAGMA table_info(courses)")}
        if "language" not in course_columns:
            connection.execute("ALTER TABLE courses ADD COLUMN language TEXT NOT NULL DEFAULT ''")
        if not connection.execute("SELECT 1 FROM courses LIMIT 1").fetchone():
            for course in json.loads((ROOT / "starter_courses.json").read_text(encoding="utf-8")):
                course_id = connection.execute(
                    "INSERT INTO courses(title,description,level,published) VALUES(?,?,?,1)",
                    (course["title"], course["description"], "Начальный"),
                ).lastrowid
                add_modules(connection, course_id, course["modules"])
        for course_id, course_title in connection.execute(
            "SELECT id,title FROM courses WHERE language=''"
        ).fetchall():
            title = course_title.lower()
            language = ("python" if "python" in title else
                        "cpp" if "c++" in title else
                        "javascript" if "javascript" in title or "js" in title else "")
            connection.execute("UPDATE courses SET language=? WHERE id=?", (language, course_id))
        applied = connection.execute(
            "INSERT OR IGNORE INTO learning_updates(name) VALUES(?)", ("extended-curriculum-v1",)
        ).rowcount
        if applied:
            bundle = json.loads((ROOT / "extended_courses.json").read_text(encoding="utf-8"))
            for course_id, modules in bundle.items():
                if connection.execute(
                    "SELECT 1 FROM courses WHERE id=? AND owner_id IS NULL", (course_id,)
                ).fetchone():
                    add_modules(connection, course_id, modules)

        practice_update = connection.execute(
            "INSERT OR IGNORE INTO learning_updates(name) VALUES(?)",
            ("deeper-theory-practice-v2",),
        ).rowcount
        if practice_update:
            bundle = json.loads((ROOT / "practice_courses.json").read_text(encoding="utf-8"))
            for course_id, modules in bundle.items():
                if connection.execute(
                    "SELECT 1 FROM courses WHERE id=? AND owner_id IS NULL", (course_id,)
                ).fetchone():
                    add_modules(connection, course_id, modules)



def db():
    return current_app.extensions["learning_db"]()


def published_courses():
    return db().execute("SELECT * FROM courses WHERE published=1 ORDER BY id").fetchall()


def current_user(role=None):
    if g.user is None:
        return None
    if role and g.user["role"] != role:
        abort(403)
    return g.user


def course_record(course_id):
    course = db().execute("SELECT * FROM courses WHERE id=?", (course_id,)).fetchone()
    if not course:
        abort(404)
    return course


def can_edit(course):
    return g.user is not None and (
        g.user["role"] == "admin"
        or g.user["role"] == "teacher"
    )


def program(course_id):
    return db().execute(PROGRAM, (course_id,)).fetchall()


def progress(course_id):
    rows = program(course_id)
    steps = [row for row in rows if row["step_id"] is not None]
    done = set()
    enrolled = False
    if g.user is not None:
        user_id = g.user["id"]
        enrolled = db().execute(
            "SELECT 1 FROM enrollments WHERE user_id=? AND course_id=?", (user_id, course_id)
        ).fetchone() is not None
        if enrolled:
            done = {row[0] for row in db().execute("""
                SELECT s.id FROM completed_steps p JOIN steps s ON s.id=p.step_id
                JOIN lessons l ON l.id=s.lesson_id JOIN modules m ON m.id=l.module_id
                WHERE p.user_id=? AND m.course_id=? AND s.revision=p.revision
            """, (user_id, course_id))}
    return rows, steps, done, enrolled


def my_courses(user_id):
    courses = db().execute("""
        SELECT c.* FROM courses c JOIN enrollments e ON e.course_id=c.id
        WHERE e.user_id=? AND c.published=1 ORDER BY c.id
    """, (user_id,))
    result = []
    for course in courses:
        _, steps, done, _ = progress(course["id"])
        result.append((course, len(done), len(steps), course_path(course, user_id, steps, done)))
    return result


def course_path(course, user_id, steps=None, done=None):
    if steps is None or done is None:
        steps = [row for row in program(course["id"]) if row["step_id"] is not None]
        done = {row[0] for row in db().execute("""
            SELECT s.id FROM completed_steps p JOIN steps s ON s.id=p.step_id
            JOIN lessons l ON l.id=s.lesson_id JOIN modules m ON m.id=l.module_id
            WHERE p.user_id=? AND m.course_id=? AND s.revision=p.revision
        """, (user_id, course["id"]))}
    enrolled = db().execute(
        "SELECT 1 FROM enrollments WHERE user_id=? AND course_id=?",
        (user_id, course["id"]),
    ).fetchone() is not None
    theory_steps = [row for row in steps if not (row["task"] and not row["quiz"])]
    practice_steps = [row for row in steps if row["task"] and not row["quiz"]]
    theory_done = sum(row["step_id"] in done for row in theory_steps)
    practice_done = sum(row["step_id"] in done for row in practice_steps)

    best_test = db().execute(
        "SELECT score,total FROM results WHERE user_id=? AND course_id=? ORDER BY score * 1.0 / total DESC, created_at DESC LIMIT 1",
        (user_id, course["id"]),
    ).fetchone()
    attempts = db().execute(
        "SELECT COUNT(*) FROM results WHERE user_id=? AND course_id=?",
        (user_id, course["id"]),
    ).fetchone()[0]
    test_passed = bool(best_test and best_test["score"] * 5 >= best_test["total"] * 4)

    external_tasks = []
    completed_external = 0
    import features
    practice_language = features.course_language(course)
    if practice_language == "python":
        external_tasks = features.EXERCISES
        full_scores = {
            row["exercise_slug"] for row in db().execute(
                "SELECT exercise_slug,MAX(score) AS best FROM code_submissions WHERE user_id=? AND course_id=? AND language='python' GROUP BY exercise_slug",
                (user_id, course["id"]),
            ) if row["best"] == next(
                (len(task["tests"]) for task in external_tasks if task["slug"] == row["exercise_slug"]), -1
            )
        }
        completed_external = len(full_scores)
    elif practice_language in features.LANGUAGE_EXERCISES:
        external_tasks = features.LANGUAGE_EXERCISES[practice_language]
        completed_external = db().execute(
            "SELECT COUNT(DISTINCT exercise_slug) FROM code_submissions WHERE user_id=? AND course_id=? AND language=?",
            (user_id, course["id"], practice_language),
        ).fetchone()[0]

    practice_total = len(practice_steps) + len(external_tasks)
    practice_done += completed_external
    lab_submitted = db().execute(
        "SELECT 1 FROM lab_submissions WHERE user_id=? AND course_id=? LIMIT 1",
        (user_id, course["id"]),
    ).fetchone() is not None
    theory_complete = theory_done == len(theory_steps)
    practice_complete = practice_done == practice_total
    return {
        "theory_done": theory_done,
        "theory_total": len(theory_steps),
        "theory_complete": theory_complete,
        "test_attempts": attempts,
        "best_test": best_test,
        "test_passed": test_passed,
        "test_threshold": 12,
        "test_total": 15,
        "practice_done": practice_done,
        "practice_total": practice_total,
        "practice_complete": practice_complete,
        "practice_language": practice_language,
        "steps_done": len(done),
        "steps_total": len(steps),
        "overall_percent": round(len(done) * 100 / len(steps)) if steps else 0,
        "lab_unlocked": enrolled and theory_complete and test_passed and practice_complete,
        "lab_submitted": lab_submitted,
        "enrolled": enrolled,
    }


@bp.get("/courses/<int:course_id>")
def overview(course_id):
    course = course_record(course_id)
    editable = can_edit(course)
    if not course["published"] and not editable:
        abort(404)
    rows, steps, done, enrolled = progress(course_id)
    path = course_path(course, g.user["id"], steps, done) if g.user is not None else None
    if enrolled and path:
        theory_resume = next((row for row in steps if row["step_id"] not in done
                              and not (row["task"] and not row["quiz"])), None)
        practice_resume = next((row for row in steps if row["step_id"] not in done
                                and row["task"] and not row["quiz"]), None)
        resume = theory_resume or (practice_resume if path["test_passed"] else None)
    else:
        resume = next((row for row in steps if row["step_id"] not in done), steps[0] if steps else None)
    return render_template("course.html", course=course, rows=rows, steps=steps, done=done,
                           enrolled=enrolled, resume=resume, editable=editable, path=path)


@bp.post("/courses/<int:course_id>/enroll")
def enroll(course_id):
    user = current_user("student")
    if user is None:
        return redirect(url_for("login"))
    connection = db()
    with connection:
        connection.execute("BEGIN IMMEDIATE")
        course = course_record(course_id)
        if not course["published"]:
            abort(404)
        connection.execute("INSERT OR IGNORE INTO enrollments VALUES (?,?)",
                           (user["id"], course_id))
    return redirect(url_for(".overview", course_id=course_id))


@bp.route("/courses/<int:course_id>/steps/<int:step_id>", methods=["GET", "POST"])
def study(course_id, step_id):
    if g.user is None:
        return redirect(url_for("login"))
    connection = db()
    with connection:
        if request.method == "POST":
            connection.execute("BEGIN IMMEDIATE")
        course = course_record(course_id)
        editable = can_edit(course)
        if not course["published"] and not editable:
            abort(404)
        rows, steps, done, enrolled = progress(course_id)
        position = next((i for i, row in enumerate(steps) if row["step_id"] == step_id), None)
        if position is None:
            abort(404)
        step = connection.execute("SELECT * FROM steps WHERE id=?", (step_id,)).fetchone()
        if enrolled and step["answer"] and not step["choices"]:
            path = course_path(course, g.user["id"], steps, done)
            if not path["test_passed"]:
                flash("Сначала заверши теорию и сдай контрольный тест.", "warning")
                return redirect(url_for(".overview", course_id=course_id))
        if request.method == "POST":
            if not enrolled or g.user["role"] != "student":
                abort(403)
            if request.form.get("revision") != str(step["revision"]):
                flash("Шаг обновился. Проверь задание и попробуй снова.", "warning")
            elif request.form.get("answer", "").strip() != step["answer"]:
                flash("Ответ пока не принят. Попробуй ещё раз.", "warning")
            else:
                connection.execute("""
                    INSERT INTO completed_steps VALUES(?,?,?)
                    ON CONFLICT(user_id,step_id) DO UPDATE SET revision=excluded.revision
                """, (g.user["id"], step_id, step["revision"]))
                flash("Ответ принят." if step["answer"] else "Шаг пройден.", "success")
                if not step["answer"] and position + 1 < len(steps):
                    return redirect(url_for(".study", course_id=course_id,
                                            step_id=steps[position + 1]["step_id"]))
            return redirect(url_for(".study", course_id=course_id, step_id=step_id))
    return render_template("study.html", course=course, rows=rows, steps=steps, done=done,
                           step=step, task=bool(step["answer"]), position=position,
                           choices=json.loads(step["choices"]) if step["choices"] else [],
                           preview=not enrolled, editable=editable)


def author():
    if g.user is None:
        return False
    if g.user["role"] not in ("teacher", "admin"):
        abort(403)
    return True


@bp.get("/teach")
def studio():
    if not author():
        return redirect(url_for("login"))
    records = db().execute("SELECT * FROM courses ORDER BY id DESC")
    return render_template("studio.html", courses=records.fetchall())


@bp.route("/teach/new", methods=["GET", "POST"])
@bp.route("/teach/<int:course_id>", methods=["GET", "POST"])
def edit(course_id=None):
    if not author():
        return redirect(url_for("login"))
    connection = db()
    course = course_record(course_id) if course_id is not None else None
    if course is not None and not can_edit(course):
        abort(403)
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        description = request.form.get("description", "").strip()
        level = request.form.get("level", "")
        language = request.form.get("language", "")
        action = request.form.get("action", "save")
        if action == "save" and (not title or not description or level not in LEVELS or language not in LANGUAGES):
            flash("Заполни название, описание, уровень и профиль курса.", "warning")
        else:
            with connection:
                connection.execute("BEGIN IMMEDIATE")
                if course is None:
                    if action != "save":
                        abort(400)
                    course_id = connection.execute("""
                        INSERT INTO courses(owner_id,title,description,level,language) VALUES(?,?,?,?,?)
                    """, (g.user["id"], title, description, level, language)).lastrowid
                elif action == "save":
                    connection.execute("UPDATE courses SET title=?,description=?,level=?,language=? WHERE id=?",
                                       (title, description, level, language, course_id))
                elif action == "publish":
                    if not any(row["step_id"] is not None for row in program(course_id)):
                        flash("Добавь хотя бы один шаг перед публикацией.", "warning")
                        return redirect(url_for(".edit", course_id=course_id))
                    connection.execute("UPDATE courses SET published=1 WHERE id=?", (course_id,))
                elif action == "unpublish":
                    connection.execute("UPDATE courses SET published=0 WHERE id=?", (course_id,))
                else:
                    abort(400)
            flash("Изменения сохранены.", "success")
            return redirect(url_for(".edit", course_id=course_id))
    return render_template("edit_course.html", course=course, levels=LEVELS, languages=LANGUAGES,
                           rows=program(course_id) if course is not None else [])


@bp.post("/teach/<int:course_id>/delete")
def delete_course(course_id):
    if not author():
        return redirect(url_for("login"))
    course = course_record(course_id)
    if not can_edit(course):
        abort(403)
    connection = db()
    with connection:
        connection.execute("""
            DELETE FROM completed_steps
            WHERE step_id IN (
                SELECT s.id FROM steps s
                JOIN lessons l ON l.id=s.lesson_id
                JOIN modules m ON m.id=l.module_id
                WHERE m.course_id=?
            )
        """, (course_id,))
        connection.execute("DELETE FROM enrollments WHERE course_id=?", (course_id,))
        connection.execute("DELETE FROM results WHERE course_id=?", (course_id,))
        connection.execute("DELETE FROM code_submissions WHERE course_id=?", (course_id,))
        connection.execute("DELETE FROM lab_submissions WHERE course_id=?", (course_id,))
        connection.execute("DELETE FROM courses WHERE id=?", (course_id,))
    flash("Курс и связанные с ним материалы удалены.", "success")
    return redirect(url_for(".studio"))


LEVELS = ("Начальный", "Средний", "Продвинутый")
LANGUAGES = {"": "Общий курс", "python": "Python", "cpp": "C++", "javascript": "JavaScript"}
ITEMS = {
    "module": ("modules", "course_id", "Модуль"),
    "lesson": ("lessons", "module_id", "Урок"),
    "step": ("steps", "lesson_id", "Шаг"),
}


@bp.route("/teach/<int:course_id>/<kind>/<int:parent_id>", methods=["GET", "POST"])
@bp.route("/teach/<int:course_id>/<kind>/<int:parent_id>/<int:item_id>", methods=["GET", "POST"])
def edit_item(course_id, kind, parent_id, item_id=None):
    if not author():
        return redirect(url_for("login"))
    if not can_edit(course_record(course_id)):
        abort(403)
    if kind not in ITEMS:
        abort(404)
    rows = program(course_id)
    valid_parents = {
        "module": {course_id},
        "lesson": {row["module_id"] for row in rows},
        "step": {row["lesson_id"] for row in rows},
    }
    if parent_id not in valid_parents[kind]:
        abort(404)
    table, parent, label = ITEMS[kind]
    connection = db()
    item = None
    if item_id is not None:
        item = connection.execute(f"SELECT * FROM {table} WHERE id=? AND {parent}=?",
                                  (item_id, parent_id)).fetchone()
        if item is None:
            abort(404)
    if request.method == "POST":
        if request.form.get("action") == "delete":
            if item is None:
                abort(400)
            with connection:
                if kind == "step":
                    connection.execute("DELETE FROM completed_steps WHERE step_id=?", (item_id,))
                else:
                    step_scope = ("SELECT s.id FROM steps s JOIN lessons l ON l.id=s.lesson_id "
                                  "JOIN modules m ON m.id=l.module_id WHERE m.course_id=?")
                    params = [course_id]
                    if kind == "lesson":
                        step_scope += " AND l.id=?"
                        params.append(parent_id)
                    elif kind == "module":
                        step_scope += " AND m.id=?"
                        params.append(item_id)
                    connection.execute(
                        f"DELETE FROM completed_steps WHERE step_id IN ({step_scope})", params
                    )
                connection.execute(f"DELETE FROM {table} WHERE id=?", (item_id,))
            flash(f"{label} удалён.", "success")
            return redirect(url_for(".edit", course_id=course_id))
        title = request.form.get("title", "").strip()
        body = request.form.get("body", "").strip()
        step_type = request.form.get("type", "theory")
        answer = request.form.get("answer", "").strip() if step_type in ("task", "quiz") else ""
        choices = [line.strip() for line in request.form.get("choices", "").splitlines() if line.strip()]
        invalid_quiz = step_type == "quiz" and (
            not 2 <= len(choices) <= 8 or len(set(choices)) != len(choices)
            or any(len(choice) > 200 for choice in choices) or answer not in choices
        )
        choice_data = json.dumps(choices, ensure_ascii=False) if step_type == "quiz" else None
        if kind == "step" and invalid_quiz:
            flash("Укажи от 2 до 8 разных вариантов и впиши один из них как правильный ответ.", "warning")
        elif not title or (kind == "step" and (not body or (step_type == "task" and not answer))):
            flash("Заполни обязательные поля.", "warning")
        else:
            with connection:
                if kind == "step" and item is not None:
                    connection.execute("""
                        UPDATE steps SET title=?,body=?,answer=?,choices=?,
                            revision=revision+(answer!=? OR choices IS NOT ?) WHERE id=?
                    """, (title, body, answer, choice_data, answer, choice_data, item_id))
                elif kind == "step":
                    connection.execute("INSERT INTO steps(lesson_id,title,body,answer,choices) VALUES(?,?,?,?,?)",
                                       (parent_id, title, body, answer, choice_data))
                elif item is not None:
                    connection.execute(f"UPDATE {table} SET title=? WHERE id=?", (title, item_id))
                else:
                    connection.execute(f"INSERT INTO {table}({parent},title) VALUES(?,?)", (parent_id, title))
            return redirect(url_for(".edit", course_id=course_id))
    return render_template("edit_item.html", course_id=course_id, item=item, kind=kind, label=label,
                           choices_text="\n".join(json.loads(item["choices"]))
                           if kind == "step" and item and item["choices"] else "")


