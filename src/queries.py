from psycopg.rows import dict_row


def _fetch_all(conn, sql, params):
    with conn.cursor(row_factory=dict_row) as cursor:
        cursor.execute(sql, params)
        return cursor.fetchall()

def get_habits(conn, user_id, include_inactive=False):
    sql = """
        SELECT habit_id, name, target_count, target_period, is_active
        FROM habits
        WHERE user_id = %s AND (is_active = TRUE OR %s)
        ORDER BY name
    """
    return _fetch_all(conn, sql, (user_id, include_inactive))


def get_habit_progress(conn, user_id, start, end):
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


def get_habit_counts_on(conn, user_id, day):
    sql = """
        SELECT hc.habit_id, hc.times_done
        FROM habit_checks hc
        JOIN habits h ON h.habit_id = hc.habit_id
        WHERE h.user_id = %s AND hc.check_date = %s
    """
    rows = _fetch_all(conn, sql, (user_id, day))
    return {row["habit_id"]: row["times_done"] for row in rows}

def get_checkins(conn, user_id, start, end):
    sql = """
        SELECT checkin_date, sleep_hours, mood, energy, productivity,
               gratitude, went_well, was_hard
        FROM daily_checkins
        WHERE user_id = %s AND checkin_date BETWEEN %s AND %s
        ORDER BY checkin_date
    """
    return _fetch_all(conn, sql, (user_id, start, end))


def get_recent_checkins(conn, user_id, limit=7):
    sql = """
        SELECT checkin_date, sleep_hours, mood, energy, productivity
        FROM daily_checkins
        WHERE user_id = %s
        ORDER BY checkin_date DESC
        LIMIT %s
    """
    return _fetch_all(conn, sql, (user_id, limit))

def get_checkin_on(conn, user_id, day):
    sql = """
        SELECT sleep_hours, mood, energy, productivity,
               gratitude, went_well, was_hard
        FROM daily_checkins
        WHERE user_id = %s AND checkin_date = %s
    """
    rows = _fetch_all(conn, sql, (user_id, day))
    return rows[0] if rows else None

def get_checkin_dates(conn, user_id):
    sql = """
        SELECT checkin_date
        FROM daily_checkins
        WHERE user_id = %s
        ORDER BY checkin_date
    """
    return [row["checkin_date"] for row in _fetch_all(conn, sql, (user_id,))]

def get_tasks(conn, user_id):
    sql = """
        SELECT task_id, title, planned_date, done, completed_at
        FROM tasks
        WHERE user_id = %s
          AND (done = FALSE OR completed_at >= now() - interval '7 days')
        ORDER BY done, planned_date, created_at
    """
    return _fetch_all(conn, sql, (user_id,))

def get_goals(conn, user_id):
    sql = """
        SELECT g.goal_id, g.name, g.section, g.target_value, g.unit,
               g.start_date, g.deadline, g.status,
               COALESCE(latest.current_value, 0) AS current_value
        FROM goals g
        LEFT JOIN LATERAL (
            SELECT gu.current_value
            FROM goal_updates gu
            WHERE gu.goal_id = g.goal_id
            ORDER BY gu.update_date DESC
            LIMIT 1
        ) latest ON TRUE
        WHERE g.user_id = %s
        ORDER BY g.status <> 'active', g.deadline NULLS LAST, g.name
    """
    return _fetch_all(conn, sql, (user_id,))

def get_skills_progress(conn, user_id, include_inactive=False):
    sql = """
        SELECT s.skill_id, s.name, s.kind, s.target_hours, s.is_active,
               COALESCE(SUM(sl.minutes), 0) / 60.0 AS hours_done,
               MAX(sl.log_date) AS last_practiced
        FROM skills s
        LEFT JOIN skill_logs sl ON sl.skill_id = s.skill_id
        WHERE s.user_id = %s AND (s.is_active = TRUE OR %s)
        GROUP BY s.skill_id, s.name, s.kind, s.target_hours, s.is_active
        ORDER BY s.is_active DESC, s.name
    """
    return _fetch_all(conn, sql, (user_id, include_inactive))
