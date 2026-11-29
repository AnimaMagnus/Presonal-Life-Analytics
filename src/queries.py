"""Read-only database functions.

Each function takes a connection and returns plain Python data (a list of
dicts). They never print and never change the database, so the check-in
screens, the analytics code and, later, the AI agent can all reuse them.
"""

from psycopg.rows import dict_row


def _fetch_all(conn, sql, params):
    """Run a SELECT and return every row as a dict {column_name: value}."""
    with conn.cursor(row_factory=dict_row) as cursor:
        cursor.execute(sql, params)
        return cursor.fetchall()


def get_habits(conn, user_id, include_inactive=False):
    """Habits of one user. Archived ones only if include_inactive is True."""
    sql = """
        SELECT habit_id, name, target_count, target_period, is_active
        FROM habits
        WHERE user_id = %s AND (is_active = TRUE OR %s)
        ORDER BY name
    """
    return _fetch_all(conn, sql, (user_id, include_inactive))


def get_checkins(conn, user_id, start, end):
    """Daily check-ins from `start` to `end` (both included), oldest first."""
    sql = """
        SELECT checkin_date, sleep_hours, mood, energy, productivity,
               gratitude, went_well, was_hard
        FROM daily_checkins
        WHERE user_id = %s AND checkin_date BETWEEN %s AND %s
        ORDER BY checkin_date
    """
    return _fetch_all(conn, sql, (user_id, start, end))


def get_recent_checkins(conn, user_id, limit=7):
    """The latest `limit` check-ins, newest first."""
    sql = """
        SELECT checkin_date, sleep_hours, mood, energy, productivity
        FROM daily_checkins
        WHERE user_id = %s
        ORDER BY checkin_date DESC
        LIMIT %s
    """
    return _fetch_all(conn, sql, (user_id, limit))


def get_habit_progress(conn, user_id, start, end):
    """Per active habit, between `start` and `end` (both included):

    total_times  - sum of times_done over the period
    days_done    - days with times_done > 0
    days_checked - days where you checked in at all (done or not)

    LEFT JOIN with the date filter inside ON keeps habits that have no
    check-ins in the period (they show 0 instead of disappearing).
    """
    sql = """
        SELECT h.habit_id, h.name, h.target_count, h.target_period,
               COALESCE(SUM(hc.times_done), 0) AS total_times,
               COUNT(hc.check_date) FILTER (WHERE hc.times_done > 0) AS days_done,
               COUNT(hc.check_date) AS days_checked
        FROM habits h
        LEFT JOIN habit_checks hc
               ON hc.habit_id = h.habit_id
              AND hc.check_date BETWEEN %s AND %s
        WHERE h.user_id = %s AND h.is_active = TRUE
        GROUP BY h.habit_id, h.name, h.target_count, h.target_period
        ORDER BY h.name
    """
    return _fetch_all(conn, sql, (start, end, user_id))
