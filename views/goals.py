from datetime import date, timedelta

import streamlit as st

from src.analytics import progress_ratio, trophy_for
from src.goals import add_goal, log_goal_progress, set_goal_status
from src.queries import get_goals

TROPHY_ICONS = {"gold": "🏆", "silver": "🥈", "bronze": "🥉"}


def _new_goal_form(conn, user_id):
    with st.form("new_goal_form", clear_on_submit=True):
        name = st.text_input("Goal").strip()
        section = st.selectbox("Section", ["personal", "finance"])
        target = st.number_input("Target value", min_value=0.01, value=100.0, step=1.0)
        unit = st.text_input("Unit (for example pages, km, EUR)").strip()
        start = st.date_input("Start date", value=date.today())
        has_deadline = st.checkbox("Set a deadline")
        deadline = st.date_input("Deadline", value=date.today() + timedelta(days=30))
        submitted = st.form_submit_button("Add goal")

    if submitted:
        if not name or not unit:
            st.error("Please enter a goal name and a unit.")
        elif has_deadline and deadline < start:
            st.error("The deadline cannot be before the start date.")
        else:
            add_goal(
                conn, user_id, name, section, target, unit, start,
                deadline if has_deadline else None,
            )
            conn.commit()
            st.success(f"Goal '{name}' added.")


def _log_progress_form(conn, user_id):
    active = [g for g in get_goals(conn, user_id) if g["status"] == "active"]
    if not active:
        st.info("Add an active goal first.")
        return

    labels = {g["goal_id"]: f"{g['name']} ({g['unit']})" for g in active}
    with st.form("goal_progress_form"):
        goal_id = st.selectbox("Goal", options=list(labels), format_func=lambda i: labels[i])
        update_date = st.date_input("Date", value=date.today(), max_value=date.today())
        value = st.number_input("Total so far (not just today's part)", min_value=0.0, value=0.0, step=1.0)
        note = st.text_input("Note (optional)").strip()
        submitted = st.form_submit_button("Save progress")

    if submitted:
        log_goal_progress(conn, user_id, goal_id, update_date, value, note or None)
        conn.commit()
        st.success("Progress saved. Saving the same date again overwrites it.")


def _goal_list(conn, user_id):
    goals = get_goals(conn, user_id)
    if not goals:
        st.info("No goals yet. Add one in the 'New goal' tab.")
        return

    for goal in goals:
        current = float(goal["current_value"])
        target = float(goal["target_value"])
        icon = TROPHY_ICONS.get(trophy_for(current, target), "")
        status = "" if goal["status"] == "active" else f" · {goal['status']}"

        st.markdown(f"**{icon} {goal['name']}** · {goal['section']}{status}")
        st.progress(
            progress_ratio(current, target),
            text=f"{current:g} / {target:g} {goal['unit']} ({current / target * 100:.0f}%)",
        )
        if goal["deadline"]:
            st.caption(f"Deadline: {goal['deadline']}")

        goal_id = goal["goal_id"]
        if goal["status"] == "active":
            left, right, _ = st.columns([1, 1, 4])
            if left.button("Achieved", key=f"achieved_{goal_id}"):
                set_goal_status(conn, user_id, goal_id, "achieved")
                conn.commit()
                st.rerun()
            if right.button("Drop", key=f"drop_{goal_id}"):
                set_goal_status(conn, user_id, goal_id, "dropped")
                conn.commit()
                st.rerun()
        elif st.button("Reactivate", key=f"reactivate_{goal_id}"):
            set_goal_status(conn, user_id, goal_id, "active")
            conn.commit()
            st.rerun()
        st.divider()


def render(conn, user_id):
    st.header("Goals")
    tab_list, tab_log, tab_new = st.tabs(["Goals", "Log progress", "New goal"])
    with tab_new:
        _new_goal_form(conn, user_id)
    with tab_log:
        _log_progress_form(conn, user_id)
    with tab_list:
        _goal_list(conn, user_id)
