from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
import sqlite3
import csv
import io
import os
from pathlib import Path
from datetime import date, datetime

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / 'finance.db'
app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'pennywise-local-development-key-change-before-deploy')

CATEGORIES = ['Food', 'Shopping', 'Transport', 'Bills', 'Health', 'Education', 'Entertainment', 'Other']


def db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with db() as conn:
        conn.execute('''CREATE TABLE IF NOT EXISTS transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            amount REAL NOT NULL CHECK(amount > 0),
            kind TEXT NOT NULL CHECK(kind IN ('income','expense')),
            category TEXT NOT NULL,
            txn_date TEXT NOT NULL,
            note TEXT DEFAULT ''
        )''')
        count = conn.execute('SELECT COUNT(*) FROM transactions').fetchone()[0]
        if count == 0:
            demo = [
                ('Monthly salary', 42000, 'income', 'Other', '2026-12-01', 'Sample income'),
                ('Freelance work', 8500, 'income', 'Other', '2026-12-04', 'Sample side income'),
                ('Groceries', 4200, 'expense', 'Food', '2026-12-02', ''),
                ('Internet bill', 799, 'expense', 'Bills', '2026-12-03', ''),
                ('Bus and fuel', 1600, 'expense', 'Transport', '2026-12-05', ''),
                ('Course materials', 1250, 'expense', 'Education', '2026-12-07', ''),
                ('Dinner', 950, 'expense', 'Food', '2026-12-09', '')
            ]
            conn.executemany('INSERT INTO transactions(title,amount,kind,category,txn_date,note) VALUES(?,?,?,?,?,?)', demo)


def month_key():
    return request.args.get('month') or date.today().strftime('%Y-%m')


def dashboard_data(month):
    with db() as conn:
        rows = conn.execute('SELECT * FROM transactions WHERE substr(txn_date,1,7)=? ORDER BY txn_date DESC, id DESC', (month,)).fetchall()
        totals = conn.execute("""SELECT
            COALESCE(SUM(CASE WHEN kind='income' THEN amount ELSE 0 END),0) income,
            COALESCE(SUM(CASE WHEN kind='expense' THEN amount ELSE 0 END),0) expenses
            FROM transactions WHERE substr(txn_date,1,7)=?""", (month,)).fetchone()
        category_rows = conn.execute("""SELECT category, SUM(amount) total FROM transactions
            WHERE kind='expense' AND substr(txn_date,1,7)=? GROUP BY category ORDER BY total DESC""", (month,)).fetchall()
        trend = conn.execute("""SELECT substr(txn_date,1,7) month,
            SUM(CASE WHEN kind='income' THEN amount ELSE 0 END) income,
            SUM(CASE WHEN kind='expense' THEN amount ELSE 0 END) expenses
            FROM transactions WHERE txn_date >= date(?, '-5 months') AND txn_date < date(?, '+1 month')
            GROUP BY substr(txn_date,1,7) ORDER BY month""", (month+'-01', month+'-01')).fetchall()
    income, expenses = float(totals['income']), float(totals['expenses'])
    balance = income - expenses
    savings_rate = (balance / income * 100) if income else 0
    if income == 0 and expenses == 0:
        guidance = 'Add your income and expenses to get a monthly financial snapshot.'
    elif balance < 0:
        guidance = 'Your expenses are higher than your income. Review non-essential spending and set a weekly limit.'
    elif savings_rate < 10:
        guidance = 'You are saving less than 10% of your income. Try reducing one flexible expense category this month.'
    elif savings_rate < 20:
        guidance = 'Good progress. Consider gradually building your savings rate toward 20%, if it fits your needs.'
    else:
        guidance = 'Healthy savings progress this month. Keep tracking expenses and maintain an emergency-fund goal.'
    trend_max = max([max(float(r['income'] or 0), float(r['expenses'] or 0)) for r in trend] or [1])
    return rows, income, expenses, balance, savings_rate, category_rows, trend, trend_max, guidance


@app.route('/')
def index():
    month = month_key()
    rows, income, expenses, balance, savings_rate, categories, trend, trend_max, guidance = dashboard_data(month)
    return render_template('index.html', month=month, rows=rows, income=income, expenses=expenses,
        balance=balance, savings_rate=savings_rate, categories=categories, trend=trend, trend_max=trend_max,
        guidance=guidance, category_names=CATEGORIES, today=date.today().isoformat())


@app.route('/transactions/add', methods=['POST'])
def add_transaction():
    title = request.form.get('title', '').strip()
    kind = request.form.get('kind', '')
    category = request.form.get('category', 'Other')
    txn_date = request.form.get('txn_date', '')
    note = request.form.get('note', '').strip()
    try:
        amount = float(request.form.get('amount', '0'))
        datetime.strptime(txn_date, '%Y-%m-%d')
        if not title or amount <= 0 or kind not in ('income', 'expense'):
            raise ValueError
        if category not in CATEGORIES and kind == 'expense':
            category = 'Other'
        if kind == 'income':
            category = 'Other'
        with db() as conn:
            conn.execute('INSERT INTO transactions(title,amount,kind,category,txn_date,note) VALUES(?,?,?,?,?,?)',
                         (title, amount, kind, category, txn_date, note))
        flash('Transaction added successfully.', 'success')
    except (ValueError, TypeError):
        flash('Please enter valid transaction details and an amount greater than zero.', 'error')
    return redirect(url_for('index', month=request.form.get('month') or date.today().strftime('%Y-%m')))


@app.route('/transactions/<int:txn_id>/edit', methods=['GET', 'POST'])
def edit_transaction(txn_id):
    with db() as conn:
        txn = conn.execute('SELECT * FROM transactions WHERE id=?', (txn_id,)).fetchone()
        if txn is None:
            flash('Transaction not found.', 'error')
            return redirect(url_for('index'))
        if request.method == 'POST':
            title = request.form.get('title', '').strip()
            kind = request.form.get('kind', '')
            category = request.form.get('category', 'Other')
            txn_date = request.form.get('txn_date', '')
            note = request.form.get('note', '').strip()
            try:
                amount = float(request.form.get('amount', '0'))
                datetime.strptime(txn_date, '%Y-%m-%d')
                if not title or amount <= 0 or kind not in ('income', 'expense'):
                    raise ValueError
                if kind == 'income' or category not in CATEGORIES:
                    category = 'Other'
                conn.execute('UPDATE transactions SET title=?, amount=?, kind=?, category=?, txn_date=?, note=? WHERE id=?',
                             (title, amount, kind, category, txn_date, note, txn_id))
                flash('Transaction updated successfully.', 'success')
                return redirect(url_for('index', month=txn_date[:7]))
            except (ValueError, TypeError):
                flash('Please enter valid transaction details.', 'error')
                txn = conn.execute('SELECT * FROM transactions WHERE id=?', (txn_id,)).fetchone()
    return render_template('edit.html', txn=txn, categories=CATEGORIES)


@app.route('/transactions/<int:txn_id>/delete', methods=['POST'])
def delete_transaction(txn_id):
    with db() as conn:
        conn.execute('DELETE FROM transactions WHERE id=?', (txn_id,))
    flash('Transaction deleted.', 'success')
    return redirect(url_for('index', month=request.form.get('month') or date.today().strftime('%Y-%m')))


@app.route('/api/summary')
def api_summary():
    month = month_key()
    _, income, expenses, balance, savings_rate, categories, trend, trend_max, guidance = dashboard_data(month)
    return jsonify({'month': month, 'income': income, 'expenses': expenses, 'balance': balance,
                    'savings_rate': round(savings_rate, 1), 'trend_max': trend_max, 'guidance': guidance,
                    'categories': [{'name': r['category'], 'amount': r['total']} for r in categories],
                    'trend': [{'month': r['month'], 'income': r['income'], 'expenses': r['expenses']} for r in trend]})


@app.route('/transactions/export')
def export_transactions():
    month = month_key()
    with db() as conn:
        rows = conn.execute(
            'SELECT title, amount, kind, category, txn_date, note FROM transactions WHERE substr(txn_date,1,7)=? ORDER BY txn_date DESC, id DESC',
            (month,)
        ).fetchall()
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(['Description', 'Amount', 'Type', 'Category', 'Date', 'Note'])
    for row in rows:
        writer.writerow([row['title'], row['amount'], row['kind'], row['category'], row['txn_date'], row['note']])
    response = app.response_class(output.getvalue(), mimetype='text/csv')
    response.headers['Content-Disposition'] = f'attachment; filename=pennywise-transactions-{month}.csv'
    return response


@app.route('/health')
def health():
    return {'status': 'ok', 'app': 'AI Finance Dashboard'}


init_db()

if __name__ == '__main__':
    app.run(debug=True)
