from psycopg.rows import dict_row


def _fetch_all(conn, sql, params):
    with conn.cursor(row_factory=dict_row) as cursor:
        cursor.execute(sql, params)
        return cursor.fetchall()


def get_base_currency(conn, user_id):
    with conn.cursor() as cursor:
        cursor.execute(
            "SELECT base_currency FROM users WHERE user_id = %s",
            (user_id,),
        )
        row = cursor.fetchone()
    return row[0] if row else "EUR"


def get_categories(conn, user_id, kind=None):
    sql = """
        SELECT category_id, name, kind, user_id
        FROM categories
        WHERE kind = COALESCE(%s, kind)
          AND (user_id = %s OR user_id IS NULL)
        ORDER BY kind, name
    """
    return _fetch_all(conn, sql, (kind, user_id))


def add_category(conn, user_id, name, kind):
    sql = """
        INSERT INTO categories (user_id, name, kind)
        VALUES (%s, %s, %s)
    """
    with conn.cursor() as cursor:
        cursor.execute(sql, (user_id, name.strip(), kind))


def add_transaction(
    conn,
    user_id,
    occurred_at,
    amount,
    currency,
    transaction_type,
    category_id=None,
    note=None,
):
    sql = """
        INSERT INTO transactions
            (user_id, occurred_at, amount, currency, type, category_id, note)
        VALUES (%s, %s, %s, %s, %s, %s, %s)
    """
    with conn.cursor() as cursor:
        cursor.execute(
            sql,
            (
                user_id,
                occurred_at,
                amount,
                currency,
                transaction_type,
                category_id,
                note,
            ),
        )


def update_transaction(
    conn,
    user_id,
    transaction_id,
    occurred_at,
    amount,
    currency,
    transaction_type,
    category_id=None,
    note=None,
):
    sql = """
        UPDATE transactions
        SET occurred_at = %s,
            amount = %s,
            currency = %s,
            type = %s,
            category_id = %s,
            note = %s
        WHERE transaction_id = %s AND user_id = %s
    """
    with conn.cursor() as cursor:
        cursor.execute(
            sql,
            (
                occurred_at,
                amount,
                currency,
                transaction_type,
                category_id,
                note,
                transaction_id,
                user_id,
            ),
        )


def delete_transaction(conn, user_id, transaction_id):
    sql = """
        DELETE FROM transactions
        WHERE transaction_id = %s AND user_id = %s
    """
    with conn.cursor() as cursor:
        cursor.execute(sql, (transaction_id, user_id))


def get_transactions(conn, user_id, start=None, end=None, transaction_type=None):
    sql = """
        SELECT t.transaction_id, t.occurred_at, t.amount, t.currency,
               t.type, t.category_id, t.note,
               c.name AS category_name
        FROM transactions t
        LEFT JOIN categories c ON c.category_id = t.category_id
        WHERE t.user_id = %s
          AND (%s::date IS NULL OR t.occurred_at::date >= %s::date)
          AND (%s::date IS NULL OR t.occurred_at::date <= %s::date)
          AND (%s::text IS NULL OR t.type = %s::text)
        ORDER BY t.occurred_at DESC, t.created_at DESC
    """
    return _fetch_all(
        conn,
        sql,
        (user_id, start, start, end, end, transaction_type, transaction_type),
    )


def get_month_summary(conn, user_id, start, end):
    sql = """
        SELECT
            COALESCE(SUM(amount) FILTER (WHERE type = 'income'), 0) AS income,
            COALESCE(SUM(amount) FILTER (WHERE type = 'expense'), 0) AS expense,
            COALESCE(SUM(amount) FILTER (WHERE type = 'savings'), 0) AS savings
        FROM transactions
        WHERE user_id = %s
          AND occurred_at::date BETWEEN %s AND %s
    """
    rows = _fetch_all(conn, sql, (user_id, start, end))
    return rows[0]


def get_category_summary(conn, user_id, start, end):
    sql = """
        SELECT COALESCE(c.name, 'Uncategorized') AS category,
               SUM(t.amount) AS amount
        FROM transactions t
        LEFT JOIN categories c ON c.category_id = t.category_id
        WHERE t.user_id = %s
          AND t.type = 'expense'
          AND t.occurred_at::date BETWEEN %s AND %s
        GROUP BY COALESCE(c.name, 'Uncategorized')
        ORDER BY amount DESC
    """
    return _fetch_all(conn, sql, (user_id, start, end))


def summarize_transactions(transactions):
    totals = {"income": 0.0, "expense": 0.0, "savings": 0.0}
    for transaction in transactions:
        transaction_type = transaction["type"]
        totals[transaction_type] += float(transaction["amount"])
    return totals
