def add_goal(conn, user_id, name, section, target_value, unit, start_date, deadline=None):
    sql = """
        INSERT INTO goals
            (user_id, name, section, target_value, unit, start_date, deadline)
        VALUES (%s, %s, %s, %s, %s, %s, %s)
    """
    with conn.cursor() as cursor:
        cursor.execute(
            sql, (user_id, name, section, target_value, unit, start_date, deadline)
        )


def log_goal_progress(conn, user_id, goal_id, update_date, current_value, note=None):
    sql = """
        INSERT INTO goal_updates (goal_id, update_date, current_value, note)
        SELECT goal_id, %s::date, %s::numeric, %s::text
        FROM goals
        WHERE goal_id = %s AND user_id = %s
        ON CONFLICT (goal_id, update_date)
        DO UPDATE SET current_value = EXCLUDED.current_value, note = EXCLUDED.note
    """
    with conn.cursor() as cursor:
        cursor.execute(sql, (update_date, current_value, note, goal_id, user_id))


def set_goal_status(conn, user_id, goal_id, status):
    sql = "UPDATE goals SET status = %s WHERE goal_id = %s AND user_id = %s"
    with conn.cursor() as cursor:
        cursor.execute(sql, (status, goal_id, user_id))