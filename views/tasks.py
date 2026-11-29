from datetime import date

import streamlit as st

from src.queries import get_tasks
from src.tasks import add_task, delete_task, set_task_done


def _task_row(conn, user_id, task, label):
    left, right = st.columns([0.9, 0.1])
    checked = left.checkbox(label, value=task["done"], key=f"task_{task['task_id']}")
    if checked != task["done"]:
        set_task_done(conn, user_id, task["task_id"], checked)
        conn.commit()
        st.rerun()
    if right.button("🗑", key=f"delete_{task['task_id']}", help="Delete this task"):
        delete_task(conn, user_id, task["task_id"])
        conn.commit()
        st.rerun()


def render(conn, user_id):
    st.header("Tasks")

    with st.form("add_task_form", clear_on_submit=True):
        title = st.text_input("New task").strip()
        planned_date = st.date_input("Planned date", value=date.today())
        submitted = st.form_submit_button("Add task")

    if submitted:
        if not title:
            st.error("Please enter a task.")
        else:
            add_task(conn, user_id, title, planned_date)
            conn.commit()
            st.success("Task added.")

    tasks = get_tasks(conn, user_id)
    open_tasks = [t for t in tasks if not t["done"]]
    done_tasks = [t for t in tasks if t["done"]]
    today = date.today()

    st.subheader("To do")
    if not open_tasks:
        st.info("Nothing left to do.")
    for task in open_tasks:
        label = f"{task['title']}  ·  {task['planned_date']}"
        if task["planned_date"] < today:
            label += "  ⚠️ overdue"
        _task_row(conn, user_id, task, label)

    if done_tasks:
        st.subheader("Done in the last 7 days")
        for task in done_tasks:
            _task_row(conn, user_id, task, f"~~{task['title']}~~")