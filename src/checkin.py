from datetime import date

from src.db import get_connection
from src.queries import get_habits, get_recent_checkins
from src.utils import get_user_id, ask_number


def ask_checkin():
    sleep = ask_number("Sleep hours (0-24): ", 0, 24)
    mood = ask_number("Mood (1-5): ", 1, 5, whole=True)
    energy = ask_number("Energy (1-5): ", 1, 5, whole=True)
    productivity = ask_number("Productivity (1-5): ", 1, 5, whole=True)
    gratitude = input("What are you grateful for today? ").strip() or None
    went_well = input("What went well today? ").strip() or None
    was_hard = input("What went hard today? ").strip() or None
    return {
        "sleep_hours": sleep,
        "mood": mood,
        "energy": energy,
        "productivity": productivity,
        "gratitude": gratitude,
        "went_well": went_well,
        "was_hard": was_hard,
    }


def save_checkin(conn, user_id, checkin_date, data):
    sql = """
        INSERT INTO daily_checkins
            (user_id, checkin_date, sleep_hours, mood, energy, productivity,
             gratitude, went_well, was_hard)
        VALUES
            (%(user_id)s, %(checkin_date)s, %(sleep_hours)s, %(mood)s, %(energy)s,
             %(productivity)s, %(gratitude)s, %(went_well)s, %(was_hard)s)
        ON CONFLICT (user_id, checkin_date)
        DO UPDATE SET
            sleep_hours = EXCLUDED.sleep_hours,
            mood = EXCLUDED.mood,
            energy = EXCLUDED.energy,
            productivity = EXCLUDED.productivity,
            gratitude = EXCLUDED.gratitude,
            went_well = EXCLUDED.went_well,
            was_hard = EXCLUDED.was_hard
    """
    params = {**data, "user_id": user_id, "checkin_date": checkin_date}
    with conn.cursor() as cur:
        cur.execute(sql, params)


def ask_habit_counts(habits):
    """Ask how many times each habit was done today. Returns {habit_id: times}."""
    if not habits:
        print("No active habits to check in.")
        return {}

    print("How many times did you do each habit today? (Enter = 0)")
    counts = {}
    for habit in habits:
        prompt = (
            f"{habit['name']} "
            f"(target {habit['target_count']} per {habit['target_period']}): "
        )
        counts[habit["habit_id"]] = ask_number(prompt, 0, 100, whole=True, default=0)
    return counts


def save_habit_counts(conn, check_date, counts):
    sql = """
        INSERT INTO habit_checks (habit_id, check_date, times_done)
        VALUES (%s, %s, %s)
        ON CONFLICT (habit_id, check_date)
        DO UPDATE SET times_done = EXCLUDED.times_done
    """
    with conn.cursor() as cur:
        for habit_id, times_done in counts.items():
            cur.execute(sql, (habit_id, check_date, times_done))


def show_recent(conn, user_id, limit=7):
    for row in get_recent_checkins(conn, user_id, limit):
        print(
            f"Date: {row['checkin_date']}, Sleep: {row['sleep_hours']}, "
            f"Mood: {row['mood']}, Energy: {row['energy']}, "
            f"Productivity: {row['productivity']}"
        )


def main():
    today = date.today()
    with get_connection() as conn:
        user_id = get_user_id(conn)
        habits = get_habits(conn, user_id)

        # 1. Ask everything first. Nothing is written yet, so Ctrl+C is harmless.
        data = ask_checkin()
        counts = ask_habit_counts(habits)

        # 2. Then save everything and commit once.
        save_checkin(conn, user_id, today, data)
        save_habit_counts(conn, today, counts)
        conn.commit()
        print("Check-in saved.")

        show_recent(conn, user_id)


if __name__ == "__main__":
    main()
