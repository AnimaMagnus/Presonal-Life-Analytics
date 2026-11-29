from datetime import date, timedelta

import pandas as pd
import streamlit as st

from src.analytics import current_streak
from src.checkin import save_checkin, save_habit_counts
from src.db import get_connection
from src.habit import find_habit, save_habit, set_habit_active
from src.queries import (
    get_checkin_dates,
    get_checkin_on,
    get_checkins,
    get_habit_counts_on,
    get_habit_progress,
    get_habits,
)
from src.utils import get_user_id
from views import finance, goals, journal, skills, tasks


def page_dashboard(conn, user_id):
    st.header("Dashboard")

    days = st.sidebar.slider("Days to show", min_value=7, max_value=90, value=30)
    end = date.today()
    start = end - timedelta(days=days - 1)

    checkins = get_checkins(conn, user_id, start, end)
    progress = get_habit_progress(conn, user_id, start, end)

    st.subheader("Sleep and mood")
    if not checkins:
        st.info("No check-ins in this period yet. Add one on the Check-in page.")
    else:
        df = pd.DataFrame(checkins)
        df["checkin_date"] = pd.to_datetime(df["checkin_date"])
        df["sleep_hours"] = df["sleep_hours"].astype(float)
        df = df.set_index("checkin_date")

        streak = current_streak(get_checkin_dates(conn, user_id), end)
        col1, col2, col3, col4 = st.columns(4)
        col1.metric("Average sleep", f"{df['sleep_hours'].mean():.1f} h")
        col2.metric("Average mood", f"{df['mood'].mean():.1f} / 5")
        col3.metric("Days checked in", f"{len(df)} of {days}")
        col4.metric("Check-in streak", f"{streak} days")

        st.caption("Sleep hours")
        st.line_chart(df["sleep_hours"])
        st.caption("Mood, energy and productivity (1-5)")
        st.line_chart(df[["mood", "energy", "productivity"]])

    st.subheader("Habits")
    if not progress:
        st.info("No active habits yet. Add one on the Habits page.")
    else:
        habits_df = pd.DataFrame(progress)[
            ["name", "target_count", "target_period", "total_times", "days_done", "days_checked"]
        ]
        habits_df.columns = ["Habit", "Target", "Per", "Times done", "Days done", "Days checked"]
        st.dataframe(habits_df, hide_index=True)


def _saved(existing, key, default):
    """A saved value, or the default when nothing is saved (0 counts as saved)."""
    value = existing.get(key)
    return default if value is None else value


def page_checkin(conn, user_id):
    st.header("Daily check-in")
    habits = get_habits(conn, user_id)

    checkin_date = st.date_input("Date", value=date.today(), max_value=date.today())
    existing = get_checkin_on(conn, user_id, checkin_date) or {}
    saved_counts = get_habit_counts_on(conn, user_id, checkin_date)
    if existing:
        st.caption("You already checked in on this day. Saving will overwrite it.")
    day = str(checkin_date)
    with st.form("checkin_form"):
        sleep = st.number_input(
            "Sleep hours", min_value=0.0, max_value=24.0, step=0.5,
            value=float(_saved(existing, "sleep_hours", 7.0)), key=f"sleep_{day}",
        )
        mood = st.slider("Mood", 1, 5, _saved(existing, "mood", 3), key=f"mood_{day}")
        energy = st.slider("Energy", 1, 5, _saved(existing, "energy", 3), key=f"energy_{day}")
        productivity = st.slider(
            "Productivity", 1, 5, _saved(existing, "productivity", 3), key=f"productivity_{day}"
        )
        gratitude = st.text_input(
            "What are you grateful for today?",
            value=_saved(existing, "gratitude", ""), key=f"gratitude_{day}",
        )
        went_well = st.text_input(
            "What went well today?",
            value=_saved(existing, "went_well", ""), key=f"went_well_{day}",
        )
        was_hard = st.text_input(
            "What went hard today?",
            value=_saved(existing, "was_hard", ""), key=f"was_hard_{day}",
        )

        counts = {}
        if habits:
            st.write("How many times did you do each habit?")
            for habit in habits:
                label = (
                    f"{habit['name']} "
                    f"(target {habit['target_count']} per {habit['target_period']})"
                )
                counts[habit["habit_id"]] = st.number_input(
                    label, min_value=0, max_value=100, step=1,
                    value=int(saved_counts.get(habit["habit_id"], 0)),
                    key=f"habit_{habit['habit_id']}_{day}",
                )
        submitted = st.form_submit_button("Save check-in")

    if submitted:
        data = {
            "sleep_hours": sleep,
            "mood": mood,
            "energy": energy,
            "productivity": productivity,
            "gratitude": gratitude.strip() or None,
            "went_well": went_well.strip() or None,
            "was_hard": was_hard.strip() or None,
        }
        save_checkin(conn, user_id, checkin_date, data)
        save_habit_counts(conn, checkin_date, {k: int(v) for k, v in counts.items()})
        conn.commit()
        st.success(f"Check-in for {checkin_date} saved.")


def page_habits(conn, user_id):
    st.header("Habits")

    st.subheader("Add a habit")
    with st.form("add_habit_form", clear_on_submit=True):
        name = st.text_input("Name").strip()
        target_count = st.number_input("Target count", min_value=1, max_value=100, value=1, step=1)
        target_period = st.selectbox("Per", ["day", "week", "month"])
        submitted = st.form_submit_button("Add habit")

    if submitted:
        if not name:
            st.error("Please enter a habit name.")
        else:
            existing = find_habit(conn, user_id, name)
            if existing is None:
                save_habit(conn, user_id, name, int(target_count), target_period)
                conn.commit()
                st.success(f"Habit '{name}' saved.")
            elif existing[1]:
                st.warning(f"You already have a habit called '{name}'.")
            else:
                st.warning(f"'{name}' is archived. Reactivate it in the section below.")

    habits = get_habits(conn, user_id, include_inactive=True)

    st.subheader("Your habits")
    if not habits:
        st.info("No habits yet.")
        return
    rows = [
        {
            "Habit": h["name"],
            "Target": h["target_count"],
            "Per": h["target_period"],
            "Status": "active" if h["is_active"] else "archived",
        }
        for h in habits
    ]
    st.dataframe(pd.DataFrame(rows), hide_index=True)

    st.subheader("Archive or reactivate")
    labels = {
        h["habit_id"]: h["name"] + ("" if h["is_active"] else " (archived)") for h in habits
    }
    habit_id = st.selectbox("Habit", options=list(labels), format_func=lambda i: labels[i])
    chosen = next(h for h in habits if h["habit_id"] == habit_id)

    if chosen["is_active"]:
        if st.button("Archive"):
            set_habit_active(conn, user_id, habit_id, False)
            conn.commit()
            st.rerun()
    elif st.button("Reactivate"):
        set_habit_active(conn, user_id, habit_id, True)
        conn.commit()
        st.rerun()


PAGES = {
    "Dashboard": page_dashboard,
    "Check-in": page_checkin,
    "Habits": page_habits,
    "Tasks": tasks.render,
    "Finance": finance.render,
    "Goals": goals.render,
    "Skills": skills.render,
    "Journal": journal.render,
}


def main():
    st.set_page_config(page_title="Life Analytics", layout="wide")
    st.title("Life Analytics")

    page = st.sidebar.radio("Go to", list(PAGES))

    with get_connection() as conn:
        user_id = get_user_id(conn)
        PAGES[page](conn, user_id)


main()