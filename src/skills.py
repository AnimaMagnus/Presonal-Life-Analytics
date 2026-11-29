def find_skill(conn, user_id, name):
    with conn.cursor() as cursor:
        cursor.execute(
            "SELECT skill_id, is_active FROM skills "
            "WHERE user_id = %s AND LOWER(name) = LOWER(%s)",
            (user_id, name),
        )
        return cursor.fetchone()


def add_skill(conn, user_id, name, kind, target_hours):
    sql = """
        INSERT INTO skills (user_id, name, kind, target_hours)
        VALUES (%s, %s, %s, %s)
    """
    with conn.cursor() as cursor:
        cursor.execute(sql, (user_id, name, kind, target_hours))


def log_practice(conn, user_id, skill_id, log_date, minutes, note=None):
    sql = """
        INSERT INTO skill_logs (skill_id, log_date, minutes, note)
        SELECT skill_id, %s::date, %s::integer, %s::text
        FROM skills
        WHERE skill_id = %s AND user_id = %s
        ON CONFLICT (skill_id, log_date)
        DO UPDATE SET minutes = EXCLUDED.minutes, note = EXCLUDED.note
    """
    with conn.cursor() as cursor:
        cursor.execute(sql, (log_date, minutes, note, skill_id, user_id))


def set_skill_active(conn, user_id, skill_id, is_active):
    sql = "UPDATE skills SET is_active = %s WHERE skill_id = %s AND user_id = %s"
    with conn.cursor() as cursor:
        cursor.execute(sql, (is_active, skill_id, user_id))