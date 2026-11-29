def add_task(conn, user_id, title, planned_date):
    sql = "INSERT INTO tasks (user_id, title, planned_date) VALUES (%s, %s, %s)"
    with conn.cursor() as cursor:
        cursor.execute(sql, (user_id, title, planned_date))


def set_task_done(conn, user_id, task_id, done):
    sql = """
        UPDATE tasks
        SET done = %s,
            completed_at = CASE WHEN %s THEN now() ELSE NULL END
        WHERE task_id = %s AND user_id = %s
    """
    with conn.cursor() as cursor:
        cursor.execute(sql, (done, done, task_id, user_id))


def delete_task(conn, user_id, task_id):
    sql = "DELETE FROM tasks WHERE task_id = %s AND user_id = %s"
    with conn.cursor() as cursor:
        cursor.execute(sql, (task_id, user_id))