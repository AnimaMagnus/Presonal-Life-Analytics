from src.db import get_connection
from src.utils import get_user_id, ask_number, ask_choice


def ask_habit(prompt):
    while True:
        answer = input(prompt).strip()
        if answer:
            return answer
        print("Please enter a valid habit.")


def ask_habit_details():
    name = ask_habit("Enter the name of the habit you want to track: ")
    target_count = ask_number(
        "Enter the target count (1-100, default 1): ", 1, 100, whole=True, default=1
    )
    target_period = ask_choice(
        "Enter the target period (day/week/month, default 'day'): ",
        ("day", "week", "month"),
        default="day",
    )
    return name, target_count, target_period


def habit_exists(conn, user_id, habit_name):
    with conn.cursor() as cursor:
        cursor.execute(
            "SELECT 1 FROM habits WHERE user_id = %s AND LOWER(name) = LOWER(%s)",
            (user_id, habit_name),
        )
        return cursor.fetchone() is not None


def save_habit(conn, user_id, habit_name, target_count=1, target_period="day"):
    sql = """
        INSERT INTO habits (user_id, name, target_count, target_period)
        VALUES (%s, %s, %s, %s)
    """
    with conn.cursor() as cursor:
        cursor.execute(sql, (user_id, habit_name, target_count, target_period))


if __name__ == "__main__":
    with get_connection() as conn:
        user_id = get_user_id(conn)
        habit_name, target_count, target_period = ask_habit_details()
        if habit_exists(conn, user_id, habit_name):
            print(f"You already have a habit called '{habit_name}'.")
        else:
            save_habit(conn, user_id, habit_name, target_count, target_period)
            print(f"Habit '{habit_name}' saved successfully.")