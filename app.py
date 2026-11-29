from datetime import date, timedelta

import pandas as pd
import streamlit as st

from src.checkin import save_checkin, save_habit_counts
from src.db import get_connection
from src.habit import find_habit, save_habit, set_habit_active
from src.queries import get_checkins, get_habit_progress, get_habits
from src.utils import get_user_id


# ---------- Page 1: Dashboard (read only) ----------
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
        df["sleep_hours"] = df["sleep_hours"].astype(float)  # Decimal -> float
        df = df.set_index("checkin_date")

        col1, col2, col3 = st.columns(3)
        col1.metric("Average sleep", f"{df['sleep_hours'].mean():.1f} h")
        col2.metric("Average mood", f"{df['mood'].mean():.1f} / 5")
        col3.metric("Days checked in", f"{len(df)} of {days}")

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


# ---------- Page 2: Check-in form ----------
def page_checkin(conn, user_id):
    st.header("Daily check-in")
    habits = get_habits(conn, user_id)

    # Everything inside st.form is sent together when the button is pressed.
    # Without a form, Streamlit would re-run the page on every single change.
    with st.form("checkin_form"):
        checkin_date = st.date_input("Date", value=date.today(), max_value=date.today())
        sleep = st.number_input("Sleep hours", min_value=0.0, max_value=24.0, value=7.0, step=0.5)
        mood = st.slider("Mood", 1, 5, 3)
        energy = st.slider("Energy", 1, 5, 3)
        productivity = st.slider("Productivity", 1, 5, 3)
        gratitude = st.text_input("What are you grateful for today?")
        went_well = st.text_input("What went well today?")
        was_hard = st.text_input("What went hard today?")

        counts = {}
        if habits:
            st.write("How many times did you do each habit?")
            for habit in habits:
                label = (
                    f"{habit['name']} "
                    f"(target {habit['target_count']} per {habit['target_period']})"
                )
                counts[habit["habit_id"]] = st.number_input(
                    label, min_value=0, max_value=100, value=0, step=1,
                    key=f"habit_{habit['habit_id']}",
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
        st.success(f"Check-in for {checkin_date} saved. Saving the same date again overwrites it.")


# ---------- Page 3: Habits ----------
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

    # Load the list AFTER the form, so a habit just added already shows up.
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
            st.rerun()  # re-run so the table above shows the new status
    else:
        if st.button("Reactivate"):
            set_habit_active(conn, user_id, habit_id, True)
            conn.commit()
            st.rerun()


# ---------- App entry ----------
def main():
    st.set_page_config(page_title="Life Analytics", layout="wide")
    st.title("Life Analytics")

    page = st.sidebar.radio("Go to", ["Dashboard", "Check-in", "Habits"])

    with get_connection() as conn:
        user_id = get_user_id(conn)
        if page == "Dashboard":
            page_dashboard(conn, user_id)
        elif page == "Check-in":
            page_checkin(conn, user_id)
        else:
            page_habits(conn, user_id)


main()
