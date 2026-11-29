from datetime import date, timedelta

import streamlit as st

from src.analytics import current_streak, longest_streak
from src.queries import get_checkin_dates, get_checkins


def _show(value):
    return "-" if value is None else value


def render(conn, user_id):
    st.header("Journal")

    today = date.today()
    dates = get_checkin_dates(conn, user_id)
    col1, col2, col3 = st.columns(3)
    col1.metric("Current streak", f"{current_streak(dates, today)} days")
    col2.metric("Longest streak", f"{longest_streak(dates)} days")
    col3.metric("Total check-ins", len(dates))

    days = st.selectbox(
        "Show", [7, 30, 90, 365], index=1, format_func=lambda d: f"Last {d} days"
    )
    entries = get_checkins(conn, user_id, today - timedelta(days=days - 1), today)

    if not entries:
        st.info("No entries in this period yet. Add one on the Check-in page.")
        return

    notes = (
        ("Grateful for", "gratitude"),
        ("Went well", "went_well"),
        ("Was hard", "was_hard"),
    )
    for entry in reversed(entries):
        title = (
            f"{entry['checkin_date']}  ·  mood {_show(entry['mood'])}/5"
            f"  ·  sleep {_show(entry['sleep_hours'])} h"
        )
        with st.expander(title):
            written = False
            for label, key in notes:
                if entry[key]:
                    st.write(f"**{label}:** {entry[key]}")
                    written = True
            if not written:
                st.caption("No notes written this day.")