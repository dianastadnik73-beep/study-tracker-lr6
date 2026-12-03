from datetime import date
import pandas as pd
import streamlit as st
from db import (
    add_subject,
    add_task,
    delete_subject,
    delete_task,
    get_subjects,
    get_tasks,
    init_db,
    update_task_status,
)

st.set_page_config(page_title="Трекер навчальних завдань", page_icon="📚", layout="wide")
init_db()

st.sidebar.title("Навігація")
page = st.sidebar.radio(
    "Оберіть розділ:",
    ["Усі завдання та статистика", "Додати завдання / предмет", "Про автора"],
)

if page == "Усі завдання та статистика":
    st.title("📚 Трекер навчальних завдань та дедлайнів")

    all_tasks = get_tasks()
    total_count = len(all_tasks)
    done_count = sum(1 for t in all_tasks if t["status"] == "Виконано")
    in_progress_count = sum(1 for t in all_tasks if t["status"] == "У процесі")

    c1, c2, c3 = st.columns(3)
    c1.metric("Усього завдань", total_count)
    c2.metric("Виконано", done_count)
    c3.metric("У процесі", in_progress_count)

    st.divider()
    st.subheader("Фільтрація та пошук")

    subjects = get_subjects()
    subject_options = {"Усі предмети": None}
    for subj in subjects:
        subject_options[subj["name"]] = subj["id"]

    f1, f2, f3 = st.columns(3)
    with f1:
        selected_subject_label = st.selectbox("Предмет", list(subject_options.keys()))
    with f2:
        selected_status = st.selectbox("Статус", ["Усі", "Заплановано", "У процесі", "Виконано"])
    with f3:
        search_query = st.text_input("Пошук за назвою завдання")

    filtered_tasks = get_tasks(
        subject_id=subject_options[selected_subject_label],
        status=selected_status,
        search=search_query,
    )

    if not filtered_tasks:
        st.info("За вибраними параметрами завдань не знайдено.")
    else:
        df = pd.DataFrame(filtered_tasks)[
            ["id", "title", "subject_name", "deadline", "priority", "status"]
        ].rename(
            columns={
                "id": "ID",
                "title": "Завдання",
                "subject_name": "Предмет",
                "deadline": "Дедлайн",
                "priority": "Пріоритет",
                "status": "Статус",
            }
        )
        st.dataframe(df, use_container_width=True, hide_index=True)

        # Статистика по предметах
        st.subheader("Кількість завдань за предметами")
        chart_data = df.groupby("Предмет")["ID"].count()
        st.bar_chart(chart_data)

        st.divider()
        st.subheader("Оновлення статусу або видалення завдання")

        task_labels = {
            f"[{t['id']}] {t['title']} ({t['subject_name']})": t for t in filtered_tasks
        }
        chosen_label = st.selectbox("Оберіть завдання для редагування", list(task_labels.keys()))
        chosen_task = task_labels[chosen_label]

        u1, u2 = st.columns([2, 1])
        with u1:
            statuses = ["Заплановано", "У процесі", "Виконано"]
            current_index = statuses.index(chosen_task["status"]) if chosen_task["status"] in statuses else 0
            new_status = st.selectbox("Новий статус", statuses, index=current_index)
            if st.button("Оновити статус"):
                update_task_status(chosen_task["id"], new_status)
                st.success("Статус завдання оновлено.")
                st.rerun()

        with u2:
            st.write("Небезпечна дія:")
            if st.button("Видалити обране завдання", type="secondary"):
                delete_task(chosen_task["id"])
                st.warning("Завдання видалено.")
                st.rerun()

elif page == "Додати завдання / предмет":
    st.title("➕ Додавання нових записів")

    subjects = get_subjects()
    if not subjects:
        st.warning("Спочатку додайте хоча б один предмет нижче.")
    else:
        st.subheader("Нове навчальне завдання")
        with st.form("add_task_form", clear_on_submit=True):
            title = st.text_input("Назва завдання *")
            subject_map = {s["name"]: s["id"] for s in subjects}
            subject_name = st.selectbox("Предмет *", list(subject_map.keys()))
            deadline = st.date_input("Дедлайн *", value=date.today())
            priority = st.selectbox("Пріоритет", ["Низький", "Середній", "Високий"], index=1)
            status = st.selectbox("Початковий статус", ["Заплановано", "У процесі", "Виконано"], index=1)
            submitted_task = st.form_submit_button("Зберегти завдання")

            if submitted_task:
                ok, msg = add_task(
                    title=title,
                    subject_id=subject_map[subject_name],
                    deadline=deadline.isoformat(),
                    priority=priority,
                    status=status,
                )
                if ok:
                    st.success(msg)
                else:
                    st.error(msg)

    st.divider()
    st.subheader("Керування предметами (довідник)")

    with st.form("add_subject_form", clear_on_submit=True):
        subj_name = st.text_input("Назва нового предмета *")
        teacher_name = st.text_input("Викладач *")
        submitted_subj = st.form_submit_button("Додати предмет")

        if submitted_subj:
            ok, msg = add_subject(subj_name, teacher_name)
            if ok:
                st.success(msg)
                st.rerun()
            else:
                st.error(msg)

    if subjects:
        st.write("**Наявні предмети в базі даних:**")
        for subj in subjects:
            col_a, col_b = st.columns([4, 1])
            col_a.write(f"• **{subj['name']}** — {subj['teacher']}")
            if col_b.button("Видалити", key=f"del_subj_{subj['id']}"):
                ok, msg = delete_subject(subj["id"])
                if ok:
                    st.success(msg)
                    st.rerun()
                else:
                    st.error(msg)

elif page == "Про автора":
    st.title("👩‍💻 Про автора та проєкт")
    st.write("**Авторка:** Діана Стадник")
    st.write("**Навчальний заклад:** Гусятинський коледж ТНТУ ім. Івана Пулюя")
    st.write("**Дисципліна:** Інформаційні технології (Лабораторна робота № 6)")
    st.divider()
    st.subheader("Призначення та структура застосунку")
    st.write(
        "Вебзастосунок призначений для планування навчальних завдань, контролю дедлайнів "
        "та відстеження прогресу виконання лабораторних і розрахункових робіт за дисциплінами."
    )
    st.markdown(
        """
        **Архітектура бази даних (`SQLite`):**
        - Таблиця `subjects` (`id` PK, `name`, `teacher`) — довідник навчальних дисциплін.
        - Таблиця `tasks` (`id` PK, `title`, `subject_id` FK, `deadline`, `priority`, `status`) — перелік завдань із посиланням на дисципліну (`ON DELETE RESTRICT`).
        """
    )