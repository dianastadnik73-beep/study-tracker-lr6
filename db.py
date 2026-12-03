import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parent / "study_tracker.db"


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_db() -> None:
    with get_connection() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS subjects (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                teacher TEXT NOT NULL
            );
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                subject_id INTEGER NOT NULL,
                deadline TEXT NOT NULL,
                priority TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'У процесі',
                FOREIGN KEY (subject_id) REFERENCES subjects (id) ON DELETE RESTRICT
            );
            """
        )

        # Заповнюємо початковими демонстраційними даними, якщо таблиці порожні
        subjects_count = conn.execute("SELECT COUNT(*) FROM subjects;").fetchone()[0]
        if subjects_count == 0:
            demo_subjects = [
                ("Інформаційні технології", "Викладач ІТ"),
                ("Математичний аналіз", "Викладач МА"),
                ("Дискретна математика", "Викладач ДМ"),
                ("Операційні системи", "Викладач ОС"),
            ]
            conn.executemany(
                "INSERT INTO subjects (name, teacher) VALUES (?, ?);",
                demo_subjects,
            )

        tasks_count = conn.execute("SELECT COUNT(*) FROM tasks;").fetchone()[0]
        if tasks_count == 0:
            demo_tasks = [
                ("Лабораторна робота № 4 (Зовнішні API)", 1, "2026-12-01", "Високий", "Виконано"),
                ("Лабораторна робота № 5 (FastAPI REST API)", 1, "2026-12-03", "Високий", "Виконано"),
                ("Лабораторна робота № 6 (Streamlit Cloud)", 1, "2026-12-05", "Високий", "У процесі"),
                ("Розрахункова робота з інтегралів", 2, "2026-12-08", "Середній", "У процесі"),
                ("Побудова графів та матриць суміжності", 3, "2026-12-10", "Низький", "Заплановано"),
                ("Налаштування середовища у VirtualBox", 4, "2026-12-12", "Середній", "Виконано"),
            ]
            conn.executemany(
                """
                INSERT INTO tasks (title, subject_id, deadline, priority, status)
                VALUES (?, ?, ?, ?, ?);
                """,
                demo_tasks,
            )


def get_subjects() -> list[dict]:
    with get_connection() as conn:
        rows = conn.execute("SELECT id, name, teacher FROM subjects ORDER BY name;").fetchall()
        return [dict(row) for row in rows]


def add_subject(name: str, teacher: str) -> tuple[bool, str]:
    clean_name = name.strip()
    clean_teacher = teacher.strip()
    if len(clean_name) < 2 or len(clean_teacher) < 2:
        return False, "Назва предмета та ПІБ викладача мають містити щонайменше 2 символи."
    try:
        with get_connection() as conn:
            conn.execute(
                "INSERT INTO subjects (name, teacher) VALUES (?, ?);",
                (clean_name, clean_teacher),
            )
        return True, f"Предмет «{clean_name}» успішно додано."
    except sqlite3.IntegrityError:
        return False, "Такий предмет уже існує в базі даних."


def delete_subject(subject_id: int) -> tuple[bool, str]:
    with get_connection() as conn:
        used = conn.execute(
            "SELECT COUNT(*) FROM tasks WHERE subject_id = ?;", (subject_id,)
        ).fetchone()[0]
        if used > 0:
            return (
                False,
                f"Неможливо видалити предмет: до нього прив'язано завдань — {used}. Спочатку видаліть або перенесіть їх.",
            )
        conn.execute("DELETE FROM subjects WHERE id = ?;", (subject_id,))
    return True, "Предмет видалено."


def get_tasks(
    subject_id: int | None = None,
    status: str | None = None,
    search: str = "",
) -> list[dict]:
    query = """
        SELECT
            t.id,
            t.title,
            t.subject_id,
            s.name AS subject_name,
            t.deadline,
            t.priority,
            t.status
        FROM tasks t
        JOIN subjects s ON t.subject_id = s.id
        WHERE 1=1
    """
    params: list = []

    if subject_id is not None:
        query += " AND t.subject_id = ?"
        params.append(subject_id)

    if status and status != "Усі":
        query += " AND t.status = ?"
        params.append(status)

    if search.strip():
        query += " AND LOWER(t.title) LIKE ?"
        params.append(f"%{search.strip().lower()}%")

    query += " ORDER BY t.deadline ASC, t.id DESC;"

    with get_connection() as conn:
        rows = conn.execute(query, params).fetchall()
        return [dict(row) for row in rows]


def add_task(
    title: str, subject_id: int, deadline: str, priority: str, status: str
) -> tuple[bool, str]:
    clean_title = title.strip()
    if len(clean_title) < 3:
        return False, "Назва завдання має містити щонайменше 3 символи."
    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO tasks (title, subject_id, deadline, priority, status)
            VALUES (?, ?, ?, ?, ?);
            """,
            (clean_title, subject_id, deadline, priority, status),
        )
    return True, f"Завдання «{clean_title}» додано до трекера."


def update_task_status(task_id: int, new_status: str) -> None:
    with get_connection() as conn:
        conn.execute(
            "UPDATE tasks SET status = ? WHERE id = ?;",
            (new_status, task_id),
        )


def delete_task(task_id: int) -> None:
    with get_connection() as conn:
        conn.execute("DELETE FROM tasks WHERE id = ?;", (task_id,))