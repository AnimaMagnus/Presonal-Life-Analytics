import os
from src.db import get_connection
from datetime import date

def get_user_id(conn):
    email = os.getenv("USER_EMAIL")
    with conn.cursor() as cursor:
        cursor.execute("SELECT user_id from users WHERE email = %s", (email,))
        row = cursor.fetchone()
        if row is None:
            raise ValueError("User not found in the users table")
        else:
            return row[0]

def get_active_habits(conn, user_id):
    with conn.cursor() as cursor:
        cursor.execute(
            "SELECT habit_id, name FROM habits "
            "WHERE user_id = %s AND is_active = TRUE ORDER BY name",
            (user_id,),
        )
        return cursor.fetchall()

def ask_number(prompt, low, high, whole=False):
    while True:
        answer = input(prompt)
        try:
            value = float(answer)
        except ValueError:
            print("Please enter a valid number.")
            continue
        if low <= value <= high:
            if whole and not value.is_integer():
                print("Please enter a whole number.")
                continue
            return int(value) if whole else round(value, 1)
        else:
            print(f"Please enter a number between {low} and {high}.")

def ask_checkin():
    sleep = ask_number("Sleep hours (0-24): ", 0, 24)
    mood = ask_number("Mood (1-5): ", 1, 5, whole=True)
    energy = ask_number("Energy (1-5): ", 1, 5, whole=True)
    productivity = ask_number("Productivity (1-5): ", 1, 5, whole=True)
    gratitude = input("What are you grateful for today? ") or None
    went_well = input("What went well today? ") or None
    went_hard = input("What went hard today? ") or None
    return {
        "sleep_hours": sleep,
        "mood": mood,
        "energy": energy,
        "productivity": productivity,
        "gratitude": gratitude,
        "went_well": went_well,
        "was_hard": went_hard
    }

def save_checkin(conn, user_id, data):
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
    params = {**data, "user_id": user_id, "checkin_date": date.today()}
    with conn.cursor() as cur:
        cur.execute(sql, params)

def ask_habit_checkin(habits):
    if not habits:
        print("No active habits to check in.")
        return []

    print("Select the habits you completed today:")
    for index, (_, habit_name) in enumerate(habits, start=1):
        print(f"{index}. {habit_name}")

    while True:
        answer = input(
            "Enter habit numbers separated by commas, or press Enter for none: "
        ).strip()
        if not answer:
            return []

        choices = [choice.strip() for choice in answer.split(",")]
        if any(not choice.isdigit() for choice in choices):
            print("Please enter valid habit numbers separated by commas.")
            continue

        selected = [int(choice) for choice in choices]
        if len(set(selected)) != len(selected):
            print("Please select each habit only once.")
            continue
        if any(choice < 1 or choice > len(habits) for choice in selected):
            print(f"Please enter numbers between 1 and {len(habits)}.")
            continue

        return [habits[choice - 1][0] for choice in selected]


def save_habit_checkin(conn, habit_id, done):
    sql = """
        INSERT INTO habit_checks (habit_id, check_date, done)
        VALUES (%s, %s, %s)
        ON CONFLICT (habit_id, check_date)
        DO UPDATE SET done = EXCLUDED.done
    """
    with conn.cursor() as cur:
        cur.execute(sql, (habit_id, date.today(), done))

def show_recent(conn, user_id, limit=7):
    sql = """
        select checkin_date, sleep_hours, mood, energy, productivity
           from daily_checkins
           where user_id = %s
           order by checkin_date desc
           limit %s
       """
    with conn.cursor() as cur:
        cur.execute(sql, (user_id, limit))
        rows = cur.fetchall()
    for day, sleep, mood, energy, productivity in rows:
        print(f"Date: {day}, Sleep: {sleep}, Mood: {mood}, Energy: {energy}, Productivity: {productivity}")

if __name__ == "__main__":
    with get_connection() as conn:
        user_id = get_user_id(conn)
        data = ask_checkin()
        save_checkin(conn, user_id, data)
        habits = get_active_habits(conn, user_id)
        completed_habits = ask_habit_checkin(habits)
        for habit_id, _ in habits:
            save_habit_checkin(conn, habit_id, habit_id in completed_habits)
        print("Check-in saved.")
        show_recent(conn, user_id)