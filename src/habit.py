from src.db import get_connection
from src.queries import get_habits
from src.utils import get_user_id, ask_number, ask_choice, ask_yes_no


def ask_habit_name():
    while True:
        answer = input("Enter the name of the habit: ").strip()
        if answer:
            return answer
        print("Please enter a valid habit name.")


def ask_habit_target():
    target_count = ask_number(
        "Enter the target count (1-100, default 1): ", 1, 100, whole=True, default=1
    )
    target_period = ask_choice(
        "Enter the target period (day/week/month, default 'day'): ",
        ("day", "week", "month"),
        default="day",
    )
    return target_count, target_period


def find_habit(conn, user_id, habit_name):
    """Return (habit_id, is_active) for a habit with this name, or None."""
    with conn.cursor() as cursor:
        cursor.execute(
            "SELECT habit_id, is_active FROM habits "
            "WHERE user_id = %s AND LOWER(name) = LOWER(%s)",
            (user_id, habit_name),
        )
        return cursor.fetchone()


def save_habit(conn, user_id, habit_name, target_count=1, target_period="day"):
    sql = """
        INSERT INTO habits (user_id, name, target_count, target_period)
        VALUES (%s, %s, %s, %s)
    """
    with conn.cursor() as cursor:
        cursor.execute(sql, (user_id, habit_name, target_count, target_period))


def set_habit_active(conn, user_id, habit_id, is_active):
    # user_id in the WHERE clause: you can only change your own habits.
    sql = "UPDATE habits SET is_active = %s WHERE habit_id = %s AND user_id = %s"
    with conn.cursor() as cursor:
        cursor.execute(sql, (is_active, habit_id, user_id))


def show_habits(habits):
    if not habits:
        print("No habits yet.")
        return
    for number, habit in enumerate(habits, start=1):
        status = "" if habit["is_active"] else " (archived)"
        print(
            f"{number}. {habit['name']}: "
            f"{habit['target_count']} per {habit['target_period']}{status}"
        )


def add_habit(conn, user_id):
    name = ask_habit_name()
    existing = find_habit(conn, user_id, name)
    if existing is not None:
        habit_id, is_active = existing
        if is_active:
            print(f"You already have a habit called '{name}'.")
        elif ask_yes_no(f"'{name}' is archived. Reactivate it? (y/n): "):
            set_habit_active(conn, user_id, habit_id, True)
            print(f"Habit '{name}' reactivated.")
        return
    target_count, target_period = ask_habit_target()
    save_habit(conn, user_id, name, target_count, target_period)
    print(f"Habit '{name}' saved successfully.")


def archive_habit(conn, user_id):
    """Archive = hide from check-ins, but keep all its history."""
    habits = get_habits(conn, user_id)
    if not habits:
        print("No active habits to archive.")
        return
    show_habits(habits)
    number = ask_number(
        "Number of the habit to archive (0 to cancel): ",
        0,
        len(habits),
        whole=True,
    )
    if number == 0:
        return
    habit = habits[number - 1]
    set_habit_active(conn, user_id, habit["habit_id"], False)
    print(f"Habit '{habit['name']}' archived.")


def main():
    with get_connection() as conn:
        user_id = get_user_id(conn)
        while True:
            print("\n1. Add a habit\n2. List habits\n3. Archive a habit\n0. Quit")
            choice = ask_choice("Choose: ", ("0", "1", "2", "3"))
            if choice == "0":
                break
            if choice == "1":
                add_habit(conn, user_id)
            elif choice == "2":
                show_habits(get_habits(conn, user_id, include_inactive=True))
            elif choice == "3":
                archive_habit(conn, user_id)
            conn.commit()  # one commit per finished action


if __name__ == "__main__":
    main()
