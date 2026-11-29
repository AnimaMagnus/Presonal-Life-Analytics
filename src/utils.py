import os


def get_user_id(conn):
    email = os.getenv("USER_EMAIL")
    if not email:
        raise ValueError("USER_EMAIL environment variable is not set")
    with conn.cursor() as cursor:
        cursor.execute("SELECT user_id FROM users WHERE email = %s", (email,))
        row = cursor.fetchone()
    if row is None:
        raise ValueError(f"No user found with email {email}")
    return row[0]


def ask_number(prompt, low, high, whole=False, default=None):
    """Ask until the answer is a number in [low, high].

    If `default` is given, pressing Enter returns it.
    """
    while True:
        answer = input(prompt).strip()
        if answer == "" and default is not None:
            return default
        try:
            value = float(answer)
        except ValueError:
            print("Please enter a valid number.")
            continue
        if not low <= value <= high:
            print(f"Please enter a number between {low} and {high}.")
            continue
        if whole and not value.is_integer():
            print("Please enter a whole number.")
            continue
        return int(value) if whole else round(value, 1)


def ask_choice(prompt, options, default=None):
    """Ask until the answer is one of `options` (case-insensitive)."""
    while True:
        answer = input(prompt).strip().lower()
        if answer == "" and default is not None:
            return default
        if answer in options:
            return answer
        print(f"Please choose one of: {', '.join(options)}.")


def ask_yes_no(prompt, default=None):
    """Ask until the answer is yes or no. Returns True or False.

    If `default` is given, pressing Enter returns it.
    """
    while True:
        answer = input(prompt).strip().lower()
        if answer == "" and default is not None:
            return default
        if answer in ("y", "yes"):
            return True
        if answer in ("n", "no"):
            return False
        print("Please answer y or n.")
