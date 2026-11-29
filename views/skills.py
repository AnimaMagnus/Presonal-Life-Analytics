from datetime import date

import streamlit as st

from src.analytics import progress_ratio
from src.queries import get_skills_progress
from src.skills import add_skill, find_skill, log_practice, set_skill_active


def _new_skill_form(conn, user_id):
    with st.form("new_skill_form", clear_on_submit=True):
        name = st.text_input("Skill or language").strip()
        kind = st.selectbox("Type", ["skill", "language"])
        target_hours = st.number_input("Target hours", min_value=1.0, value=100.0, step=10.0)
        submitted = st.form_submit_button("Add skill")

    if submitted:
        if not name:
            st.error("Please enter a name.")
        else:
            existing = find_skill(conn, user_id, name)
            if existing is None:
                add_skill(conn, user_id, name, kind, target_hours)
                conn.commit()
                st.success(f"'{name}' added.")
            elif existing[1]:
                st.warning(f"You already have '{name}'.")
            else:
                st.warning(f"'{name}' is archived. Reactivate it in the Skills tab.")


def _log_practice_form(conn, user_id):
    skills = get_skills_progress(conn, user_id)
    if not skills:
        st.info("Add a skill first.")
        return

    labels = {s["skill_id"]: s["name"] for s in skills}
    with st.form("log_practice_form"):
        skill_id = st.selectbox("Skill", options=list(labels), format_func=lambda i: labels[i])
        log_date = st.date_input("Date", value=date.today(), max_value=date.today())
        minutes = st.number_input(
            "Minutes practiced that day", min_value=1, max_value=1440, value=30, step=5
        )
        note = st.text_input("Note (optional)").strip()
        submitted = st.form_submit_button("Save practice")

    if submitted:
        log_practice(conn, user_id, skill_id, log_date, int(minutes), note or None)
        conn.commit()
        st.success("Practice saved. Saving the same day again overwrites it.")


def _skill_list(conn, user_id):
    skills = get_skills_progress(conn, user_id, include_inactive=True)
    if not skills:
        st.info("No skills yet. Add one in the 'New skill' tab.")
        return

    for skill in skills:
        hours = float(skill["hours_done"])
        target = float(skill["target_hours"])
        status = "" if skill["is_active"] else " · archived"

        st.markdown(f"**{skill['name']}** · {skill['kind']}{status}")
        st.progress(
            progress_ratio(hours, target),
            text=f"{hours:.1f} / {target:g} h ({hours / target * 100:.0f}%)",
        )
        if skill["last_practiced"]:
            st.caption(f"Last practiced: {skill['last_practiced']}")

        skill_id = skill["skill_id"]
        if skill["is_active"]:
            if st.button("Archive", key=f"archive_{skill_id}"):
                set_skill_active(conn, user_id, skill_id, False)
                conn.commit()
                st.rerun()
        elif st.button("Reactivate", key=f"reactivate_{skill_id}"):
            set_skill_active(conn, user_id, skill_id, True)
            conn.commit()
            st.rerun()
        st.divider()


def render(conn, user_id):
    st.header("Skills")
    tab_list, tab_log, tab_new = st.tabs(["Skills", "Log practice", "New skill"])
    with tab_new:
        _new_skill_form(conn, user_id)
    with tab_log:
        _log_practice_form(conn, user_id)
    with tab_list:
        _skill_list(conn, user_id)