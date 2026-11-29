from datetime import date, datetime, timedelta
from decimal import Decimal

import pandas as pd
import streamlit as st

from src.finance import (
    add_category,
    add_transaction,
    delete_transaction,
    get_base_currency,
    get_categories,
    get_category_summary,
    get_month_summary,
    get_transactions,
    update_transaction,
)


def _month_bounds(month):
    start = month.replace(day=1)
    if start.month == 12:
        end = date(start.year + 1, 1, 1) - timedelta(days=1)
    else:
        end = date(start.year, start.month + 1, 1) - timedelta(days=1)
    return start, end


def _money(value, currency):
    try:
        amount = float(value)
    except (TypeError, ValueError):
        amount = 0.0
    return f"{amount:,.2f} {currency}"


def _category_options(categories):
    return {c["category_id"]: c["name"] for c in categories}


def _add_transaction_form(conn, user_id, currency):
    categories = get_categories(conn, user_id)
    with st.form("add_finance_transaction", clear_on_submit=True):
        transaction_type = st.selectbox("Type", ["expense", "income", "savings"])
        occurred = st.date_input("Date", value=date.today(), max_value=date.today())
        amount = st.number_input(
            "Amount",
            min_value=0.01,
            max_value=100000000.0,
            value=10.0,
            step=10.0,
        )
        category_kind = "income" if transaction_type == "income" else "expense"
        matching_categories = [
            c for c in categories if c["kind"] == category_kind
        ]
        category_id = None
        if transaction_type != "savings":
            labels = _category_options(matching_categories)
            if labels:
                category_id = st.selectbox(
                    "Category",
                    options=list(labels),
                    format_func=lambda item: labels[item],
                )
        note = st.text_input("Note (optional)").strip()
        submitted = st.form_submit_button("Add transaction")

    if submitted:
        occurred_at = datetime.combine(occurred, datetime.min.time())
        add_transaction(
            conn,
            user_id,
            occurred_at,
            Decimal(str(amount)).quantize(Decimal("0.01")),
            currency,
            transaction_type,
            category_id,
            note or None,
        )
        conn.commit()
        st.success("Transaction added.")


def _categories_tab(conn, user_id):
    with st.form("add_finance_category", clear_on_submit=True):
        name = st.text_input("Category name").strip()
        kind = st.selectbox("Type", ["expense", "income"])
        submitted = st.form_submit_button("Add category")
    if submitted:
        if not name:
            st.error("Please enter a category name.")
        else:
            add_category(conn, user_id, name, kind)
            conn.commit()
            st.success(f"Category '{name}' added.")

    categories = get_categories(conn, user_id)
    if categories:
        rows = [
            {
                "Category": c["name"],
                "Type": c["kind"],
                "Scope": "personal" if c["user_id"] is not None else "default",
            }
            for c in categories
        ]
        st.dataframe(pd.DataFrame(rows), hide_index=True)


def _overview_tab(conn, user_id, currency):
    today = date.today()
    selected_month = st.date_input(
        "Month",
        value=today.replace(day=1),
        max_value=today,
    )
    start, end = _month_bounds(selected_month)
    summary = get_month_summary(conn, user_id, start, end)
    income = float(summary["income"])
    expense = float(summary["expense"])
    savings = float(summary["savings"])

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Income", _money(income, currency))
    col2.metric("Expenses", _money(expense, currency))
    col3.metric("Savings", _money(savings, currency))
    col4.metric("Net", _money(income - expense - savings, currency))

    category_summary = get_category_summary(conn, user_id, start, end)
    if category_summary:
        st.subheader("Expenses by category")
        chart = pd.DataFrame(category_summary).set_index("category")
        chart["amount"] = chart["amount"].astype(float)
        st.bar_chart(chart["amount"])
        st.dataframe(
            pd.DataFrame(
                [
                    {"Category": row["category"], "Amount": _money(row["amount"], currency)}
                    for row in category_summary
                ]
            ),
            hide_index=True,
        )
    else:
        st.info("No expenses recorded for this month.")

    st.subheader("Last 12 months")
    monthly_rows = []
    for offset in range(11, -1, -1):
        year = today.year
        month = today.month - offset
        while month <= 0:
            month += 12
            year -= 1
        month_start = date(year, month, 1)
        month_end = _month_bounds(month_start)[1]
        month_summary = get_month_summary(
            conn, user_id, month_start, month_end
        )
        monthly_rows.append(
            {
                "Month": month_start.strftime("%b %Y"),
                "Income": float(month_summary["income"]),
                "Expenses": float(month_summary["expense"]),
                "Savings": float(month_summary["savings"]),
            }
        )
    if monthly_rows:
        monthly_df = pd.DataFrame(monthly_rows).set_index("Month")
        st.line_chart(monthly_df)


def _transactions_tab(conn, user_id, currency):
    _add_transaction_form(conn, user_id, currency)

    st.subheader("Transaction history")
    filter_type = st.selectbox(
        "Filter by type",
        ["All", "expense", "income", "savings"],
        key="finance_filter",
    )
    transaction_type = None if filter_type == "All" else filter_type
    transactions = get_transactions(
        conn,
        user_id,
        transaction_type=transaction_type,
    )
    if not transactions:
        st.info("No transactions yet.")
        return

    for transaction in transactions:
        transaction_id = transaction["transaction_id"]
        type_label = str(transaction["type"]).title()
        category = transaction["category_name"] or "Uncategorized"
        note = f" · {transaction['note']}" if transaction["note"] else ""
        occurred = transaction["occurred_at"].strftime("%Y-%m-%d")
        prefix = "-" if transaction["type"] == "expense" else "+"
        st.markdown(
            f"**{prefix}{_money(transaction['amount'], transaction['currency'])}**"
            f" · {type_label} · {category} · {occurred}{note}"
        )
        if st.button("Delete", key=f"delete_finance_{transaction_id}", help="Delete this transaction"):
            delete_transaction(conn, user_id, transaction_id)
            conn.commit()
            st.rerun()

        with st.expander("Edit transaction"):
            categories = get_categories(conn, user_id)
            with st.form(f"edit_finance_{transaction_id}"):
                edited_type = st.selectbox(
                    "Type",
                    ["expense", "income", "savings"],
                    index=["expense", "income", "savings"].index(transaction["type"]),
                )
                edited_date = st.date_input(
                    "Date",
                    value=transaction["occurred_at"].date(),
                    max_value=date.today(),
                )
                edited_amount = st.number_input(
                    "Amount",
                    min_value=0.01,
                    max_value=100000000.0,
                    value=float(transaction["amount"]),
                    step=10.0,
                )
                edited_category_id = None
                if edited_type != "savings":
                    kind = "income" if edited_type == "income" else "expense"
                    matching = [c for c in categories if c["kind"] == kind]
                    labels = _category_options(matching)
                    if labels:
                        options = list(labels)
                        default = transaction["category_id"] if transaction["category_id"] in options else options[0]
                        edited_category_id = st.selectbox(
                            "Category",
                            options=options,
                            index=options.index(default),
                            format_func=lambda item: labels[item],
                        )
                edited_note = st.text_input(
                    "Note (optional)",
                    value=transaction["note"] or "",
                ).strip()
                edited = st.form_submit_button("Save changes")
            if edited:
                update_transaction(
                    conn,
                    user_id,
                    transaction_id,
                    datetime.combine(edited_date, datetime.min.time()),
                    Decimal(str(edited_amount)).quantize(Decimal("0.01")),
                    transaction["currency"],
                    edited_type,
                    edited_category_id,
                    edited_note or None,
                )
                conn.commit()
                st.success("Transaction updated.")
                st.rerun()
        st.divider()


def render(conn, user_id):
    st.header("Finance")
    currency = get_base_currency(conn, user_id)
    overview_tab, transactions_tab, categories_tab = st.tabs(
        ["Overview", "Transactions", "Categories"]
    )
    with overview_tab:
        _overview_tab(conn, user_id, currency)
    with transactions_tab:
        _transactions_tab(conn, user_id, currency)
    with categories_tab:
        _categories_tab(conn, user_id)
