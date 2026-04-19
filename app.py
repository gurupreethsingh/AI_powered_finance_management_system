# import sqlite3
# import secrets
# import os
# import math
# from io import BytesIO
# from functools import wraps
# from datetime import datetime
# from flask import Flask, render_template, request, redirect, url_for, flash, session, g, send_file
# from werkzeug.security import generate_password_hash, check_password_hash
# from openpyxl import Workbook
# from openpyxl.styles import Font, PatternFill
# from reportlab.lib import colors
# from reportlab.lib.pagesizes import A4, landscape
# from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
# from reportlab.lib.styles import getSampleStyleSheet

# print("TEMPLATE FOLDER:", os.path.abspath("templates"))

# app = Flask(__name__)
# app.secret_key = "super-secret-key-change-this-in-production"

# DATABASE = "finance_app.db"

# EXPENSE_CATEGORIES = ["Food", "Travel", "Bills", "Shopping", "Other"]
# INCOME_CATEGORIES = ["Salary", "Freelance", "Business", "Investment", "Other"]


# # ----------------------------
# # Database helpers
# # ----------------------------
# def get_db():
#     if "db" not in g:
#         g.db = sqlite3.connect(DATABASE)
#         g.db.row_factory = sqlite3.Row
#     return g.db


# @app.teardown_appcontext
# def close_db(error=None):
#     db = g.pop("db", None)
#     if db is not None:
#         db.close()


# def add_missing_user_columns():
#     db = sqlite3.connect(DATABASE)
#     db.row_factory = sqlite3.Row
#     cursor = db.cursor()

#     cursor.execute("PRAGMA table_info(users)")
#     columns = [col[1] for col in cursor.fetchall()]

#     if "is_deleted" not in columns:
#         cursor.execute("ALTER TABLE users ADD COLUMN is_deleted INTEGER DEFAULT 0")

#     if "deleted_at" not in columns:
#         cursor.execute("ALTER TABLE users ADD COLUMN deleted_at TIMESTAMP NULL")

#     db.commit()
#     db.close()


# def init_db():
#     db = sqlite3.connect(DATABASE)
#     cursor = db.cursor()

#     cursor.execute("""
#         CREATE TABLE IF NOT EXISTS users (
#             id INTEGER PRIMARY KEY AUTOINCREMENT,
#             full_name TEXT NOT NULL,
#             email TEXT NOT NULL UNIQUE,
#             password TEXT NOT NULL,
#             role TEXT NOT NULL CHECK(role IN ('superadmin', 'user')),
#             is_deleted INTEGER DEFAULT 0,
#             deleted_at TIMESTAMP NULL,
#             created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
#         )
#     """)

#     cursor.execute("""
#         CREATE TABLE IF NOT EXISTS password_resets (
#             id INTEGER PRIMARY KEY AUTOINCREMENT,
#             email TEXT NOT NULL,
#             token TEXT NOT NULL UNIQUE,
#             created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
#         )
#     """)

#     cursor.execute("""
#         CREATE TABLE IF NOT EXISTS transactions (
#             id INTEGER PRIMARY KEY AUTOINCREMENT,
#             user_id INTEGER NOT NULL,
#             transaction_type TEXT NOT NULL CHECK(transaction_type IN ('income', 'expense')),
#             title TEXT NOT NULL,
#             amount REAL NOT NULL CHECK(amount >= 0),
#             category TEXT NOT NULL,
#             notes TEXT,
#             transaction_date TEXT NOT NULL,
#             is_deleted INTEGER DEFAULT 0,
#             created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
#             updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
#             FOREIGN KEY (user_id) REFERENCES users (id)
#         )
#     """)

#     cursor.execute("SELECT * FROM users WHERE email = ?", ("superadmin@financeai.com",))
#     superadmin = cursor.fetchone()

#     if not superadmin:
#         cursor.execute("""
#             INSERT INTO users (full_name, email, password, role, is_deleted)
#             VALUES (?, ?, ?, ?, 0)
#         """, (
#             "Super Admin",
#             "superadmin@financeai.com",
#             generate_password_hash("Admin@123"),
#             "superadmin"
#         ))

#     db.commit()
#     db.close()


# # ----------------------------
# # Auth decorators
# # ----------------------------
# def login_required(f):
#     @wraps(f)
#     def decorated_function(*args, **kwargs):
#         if "user_id" not in session:
#             flash("Please login first.", "warning")
#             return redirect(url_for("login"))
#         return f(*args, **kwargs)
#     return decorated_function


# def role_required(required_role):
#     def decorator(f):
#         @wraps(f)
#         def decorated_function(*args, **kwargs):
#             if "user_id" not in session:
#                 flash("Please login first.", "warning")
#                 return redirect(url_for("login"))

#             if session.get("role") != required_role:
#                 flash("You are not authorized to access this page.", "danger")
#                 return redirect(url_for("login"))

#             return f(*args, **kwargs)
#         return decorated_function
#     return decorator


# # ----------------------------
# # Context processor
# # ----------------------------
# @app.context_processor
# def inject_user():
#     return {
#         "current_user_name": session.get("full_name"),
#         "current_user_role": session.get("role"),
#         "current_user_id": session.get("user_id"),
#         "is_logged_in": "user_id" in session
#     }


# # ----------------------------
# # Utility helpers
# # ----------------------------
# def get_allowed_categories(transaction_type):
#     if transaction_type == "income":
#         return INCOME_CATEGORIES
#     return EXPENSE_CATEGORIES


# def current_month_range():
#     today = datetime.now()
#     month_start = today.strftime("%Y-%m-01")
#     month_end = today.strftime("%Y-%m-%d")
#     return month_start, month_end


# def build_dashboard_data(user_id):
#     db = get_db()
#     month_start, month_end = current_month_range()

#     total_income_row = db.execute("""
#         SELECT COALESCE(SUM(amount), 0) AS total
#         FROM transactions
#         WHERE user_id = ? AND transaction_type = 'income' AND is_deleted = 0
#     """, (user_id,)).fetchone()

#     total_expense_row = db.execute("""
#         SELECT COALESCE(SUM(amount), 0) AS total
#         FROM transactions
#         WHERE user_id = ? AND transaction_type = 'expense' AND is_deleted = 0
#     """, (user_id,)).fetchone()

#     monthly_income_row = db.execute("""
#         SELECT COALESCE(SUM(amount), 0) AS total
#         FROM transactions
#         WHERE user_id = ?
#           AND transaction_type = 'income'
#           AND is_deleted = 0
#           AND transaction_date BETWEEN ? AND ?
#     """, (user_id, month_start, month_end)).fetchone()

#     monthly_expense_row = db.execute("""
#         SELECT COALESCE(SUM(amount), 0) AS total
#         FROM transactions
#         WHERE user_id = ?
#           AND transaction_type = 'expense'
#           AND is_deleted = 0
#           AND transaction_date BETWEEN ? AND ?
#     """, (user_id, month_start, month_end)).fetchone()

#     recent_transactions = db.execute("""
#         SELECT *
#         FROM transactions
#         WHERE user_id = ? AND is_deleted = 0
#         ORDER BY transaction_date DESC, id DESC
#         LIMIT 5
#     """, (user_id,)).fetchall()

#     category_rows = db.execute("""
#         SELECT category, COALESCE(SUM(amount), 0) AS total
#         FROM transactions
#         WHERE user_id = ?
#           AND transaction_type = 'expense'
#           AND is_deleted = 0
#           AND transaction_date BETWEEN ? AND ?
#         GROUP BY category
#         ORDER BY total DESC
#     """, (user_id, month_start, month_end)).fetchall()

#     pie_labels = [row["category"] for row in category_rows]
#     pie_values = [float(row["total"]) for row in category_rows]

#     trend_rows = db.execute("""
#         SELECT substr(transaction_date, 1, 7) AS month,
#                SUM(CASE WHEN transaction_type = 'income' THEN amount ELSE 0 END) AS income_total,
#                SUM(CASE WHEN transaction_type = 'expense' THEN amount ELSE 0 END) AS expense_total
#         FROM transactions
#         WHERE user_id = ? AND is_deleted = 0
#         GROUP BY substr(transaction_date, 1, 7)
#         ORDER BY month ASC
#         LIMIT 12
#     """, (user_id,)).fetchall()

#     line_labels = [row["month"] for row in trend_rows]
#     line_income_values = [float(row["income_total"] or 0) for row in trend_rows]
#     line_expense_values = [float(row["expense_total"] or 0) for row in trend_rows]

#     total_income = float(total_income_row["total"] or 0)
#     total_expense = float(total_expense_row["total"] or 0)
#     monthly_income = float(monthly_income_row["total"] or 0)
#     monthly_expense = float(monthly_expense_row["total"] or 0)
#     total_balance = total_income - total_expense

#     return {
#         "total_balance": total_balance,
#         "monthly_income": monthly_income,
#         "monthly_expense": monthly_expense,
#         "total_income": total_income,
#         "total_expense": total_expense,
#         "recent_transactions": recent_transactions,
#         "pie_labels": pie_labels,
#         "pie_values": pie_values,
#         "line_labels": line_labels,
#         "line_income_values": line_income_values,
#         "line_expense_values": line_expense_values,
#         "month_start": month_start,
#         "month_end": month_end
#     }


# def build_transactions_filters_where(user_id, search_query, filter_type, filter_category, filter_month):
#     where_clauses = ["user_id = ?", "is_deleted = 0"]
#     params = [user_id]

#     if filter_type in ["income", "expense"]:
#         where_clauses.append("transaction_type = ?")
#         params.append(filter_type)

#     if filter_category:
#         where_clauses.append("category = ?")
#         params.append(filter_category)

#     if filter_month:
#         where_clauses.append("substr(transaction_date, 1, 7) = ?")
#         params.append(filter_month)

#     if search_query:
#         where_clauses.append("""
#             (
#                 LOWER(title) LIKE ?
#                 OR LOWER(transaction_type) LIKE ?
#                 OR LOWER(category) LIKE ?
#                 OR LOWER(COALESCE(notes, '')) LIKE ?
#                 OR CAST(amount AS TEXT) LIKE ?
#                 OR transaction_date LIKE ?
#             )
#         """)
#         like_value = f"%{search_query.lower()}%"
#         params.extend([like_value, like_value, like_value, like_value, like_value, like_value])

#     return " AND ".join(where_clauses), params


# def build_transactions_query_string(search_query, filter_type, filter_category, filter_month, per_page):
#     return (
#         f"search={search_query}"
#         f"&type={filter_type}"
#         f"&category={filter_category}"
#         f"&month={filter_month}"
#         f"&per_page={per_page}"
#     )


# # ----------------------------
# # Public routes
# # ----------------------------
# @app.route("/")
# def index():
#     return render_template("index.html")


# @app.route("/register", methods=["GET", "POST"])
# def register():
#     if request.method == "POST":
#         full_name = request.form.get("full_name", "").strip()
#         email = request.form.get("email", "").strip().lower()
#         password = request.form.get("password", "").strip()
#         confirm_password = request.form.get("confirm_password", "").strip()
#         role = request.form.get("role", "user").strip()

#         if not full_name or not email or not password or not confirm_password:
#             flash("All fields are required.", "danger")
#             return redirect(url_for("register"))

#         if password != confirm_password:
#             flash("Passwords do not match.", "danger")
#             return redirect(url_for("register"))

#         if role not in ["superadmin", "user"]:
#             flash("Invalid role selected.", "danger")
#             return redirect(url_for("register"))

#         db = get_db()
#         cursor = db.cursor()

#         existing_user = cursor.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
#         if existing_user and existing_user["is_deleted"] == 0:
#             flash("Email already registered. Please login.", "warning")
#             return redirect(url_for("login"))

#         if existing_user and existing_user["is_deleted"] == 1:
#             flash("This email belongs to a deleted account. Please contact superadmin.", "warning")
#             return redirect(url_for("login"))

#         hashed_password = generate_password_hash(password)

#         cursor.execute("""
#             INSERT INTO users (full_name, email, password, role, is_deleted)
#             VALUES (?, ?, ?, ?, 0)
#         """, (full_name, email, hashed_password, role))
#         db.commit()

#         flash("Registration successful. Please login.", "success")
#         return redirect(url_for("login"))

#     return render_template("register.html")


# @app.route("/login", methods=["GET", "POST"])
# def login():
#     if request.method == "POST":
#         email = request.form.get("email", "").strip().lower()
#         password = request.form.get("password", "").strip()

#         if not email or not password:
#             flash("Email and password are required.", "danger")
#             return redirect(url_for("login"))

#         db = get_db()
#         user = db.execute("""
#             SELECT * FROM users
#             WHERE email = ? AND is_deleted = 0
#         """, (email,)).fetchone()

#         if user and check_password_hash(user["password"], password):
#             session.clear()
#             session["user_id"] = user["id"]
#             session["full_name"] = user["full_name"]
#             session["email"] = user["email"]
#             session["role"] = user["role"]

#             flash("Login successful.", "success")

#             if user["role"] == "superadmin":
#                 return redirect(url_for("super_admin_dashboard"))
#             return redirect(url_for("user_dashboard"))

#         flash("Invalid email or password.", "danger")
#         return redirect(url_for("login"))

#     return render_template("login.html")


# @app.route("/forgot-password", methods=["GET", "POST"])
# def forgot_password():
#     reset_link = None

#     if request.method == "POST":
#         email = request.form.get("email", "").strip().lower()

#         if not email:
#             flash("Please enter your email.", "danger")
#             return redirect(url_for("forgot_password"))

#         db = get_db()
#         user = db.execute("""
#             SELECT * FROM users
#             WHERE email = ? AND is_deleted = 0
#         """, (email,)).fetchone()

#         if not user:
#             flash("No active account found with that email.", "warning")
#             return redirect(url_for("forgot_password"))

#         token = secrets.token_urlsafe(32)

#         db.execute("INSERT INTO password_resets (email, token) VALUES (?, ?)", (email, token))
#         db.commit()

#         reset_link = url_for("reset_password", token=token, _external=True)
#         flash("Password reset link generated successfully.", "success")

#     return render_template("forgot_password.html", reset_link=reset_link)


# @app.route("/reset-password/<token>", methods=["GET", "POST"])
# def reset_password(token):
#     db = get_db()
#     reset_record = db.execute("""
#         SELECT * FROM password_resets
#         WHERE token = ?
#     """, (token,)).fetchone()

#     if not reset_record:
#         flash("Invalid or expired reset link.", "danger")
#         return redirect(url_for("forgot_password"))

#     if request.method == "POST":
#         password = request.form.get("password", "").strip()
#         confirm_password = request.form.get("confirm_password", "").strip()

#         if not password or not confirm_password:
#             flash("Both password fields are required.", "danger")
#             return redirect(url_for("reset_password", token=token))

#         if password != confirm_password:
#             flash("Passwords do not match.", "danger")
#             return redirect(url_for("reset_password", token=token))

#         hashed_password = generate_password_hash(password)

#         db.execute("UPDATE users SET password = ? WHERE email = ?", (hashed_password, reset_record["email"]))
#         db.execute("DELETE FROM password_resets WHERE email = ?", (reset_record["email"],))
#         db.commit()

#         flash("Password reset successful. Please login.", "success")
#         return redirect(url_for("login"))

#     return render_template("reset_password.html", token=token)


# # ----------------------------
# # Dashboard routes
# # ----------------------------
# @app.route("/superadmin/dashboard")
# @login_required
# @role_required("superadmin")
# def super_admin_dashboard():
#     db = get_db()

#     total_users = db.execute("""
#         SELECT COUNT(*) AS count
#         FROM users
#         WHERE role = 'user' AND is_deleted = 0
#     """).fetchone()["count"]

#     total_superadmins = db.execute("""
#         SELECT COUNT(*) AS count
#         FROM users
#         WHERE role = 'superadmin' AND is_deleted = 0
#     """).fetchone()["count"]

#     recent_users = db.execute("""
#         SELECT id, full_name, email, role, created_at
#         FROM users
#         WHERE is_deleted = 0
#         ORDER BY id DESC
#         LIMIT 5
#     """).fetchall()

#     deleted_users_count = db.execute("""
#         SELECT COUNT(*) AS count
#         FROM users
#         WHERE is_deleted = 1
#     """).fetchone()["count"]

#     return render_template(
#         "super_admin_dashboard.html",
#         total_users=total_users,
#         total_superadmins=total_superadmins,
#         recent_users=recent_users,
#         deleted_users_count=deleted_users_count
#     )


# @app.route("/user/dashboard")
# @login_required
# @role_required("user")
# def user_dashboard():
#     dashboard_data = build_dashboard_data(session["user_id"])
#     return render_template("user_dashboard.html", **dashboard_data)




# def shift_month(month_str, offset):
#     year, month = map(int, month_str.split("-"))
#     month += offset

#     while month <= 0:
#         month += 12
#         year -= 1

#     while month > 12:
#         month -= 12
#         year += 1

#     return f"{year:04d}-{month:02d}"


# def generate_ai_insights(user_id, selected_month=None):
#     db = get_db()

#     if not selected_month:
#         selected_month = datetime.now().strftime("%Y-%m")

#     previous_month = shift_month(selected_month, -1)

#     current_row = db.execute("""
#         SELECT
#             COALESCE(SUM(CASE WHEN transaction_type = 'income' THEN amount ELSE 0 END), 0) AS income_total,
#             COALESCE(SUM(CASE WHEN transaction_type = 'expense' THEN amount ELSE 0 END), 0) AS expense_total,
#             COUNT(*) AS total_transactions
#         FROM transactions
#         WHERE user_id = ?
#           AND is_deleted = 0
#           AND substr(transaction_date, 1, 7) = ?
#     """, (user_id, selected_month)).fetchone()

#     previous_row = db.execute("""
#         SELECT
#             COALESCE(SUM(CASE WHEN transaction_type = 'expense' THEN amount ELSE 0 END), 0) AS expense_total
#         FROM transactions
#         WHERE user_id = ?
#           AND is_deleted = 0
#           AND substr(transaction_date, 1, 7) = ?
#     """, (user_id, previous_month)).fetchone()

#     top_category_row = db.execute("""
#         SELECT
#             category,
#             COALESCE(SUM(amount), 0) AS total
#         FROM transactions
#         WHERE user_id = ?
#           AND is_deleted = 0
#           AND transaction_type = 'expense'
#           AND substr(transaction_date, 1, 7) = ?
#         GROUP BY category
#         ORDER BY total DESC
#         LIMIT 1
#     """, (user_id, selected_month)).fetchone()

#     last_three_months_rows = db.execute("""
#         SELECT
#             substr(transaction_date, 1, 7) AS month,
#             COALESCE(SUM(amount), 0) AS expense_total
#         FROM transactions
#         WHERE user_id = ?
#           AND is_deleted = 0
#           AND transaction_type = 'expense'
#           AND substr(transaction_date, 1, 7) <= ?
#         GROUP BY substr(transaction_date, 1, 7)
#         ORDER BY month DESC
#         LIMIT 3
#     """, (user_id, selected_month)).fetchall()

#     income_total = float(current_row["income_total"] or 0)
#     expense_total = float(current_row["expense_total"] or 0)
#     previous_expense_total = float(previous_row["expense_total"] or 0)

#     predicted_next_expense = 0
#     if last_three_months_rows:
#         predicted_next_expense = round(
#             sum(float(row["expense_total"] or 0) for row in last_three_months_rows) / len(last_three_months_rows),
#             2
#         )

#     insights = []

#     # Insight 1: overspending / reduction
#     if previous_expense_total > 0:
#         change_percent = ((expense_total - previous_expense_total) / previous_expense_total) * 100

#         if change_percent > 10:
#             insights.append({
#                 "title": "Overspending Detected",
#                 "message": f"You spent {change_percent:.1f}% more than {previous_month}. Try reducing non-essential spending this month.",
#                 "tone": "danger"
#             })
#         elif change_percent < -10:
#             insights.append({
#                 "title": "Great Improvement",
#                 "message": f"You spent {abs(change_percent):.1f}% less than {previous_month}. Your spending control is improving.",
#                 "tone": "success"
#             })
#         else:
#             insights.append({
#                 "title": "Stable Spending Pattern",
#                 "message": f"Your spending is close to last month, with only a {abs(change_percent):.1f}% change.",
#                 "tone": "info"
#             })
#     else:
#         insights.append({
#             "title": "No Previous Month Data",
#             "message": f"There is not enough previous-month data before {selected_month} to compare spending trends.",
#             "tone": "secondary"
#         })

#     # Insight 2: top spending category
#     if top_category_row and expense_total > 0:
#         top_category = top_category_row["category"]
#         top_category_total = float(top_category_row["total"] or 0)
#         top_category_percent = (top_category_total / expense_total) * 100
#         savings_hint = round(top_category_total * 0.10, 2)

#         insights.append({
#             "title": "Top Spending Category",
#             "message": f"{top_category} is your biggest expense in {selected_month}, making up {top_category_percent:.1f}% of total expenses. Cutting 10% here could save about ₹{savings_hint:.2f}.",
#             "tone": "warning"
#         })
#     else:
#         insights.append({
#             "title": "No Expense Category Data",
#             "message": f"No expense category breakdown is available for {selected_month}. Add more transactions to get category insights.",
#             "tone": "secondary"
#         })

#     # Insight 3: future expense prediction
#     if predicted_next_expense > 0:
#         insights.append({
#             "title": "Predicted Next Month Expense",
#             "message": f"Based on your recent spending trend, your next month's expense may be around ₹{predicted_next_expense:.2f}.",
#             "tone": "primary"
#         })
#     else:
#         insights.append({
#             "title": "Prediction Not Available",
#             "message": "Not enough expense history is available yet to predict future spending.",
#             "tone": "secondary"
#         })

#     # Insight 4: savings tip based on balance
#     if income_total > 0:
#         savings_possible = income_total - expense_total
#         if savings_possible > 0:
#             insights.append({
#                 "title": "Savings Opportunity",
#                 "message": f"You could potentially save ₹{savings_possible:.2f} in {selected_month} if you keep spending at the current level.",
#                 "tone": "success"
#             })
#         else:
#             insights.append({
#                 "title": "Budget Warning",
#                 "message": f"Your expenses in {selected_month} are higher than or equal to your income. Consider reducing variable costs like Food, Travel, or Shopping.",
#                 "tone": "danger"
#             })

#     return {
#         "selected_month": selected_month,
#         "previous_month": previous_month,
#         "predicted_next_expense": predicted_next_expense,
#         "insights": insights
#     }


# # ----------------------------
# # Transactions routes
# # ----------------------------
# @app.route("/transactions")
# @login_required
# @role_required("user")
# def transactions():
#     db = get_db()
#     user_id = session["user_id"]

#     search_query = request.args.get("search", "").strip()
#     filter_type = request.args.get("type", "").strip().lower()
#     filter_category = request.args.get("category", "").strip()
#     filter_month = request.args.get("month", "").strip()
#     page = request.args.get("page", 1, type=int)

#     per_page_raw = request.args.get("per_page", "10").strip().lower()
#     if per_page_raw == "all":
#         per_page = "all"
#     else:
#         try:
#             per_page = int(per_page_raw)
#             if per_page not in [5, 10, 20, 50]:
#                 per_page = 10
#         except ValueError:
#             per_page = 10

#     where_clauses = ["user_id = ?", "is_deleted = 0"]
#     params = [user_id]

#     if filter_type in ["income", "expense"]:
#         where_clauses.append("transaction_type = ?")
#         params.append(filter_type)

#     if filter_category:
#         where_clauses.append("category = ?")
#         params.append(filter_category)

#     if filter_month:
#         where_clauses.append("substr(transaction_date, 1, 7) = ?")
#         params.append(filter_month)

#     if search_query:
#         where_clauses.append("""
#             (
#                 LOWER(title) LIKE ?
#                 OR LOWER(transaction_type) LIKE ?
#                 OR LOWER(category) LIKE ?
#                 OR LOWER(COALESCE(notes, '')) LIKE ?
#                 OR CAST(amount AS TEXT) LIKE ?
#                 OR transaction_date LIKE ?
#             )
#         """)
#         like_value = f"%{search_query.lower()}%"
#         params.extend([like_value, like_value, like_value, like_value, like_value, like_value])

#     where_sql = " AND ".join(where_clauses)

#     count_query = f"""
#         SELECT COUNT(*) AS count
#         FROM transactions
#         WHERE {where_sql}
#     """
#     total_filtered_transactions = db.execute(count_query, params).fetchone()["count"]

#     base_select_query = f"""
#         SELECT *
#         FROM transactions
#         WHERE {where_sql}
#         ORDER BY transaction_date DESC, id DESC
#     """

#     if per_page == "all":
#         all_transactions = db.execute(base_select_query, params).fetchall()
#         current_page = 1
#         total_pages = 1
#     else:
#         current_page = max(page, 1)
#         total_pages = max(math.ceil(total_filtered_transactions / per_page), 1)

#         if current_page > total_pages:
#             current_page = total_pages

#         offset = (current_page - 1) * per_page
#         paginated_query = base_select_query + " LIMIT ? OFFSET ?"
#         paginated_params = params + [per_page, offset]
#         all_transactions = db.execute(paginated_query, paginated_params).fetchall()

#     summary_where = ["user_id = ?", "is_deleted = 0"]
#     summary_params = [user_id]

#     if filter_month:
#         summary_where.append("substr(transaction_date, 1, 7) = ?")
#         summary_params.append(filter_month)

#     summary_where_sql = " AND ".join(summary_where)

#     summary_row = db.execute(f"""
#         SELECT
#             SUM(CASE WHEN transaction_type = 'income' THEN amount ELSE 0 END) AS income_total,
#             SUM(CASE WHEN transaction_type = 'expense' THEN amount ELSE 0 END) AS expense_total
#         FROM transactions
#         WHERE {summary_where_sql}
#     """, summary_params).fetchone()

#     monthly_income = float(summary_row["income_total"] or 0)
#     monthly_expense = float(summary_row["expense_total"] or 0)
#     monthly_balance = monthly_income - monthly_expense

#     counts_row = db.execute(f"""
#         SELECT
#             COUNT(*) AS total_count,
#             SUM(CASE WHEN transaction_type = 'income' THEN 1 ELSE 0 END) AS income_count,
#             SUM(CASE WHEN transaction_type = 'expense' THEN 1 ELSE 0 END) AS expense_count
#         FROM transactions
#         WHERE {summary_where_sql}
#     """, summary_params).fetchone()

#     category_counts = db.execute(f"""
#         SELECT category, COUNT(*) AS category_count
#         FROM transactions
#         WHERE {summary_where_sql}
#         GROUP BY category
#         ORDER BY category_count DESC, category ASC
#     """, summary_params).fetchall()

#     available_months = db.execute("""
#         SELECT DISTINCT substr(transaction_date, 1, 7) AS month
#         FROM transactions
#         WHERE user_id = ? AND is_deleted = 0
#         ORDER BY month DESC
#     """, (user_id,)).fetchall()

#     if filter_month:
#         summary_label = f"Selected Month ({filter_month})"
#         ai_month = filter_month
#     else:
#         summary_label = "All Time"
#         ai_month = datetime.now().strftime("%Y-%m")

#     ai_data = generate_ai_insights(user_id, ai_month)

#     query_string_without_page = (
#         f"search={search_query}"
#         f"&type={filter_type}"
#         f"&category={filter_category}"
#         f"&month={filter_month}"
#         f"&per_page={per_page if per_page == 'all' else str(per_page)}"
#     )

#     return render_template(
#         "transactions.html",
#         transactions=all_transactions,
#         monthly_income=monthly_income,
#         monthly_expense=monthly_expense,
#         monthly_balance=monthly_balance,
#         filter_type=filter_type,
#         filter_category=filter_category,
#         filter_month=filter_month,
#         search_query=search_query,
#         per_page=per_page,
#         current_page=current_page,
#         total_pages=total_pages,
#         total_filtered_transactions=total_filtered_transactions,
#         overall_counts=counts_row,
#         category_counts=category_counts,
#         available_months=available_months,
#         query_string_without_page=query_string_without_page,
#         summary_label=summary_label,
#         ai_insights=ai_data["insights"],
#         ai_selected_month=ai_data["selected_month"],
#         predicted_next_expense=ai_data["predicted_next_expense"]
#     )



# def get_selected_export_months(export_scope, selected_months, user_id):
#     db = get_db()

#     if export_scope == "selected" and selected_months:
#         return sorted(list(set([m.strip() for m in selected_months if m.strip()])))

#     all_months_rows = db.execute("""
#         SELECT DISTINCT substr(transaction_date, 1, 7) AS month
#         FROM transactions
#         WHERE user_id = ? AND is_deleted = 0
#         ORDER BY month ASC
#     """, (user_id,)).fetchall()

#     return [row["month"] for row in all_months_rows]


# def fetch_export_transactions(user_id, months_to_export):
#     db = get_db()

#     if not months_to_export:
#         return [], []

#     placeholders = ",".join(["?"] * len(months_to_export))
#     params = [user_id] + months_to_export

#     transactions = db.execute(f"""
#         SELECT id, title, transaction_type, category, amount, notes, transaction_date
#         FROM transactions
#         WHERE user_id = ?
#           AND is_deleted = 0
#           AND substr(transaction_date, 1, 7) IN ({placeholders})
#         ORDER BY transaction_date ASC, id ASC
#     """, params).fetchall()

#     monthly_summary = db.execute(f"""
#         SELECT
#             substr(transaction_date, 1, 7) AS month,
#             COALESCE(SUM(CASE WHEN transaction_type = 'income' THEN amount ELSE 0 END), 0) AS total_income,
#             COALESCE(SUM(CASE WHEN transaction_type = 'expense' THEN amount ELSE 0 END), 0) AS total_expense,
#             COUNT(*) AS total_transactions
#         FROM transactions
#         WHERE user_id = ?
#           AND is_deleted = 0
#           AND substr(transaction_date, 1, 7) IN ({placeholders})
#         GROUP BY substr(transaction_date, 1, 7)
#         ORDER BY month ASC
#     """, params).fetchall()

#     return transactions, monthly_summary


# def build_overall_export_summary(monthly_summary):
#     total_income = sum(float(row["total_income"] or 0) for row in monthly_summary)
#     total_expense = sum(float(row["total_expense"] or 0) for row in monthly_summary)
#     total_balance = total_income - total_expense
#     total_transactions = sum(int(row["total_transactions"] or 0) for row in monthly_summary)

#     return {
#         "total_income": total_income,
#         "total_expense": total_expense,
#         "total_balance": total_balance,
#         "total_transactions": total_transactions
#     }


# def export_transactions_excel(user_id, months_to_export):
#     transactions, monthly_summary = fetch_export_transactions(user_id, months_to_export)
#     overall_summary = build_overall_export_summary(monthly_summary)

#     wb = Workbook()
#     ws_summary = wb.active
#     ws_summary.title = "Summary"

#     header_fill = PatternFill(start_color="1F4E78", end_color="1F4E78", fill_type="solid")
#     header_font = Font(color="FFFFFF", bold=True)

#     ws_summary["A1"] = "Financial Report"
#     ws_summary["A1"].font = Font(bold=True, size=16)

#     ws_summary["A3"] = "Months Included"
#     ws_summary["B3"] = ", ".join(months_to_export)

#     ws_summary["A5"] = "Total Income"
#     ws_summary["B5"] = overall_summary["total_income"]

#     ws_summary["A6"] = "Total Expense"
#     ws_summary["B6"] = overall_summary["total_expense"]

#     ws_summary["A7"] = "Total Balance"
#     ws_summary["B7"] = overall_summary["total_balance"]

#     ws_summary["A8"] = "Total Transactions"
#     ws_summary["B8"] = overall_summary["total_transactions"]

#     ws_summary["A10"] = "Month"
#     ws_summary["B10"] = "Income"
#     ws_summary["C10"] = "Expense"
#     ws_summary["D10"] = "Balance"
#     ws_summary["E10"] = "Transactions"

#     for cell in ws_summary[10]:
#         cell.fill = header_fill
#         cell.font = header_font

#     row_num = 11
#     for row in monthly_summary:
#         income = float(row["total_income"] or 0)
#         expense = float(row["total_expense"] or 0)
#         balance = income - expense

#         ws_summary[f"A{row_num}"] = row["month"]
#         ws_summary[f"B{row_num}"] = income
#         ws_summary[f"C{row_num}"] = expense
#         ws_summary[f"D{row_num}"] = balance
#         ws_summary[f"E{row_num}"] = int(row["total_transactions"] or 0)
#         row_num += 1

#     ws_data = wb.create_sheet("Transactions")
#     ws_data.append(["ID", "Title", "Type", "Category", "Amount", "Notes", "Date"])

#     for cell in ws_data[1]:
#         cell.fill = header_fill
#         cell.font = header_font

#     for tx in transactions:
#         ws_data.append([
#             tx["id"],
#             tx["title"],
#             tx["transaction_type"],
#             tx["category"],
#             float(tx["amount"]),
#             tx["notes"] or "",
#             tx["transaction_date"]
#         ])

#     for ws in [ws_summary, ws_data]:
#         for col in ws.columns:
#             max_length = 0
#             column_letter = col[0].column_letter
#             for cell in col:
#                 try:
#                     max_length = max(max_length, len(str(cell.value)))
#                 except Exception:
#                     pass
#             ws.column_dimensions[column_letter].width = min(max_length + 2, 30)

#     output = BytesIO()
#     wb.save(output)
#     output.seek(0)
#     return output


# def export_transactions_pdf(user_id, months_to_export):
#     transactions, monthly_summary = fetch_export_transactions(user_id, months_to_export)
#     overall_summary = build_overall_export_summary(monthly_summary)

#     output = BytesIO()
#     doc = SimpleDocTemplate(output, pagesize=landscape(A4))
#     styles = getSampleStyleSheet()
#     elements = []

#     elements.append(Paragraph("Financial Transactions Report", styles["Title"]))
#     elements.append(Spacer(1, 12))
#     elements.append(Paragraph(f"Months Included: {', '.join(months_to_export)}", styles["Normal"]))
#     elements.append(Spacer(1, 12))

#     summary_table_data = [
#         ["Metric", "Value"],
#         ["Total Income", f"₹{overall_summary['total_income']:.2f}"],
#         ["Total Expense", f"₹{overall_summary['total_expense']:.2f}"],
#         ["Total Balance", f"₹{overall_summary['total_balance']:.2f}"],
#         ["Total Transactions", str(overall_summary["total_transactions"])]
#     ]

#     summary_table = Table(summary_table_data, hAlign="LEFT")
#     summary_table.setStyle(TableStyle([
#         ("BACKGROUND", (0, 0), (-1, 0), colors.darkblue),
#         ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
#         ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
#         ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
#         ("BACKGROUND", (0, 1), (-1, -1), colors.whitesmoke),
#     ]))
#     elements.append(summary_table)
#     elements.append(Spacer(1, 18))

#     month_summary_data = [["Month", "Income", "Expense", "Balance", "Transactions"]]
#     for row in monthly_summary:
#         income = float(row["total_income"] or 0)
#         expense = float(row["total_expense"] or 0)
#         balance = income - expense
#         month_summary_data.append([
#             row["month"],
#             f"₹{income:.2f}",
#             f"₹{expense:.2f}",
#             f"₹{balance:.2f}",
#             str(row["total_transactions"])
#         ])

#     month_table = Table(month_summary_data, hAlign="LEFT")
#     month_table.setStyle(TableStyle([
#         ("BACKGROUND", (0, 0), (-1, 0), colors.darkgreen),
#         ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
#         ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
#         ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
#         ("BACKGROUND", (0, 1), (-1, -1), colors.beige),
#     ]))
#     elements.append(Paragraph("Monthly Summary", styles["Heading2"]))
#     elements.append(month_table)
#     elements.append(Spacer(1, 18))

#     transaction_data = [["Date", "Title", "Type", "Category", "Amount", "Notes"]]
#     for tx in transactions:
#         transaction_data.append([
#             tx["transaction_date"],
#             tx["title"],
#             tx["transaction_type"],
#             tx["category"],
#             f"₹{float(tx['amount']):.2f}",
#             (tx["notes"] or "")[:30]
#         ])

#     tx_table = Table(transaction_data, repeatRows=1)
#     tx_table.setStyle(TableStyle([
#         ("BACKGROUND", (0, 0), (-1, 0), colors.black),
#         ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
#         ("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
#         ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
#         ("FONTSIZE", (0, 0), (-1, -1), 8),
#         ("BACKGROUND", (0, 1), (-1, -1), colors.whitesmoke),
#     ]))
#     elements.append(Paragraph("Transactions", styles["Heading2"]))
#     elements.append(tx_table)

#     doc.build(elements)
#     output.seek(0)
#     return output

# @app.route("/transactions/bulk-delete", methods=["POST"])
# @login_required
# @role_required("user")
# def bulk_delete_transactions():
#     selected_transaction_ids = request.form.getlist("selected_transactions")

#     if not selected_transaction_ids:
#         flash("Please select at least one transaction to delete.", "warning")
#         return redirect(url_for("transactions"))

#     db = get_db()
#     safe_ids = []

#     for transaction_id in selected_transaction_ids:
#         try:
#             safe_ids.append(int(transaction_id))
#         except ValueError:
#             continue

#     if not safe_ids:
#         flash("No valid transactions selected.", "warning")
#         return redirect(url_for("transactions"))

#     placeholders = ",".join(["?"] * len(safe_ids))
#     query = f"""
#         UPDATE transactions
#         SET is_deleted = 1,
#             updated_at = CURRENT_TIMESTAMP
#         WHERE user_id = ?
#           AND id IN ({placeholders})
#           AND is_deleted = 0
#     """

#     db.execute(query, [session["user_id"]] + safe_ids)
#     db.commit()

#     flash("Selected transactions deleted successfully.", "success")
#     return redirect(url_for("transactions"))


# @app.route("/transactions/add", methods=["GET", "POST"])
# @login_required
# @role_required("user")
# def add_transaction():
#     if request.method == "POST":
#         transaction_type = request.form.get("transaction_type", "").strip().lower()
#         title = request.form.get("title", "").strip()
#         amount = request.form.get("amount", "").strip()
#         category = request.form.get("category", "").strip()
#         transaction_date = request.form.get("transaction_date", "").strip()
#         notes = request.form.get("notes", "").strip()

#         if transaction_type not in ["income", "expense"]:
#             flash("Invalid transaction type.", "danger")
#             return redirect(url_for("add_transaction"))

#         if not title or not amount or not category or not transaction_date:
#             flash("Please fill all required fields.", "danger")
#             return redirect(url_for("add_transaction"))

#         try:
#             amount = float(amount)
#             if amount < 0:
#                 raise ValueError
#         except ValueError:
#             flash("Amount must be a valid positive number.", "danger")
#             return redirect(url_for("add_transaction"))

#         allowed_categories = get_allowed_categories(transaction_type)
#         if category not in allowed_categories:
#             flash("Invalid category selected.", "danger")
#             return redirect(url_for("add_transaction"))

#         db = get_db()
#         db.execute("""
#             INSERT INTO transactions (
#                 user_id,
#                 transaction_type,
#                 title,
#                 amount,
#                 category,
#                 notes,
#                 transaction_date,
#                 is_deleted
#             )
#             VALUES (?, ?, ?, ?, ?, ?, ?, 0)
#         """, (
#             session["user_id"],
#             transaction_type,
#             title,
#             amount,
#             category,
#             notes,
#             transaction_date
#         ))
#         db.commit()

#         flash("Transaction added successfully.", "success")
#         return redirect(url_for("transactions"))

#     today_date = datetime.now().strftime("%Y-%m-%d")
#     return render_template(
#         "add_transaction.html",
#         expense_categories=EXPENSE_CATEGORIES,
#         income_categories=INCOME_CATEGORIES,
#         today_date=today_date
#     )


# @app.route("/transactions/edit/<int:transaction_id>", methods=["GET", "POST"])
# @login_required
# @role_required("user")
# def edit_transaction(transaction_id):
#     db = get_db()
#     transaction = db.execute("""
#         SELECT *
#         FROM transactions
#         WHERE id = ? AND user_id = ? AND is_deleted = 0
#     """, (transaction_id, session["user_id"])).fetchone()

#     if not transaction:
#         flash("Transaction not found.", "danger")
#         return redirect(url_for("transactions"))

#     if request.method == "POST":
#         transaction_type = request.form.get("transaction_type", "").strip().lower()
#         title = request.form.get("title", "").strip()
#         amount = request.form.get("amount", "").strip()
#         category = request.form.get("category", "").strip()
#         transaction_date = request.form.get("transaction_date", "").strip()
#         notes = request.form.get("notes", "").strip()

#         if transaction_type not in ["income", "expense"]:
#             flash("Invalid transaction type.", "danger")
#             return redirect(url_for("edit_transaction", transaction_id=transaction_id))

#         if not title or not amount or not category or not transaction_date:
#             flash("Please fill all required fields.", "danger")
#             return redirect(url_for("edit_transaction", transaction_id=transaction_id))

#         try:
#             amount = float(amount)
#             if amount < 0:
#                 raise ValueError
#         except ValueError:
#             flash("Amount must be a valid positive number.", "danger")
#             return redirect(url_for("edit_transaction", transaction_id=transaction_id))

#         allowed_categories = get_allowed_categories(transaction_type)
#         if category not in allowed_categories:
#             flash("Invalid category selected.", "danger")
#             return redirect(url_for("edit_transaction", transaction_id=transaction_id))

#         db.execute("""
#             UPDATE transactions
#             SET transaction_type = ?,
#                 title = ?,
#                 amount = ?,
#                 category = ?,
#                 notes = ?,
#                 transaction_date = ?,
#                 updated_at = CURRENT_TIMESTAMP
#             WHERE id = ? AND user_id = ?
#         """, (
#             transaction_type,
#             title,
#             amount,
#             category,
#             notes,
#             transaction_date,
#             transaction_id,
#             session["user_id"]
#         ))
#         db.commit()

#         flash("Transaction updated successfully.", "success")
#         return redirect(url_for("transactions"))

#     return render_template(
#         "edit_transaction.html",
#         transaction=transaction,
#         expense_categories=EXPENSE_CATEGORIES,
#         income_categories=INCOME_CATEGORIES
#     )


# @app.route("/transactions/delete/<int:transaction_id>", methods=["POST"])
# @login_required
# @role_required("user")
# def delete_transaction(transaction_id):
#     db = get_db()
#     transaction = db.execute("""
#         SELECT *
#         FROM transactions
#         WHERE id = ? AND user_id = ? AND is_deleted = 0
#     """, (transaction_id, session["user_id"])).fetchone()

#     if not transaction:
#         flash("Transaction not found.", "danger")
#         return redirect(url_for("transactions"))

#     db.execute("""
#         UPDATE transactions
#         SET is_deleted = 1,
#             updated_at = CURRENT_TIMESTAMP
#         WHERE id = ? AND user_id = ?
#     """, (transaction_id, session["user_id"]))
#     db.commit()

#     flash("Transaction deleted successfully.", "info")
#     return redirect(url_for("transactions"))



# @app.route("/transactions/export/excel", methods=["POST"])
# @login_required
# @role_required("user")
# def export_transactions_to_excel():
#     export_scope = request.form.get("export_scope", "all").strip().lower()
#     selected_months = request.form.getlist("selected_months")

#     months_to_export = get_selected_export_months(export_scope, selected_months, session["user_id"])

#     if not months_to_export:
#         flash("No months available for export.", "warning")
#         return redirect(url_for("transactions"))

#     output = export_transactions_excel(session["user_id"], months_to_export)
#     filename = f"financial_report_{'_'.join(months_to_export)}.xlsx"

#     return send_file(
#         output,
#         as_attachment=True,
#         download_name=filename,
#         mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
#     )


# @app.route("/transactions/export/pdf", methods=["POST"])
# @login_required
# @role_required("user")
# def export_transactions_to_pdf():
#     export_scope = request.form.get("export_scope", "all").strip().lower()
#     selected_months = request.form.getlist("selected_months")

#     months_to_export = get_selected_export_months(export_scope, selected_months, session["user_id"])

#     if not months_to_export:
#         flash("No months available for export.", "warning")
#         return redirect(url_for("transactions"))

#     output = export_transactions_pdf(session["user_id"], months_to_export)
#     filename = f"financial_report_{'_'.join(months_to_export)}.pdf"

#     return send_file(
#         output,
#         as_attachment=True,
#         download_name=filename,
#         mimetype="application/pdf"
#     )





# # ----------------------------
# # Superadmin user management
# # ----------------------------
# @app.route("/superadmin/all-users")
# @login_required
# @role_required("superadmin")
# def all_users():
#     db = get_db()

#     active_users = db.execute("""
#         SELECT id, full_name, email, role, created_at
#         FROM users
#         WHERE is_deleted = 0
#         ORDER BY id DESC
#     """).fetchall()

#     deleted_users = db.execute("""
#         SELECT id, full_name, email, role, created_at, deleted_at
#         FROM users
#         WHERE is_deleted = 1
#         ORDER BY id DESC
#     """).fetchall()

#     return render_template(
#         "all_users.html",
#         active_users=active_users,
#         deleted_users=deleted_users
#     )


# @app.route("/superadmin/update-role/<int:user_id>", methods=["GET", "POST"])
# @login_required
# @role_required("superadmin")
# def update_role(user_id):
#     db = get_db()
#     user = db.execute("""
#         SELECT id, full_name, email, role, created_at, is_deleted
#         FROM users
#         WHERE id = ?
#     """, (user_id,)).fetchone()

#     if not user:
#         flash("User not found.", "danger")
#         return redirect(url_for("all_users"))

#     if request.method == "POST":
#         if user["id"] == session.get("user_id"):
#             flash("You cannot change your own role from this page.", "warning")
#             return redirect(url_for("update_role", user_id=user_id))

#         new_role = request.form.get("role", "").strip()

#         if new_role not in ["superadmin", "user"]:
#             flash("Invalid role selected.", "danger")
#             return redirect(url_for("update_role", user_id=user_id))

#         db.execute("UPDATE users SET role = ? WHERE id = ?", (new_role, user_id))
#         db.commit()

#         flash("User role updated successfully.", "success")
#         return redirect(url_for("all_users"))

#     return render_template("update_role.html", user=user)


# @app.route("/superadmin/soft-delete-users", methods=["POST"])
# @login_required
# @role_required("superadmin")
# def soft_delete_users():
#     selected_user_ids = request.form.getlist("selected_users")

#     if not selected_user_ids:
#         flash("Please select at least one user to soft delete.", "warning")
#         return redirect(url_for("all_users"))

#     db = get_db()
#     safe_ids = []

#     for uid in selected_user_ids:
#         try:
#             parsed_id = int(uid)
#             if parsed_id != session.get("user_id"):
#                 safe_ids.append(parsed_id)
#         except ValueError:
#             continue

#     if not safe_ids:
#         flash("No valid users selected for soft delete.", "warning")
#         return redirect(url_for("all_users"))

#     placeholders = ",".join(["?"] * len(safe_ids))
#     query = f"""
#         UPDATE users
#         SET is_deleted = 1, deleted_at = CURRENT_TIMESTAMP
#         WHERE id IN ({placeholders})
#     """
#     db.execute(query, safe_ids)
#     db.commit()

#     flash("Selected users soft deleted successfully.", "success")
#     return redirect(url_for("all_users"))


# @app.route("/superadmin/hard-delete-users", methods=["POST"])
# @login_required
# @role_required("superadmin")
# def hard_delete_users():
#     selected_user_ids = request.form.getlist("selected_users")

#     if not selected_user_ids:
#         flash("Please select at least one user to hard delete.", "warning")
#         return redirect(url_for("all_users"))

#     db = get_db()
#     safe_ids = []

#     for uid in selected_user_ids:
#         try:
#             parsed_id = int(uid)
#             if parsed_id != session.get("user_id"):
#                 safe_ids.append(parsed_id)
#         except ValueError:
#             continue

#     if not safe_ids:
#         flash("No valid users selected for hard delete.", "warning")
#         return redirect(url_for("all_users"))

#     placeholders = ",".join(["?"] * len(safe_ids))
#     query = f"DELETE FROM users WHERE id IN ({placeholders})"
#     db.execute(query, safe_ids)
#     db.commit()

#     flash("Selected users hard deleted permanently.", "success")
#     return redirect(url_for("all_users"))


# @app.route("/superadmin/restore-users", methods=["POST"])
# @login_required
# @role_required("superadmin")
# def restore_users():
#     selected_user_ids = request.form.getlist("selected_deleted_users")

#     if not selected_user_ids:
#         flash("Please select at least one deleted user to restore.", "warning")
#         return redirect(url_for("all_users"))

#     db = get_db()
#     safe_ids = []

#     for uid in selected_user_ids:
#         try:
#             safe_ids.append(int(uid))
#         except ValueError:
#             continue

#     if not safe_ids:
#         flash("No valid deleted users selected.", "warning")
#         return redirect(url_for("all_users"))

#     placeholders = ",".join(["?"] * len(safe_ids))
#     query = f"""
#         UPDATE users
#         SET is_deleted = 0, deleted_at = NULL
#         WHERE id IN ({placeholders})
#     """
#     db.execute(query, safe_ids)
#     db.commit()

#     flash("Selected users restored successfully.", "success")
#     return redirect(url_for("all_users"))


# @app.route("/superadmin/delete-all-users-soft", methods=["POST"])
# @login_required
# @role_required("superadmin")
# def delete_all_users_soft():
#     db = get_db()

#     db.execute("""
#         UPDATE users
#         SET is_deleted = 1, deleted_at = CURRENT_TIMESTAMP
#         WHERE role = 'user' AND is_deleted = 0
#     """)
#     db.commit()

#     flash("All normal users soft deleted successfully.", "success")
#     return redirect(url_for("all_users"))


# @app.route("/superadmin/delete-all-users-hard", methods=["POST"])
# @login_required
# @role_required("superadmin")
# def delete_all_users_hard():
#     db = get_db()

#     db.execute("""
#         DELETE FROM users
#         WHERE role = 'user'
#     """)
#     db.commit()

#     flash("All normal users hard deleted permanently.", "success")
#     return redirect(url_for("all_users"))


# # ----------------------------
# # Logout
# # ----------------------------
# @app.route("/logout")
# @login_required
# def logout():
#     session.clear()
#     flash("You have been logged out successfully.", "info")
#     return redirect(url_for("login"))


# # ----------------------------
# # Run app
# # ----------------------------
# if __name__ == "__main__":
#     init_db()
#     add_missing_user_columns()
#     app.run(debug=True)

import sqlite3
import secrets
import os
import math
from io import BytesIO
from functools import wraps
from datetime import datetime

import numpy as np
import cv2
from tensorflow import keras

from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    flash,
    session,
    g,
    send_file,
)
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet

print("TEMPLATE FOLDER:", os.path.abspath("templates"))

app = Flask(__name__)
app.secret_key = "super-secret-key-change-this-in-production"

DATABASE = "finance_app.db"

EXPENSE_CATEGORIES = ["Food", "Travel", "Bills", "Shopping", "Other"]
INCOME_CATEGORIES = ["Salary", "Freelance", "Business", "Investment", "Other"]

# ----------------------------
# Candlestick Predictor Config
# ----------------------------
UPLOAD_FOLDER = "static/uploads"
MODEL_PATH = "model/candlestick_clf.keras"
ALLOWED_IMAGE_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}
LABELS = ["HOLD", "BUY", "SELL"]

os.makedirs(UPLOAD_FOLDER, exist_ok=True)

candlestick_model = None
candlestick_model_error = None

try:
    if os.path.exists(MODEL_PATH):
        print("✅ Loading candlestick model...")
        candlestick_model = keras.models.load_model(MODEL_PATH)
        print("✅ Candlestick model loaded successfully!")
    else:
        candlestick_model_error = f"Model file not found at: {MODEL_PATH}"
        print(f"❌ {candlestick_model_error}")
except Exception as model_ex:
    candlestick_model_error = str(model_ex)
    print(f"❌ Failed to load candlestick model: {candlestick_model_error}")


# ----------------------------
# Database helpers
# ----------------------------
def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DATABASE)
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(error=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def add_missing_user_columns():
    db = sqlite3.connect(DATABASE)
    db.row_factory = sqlite3.Row
    cursor = db.cursor()

    cursor.execute("PRAGMA table_info(users)")
    columns = [col[1] for col in cursor.fetchall()]

    if "is_deleted" not in columns:
        cursor.execute("ALTER TABLE users ADD COLUMN is_deleted INTEGER DEFAULT 0")

    if "deleted_at" not in columns:
        cursor.execute("ALTER TABLE users ADD COLUMN deleted_at TIMESTAMP NULL")

    db.commit()
    db.close()


def init_db():
    db = sqlite3.connect(DATABASE)
    cursor = db.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            full_name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            password TEXT NOT NULL,
            role TEXT NOT NULL CHECK(role IN ('superadmin', 'user')),
            is_deleted INTEGER DEFAULT 0,
            deleted_at TIMESTAMP NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS password_resets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT NOT NULL,
            token TEXT NOT NULL UNIQUE,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            transaction_type TEXT NOT NULL CHECK(transaction_type IN ('income', 'expense')),
            title TEXT NOT NULL,
            amount REAL NOT NULL CHECK(amount >= 0),
            category TEXT NOT NULL,
            notes TEXT,
            transaction_date TEXT NOT NULL,
            is_deleted INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    """)

    cursor.execute("SELECT * FROM users WHERE email = ?", ("superadmin@financeai.com",))
    superadmin = cursor.fetchone()

    if not superadmin:
        cursor.execute("""
            INSERT INTO users (full_name, email, password, role, is_deleted)
            VALUES (?, ?, ?, ?, 0)
        """, (
            "Super Admin",
            "superadmin@financeai.com",
            generate_password_hash("Admin@123"),
            "superadmin"
        ))

    db.commit()
    db.close()


# ----------------------------
# Auth decorators
# ----------------------------
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if "user_id" not in session:
            flash("Please login first.", "warning")
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated_function


def role_required(required_role):
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if "user_id" not in session:
                flash("Please login first.", "warning")
                return redirect(url_for("login"))

            if session.get("role") != required_role:
                flash("You are not authorized to access this page.", "danger")
                return redirect(url_for("login"))

            return f(*args, **kwargs)
        return decorated_function
    return decorator


# ----------------------------
# Context processor
# ----------------------------
@app.context_processor
def inject_user():
    return {
        "current_user_name": session.get("full_name"),
        "current_user_role": session.get("role"),
        "current_user_id": session.get("user_id"),
        "is_logged_in": "user_id" in session
    }


# ----------------------------
# Utility helpers
# ----------------------------
def get_allowed_categories(transaction_type):
    if transaction_type == "income":
        return INCOME_CATEGORIES
    return EXPENSE_CATEGORIES


def current_month_range():
    today = datetime.now()
    month_start = today.strftime("%Y-%m-01")
    month_end = today.strftime("%Y-%m-%d")
    return month_start, month_end


def shift_month(month_str, offset):
    year, month = map(int, month_str.split("-"))
    month += offset

    while month <= 0:
        month += 12
        year -= 1

    while month > 12:
        month -= 12
        year += 1

    return f"{year:04d}-{month:02d}"


def build_dashboard_data(user_id):
    db = get_db()
    month_start, month_end = current_month_range()

    total_income_row = db.execute("""
        SELECT COALESCE(SUM(amount), 0) AS total
        FROM transactions
        WHERE user_id = ? AND transaction_type = 'income' AND is_deleted = 0
    """, (user_id,)).fetchone()

    total_expense_row = db.execute("""
        SELECT COALESCE(SUM(amount), 0) AS total
        FROM transactions
        WHERE user_id = ? AND transaction_type = 'expense' AND is_deleted = 0
    """, (user_id,)).fetchone()

    monthly_income_row = db.execute("""
        SELECT COALESCE(SUM(amount), 0) AS total
        FROM transactions
        WHERE user_id = ?
          AND transaction_type = 'income'
          AND is_deleted = 0
          AND transaction_date BETWEEN ? AND ?
    """, (user_id, month_start, month_end)).fetchone()

    monthly_expense_row = db.execute("""
        SELECT COALESCE(SUM(amount), 0) AS total
        FROM transactions
        WHERE user_id = ?
          AND transaction_type = 'expense'
          AND is_deleted = 0
          AND transaction_date BETWEEN ? AND ?
    """, (user_id, month_start, month_end)).fetchone()

    recent_transactions = db.execute("""
        SELECT *
        FROM transactions
        WHERE user_id = ? AND is_deleted = 0
        ORDER BY transaction_date DESC, id DESC
        LIMIT 5
    """, (user_id,)).fetchall()

    category_rows = db.execute("""
        SELECT category, COALESCE(SUM(amount), 0) AS total
        FROM transactions
        WHERE user_id = ?
          AND transaction_type = 'expense'
          AND is_deleted = 0
          AND transaction_date BETWEEN ? AND ?
        GROUP BY category
        ORDER BY total DESC
    """, (user_id, month_start, month_end)).fetchall()

    pie_labels = [row["category"] for row in category_rows]
    pie_values = [float(row["total"]) for row in category_rows]

    trend_rows = db.execute("""
        SELECT substr(transaction_date, 1, 7) AS month,
               SUM(CASE WHEN transaction_type = 'income' THEN amount ELSE 0 END) AS income_total,
               SUM(CASE WHEN transaction_type = 'expense' THEN amount ELSE 0 END) AS expense_total
        FROM transactions
        WHERE user_id = ? AND is_deleted = 0
        GROUP BY substr(transaction_date, 1, 7)
        ORDER BY month ASC
        LIMIT 12
    """, (user_id,)).fetchall()

    line_labels = [row["month"] for row in trend_rows]
    line_income_values = [float(row["income_total"] or 0) for row in trend_rows]
    line_expense_values = [float(row["expense_total"] or 0) for row in trend_rows]

    total_income = float(total_income_row["total"] or 0)
    total_expense = float(total_expense_row["total"] or 0)
    monthly_income = float(monthly_income_row["total"] or 0)
    monthly_expense = float(monthly_expense_row["total"] or 0)
    total_balance = total_income - total_expense

    return {
        "total_balance": total_balance,
        "monthly_income": monthly_income,
        "monthly_expense": monthly_expense,
        "total_income": total_income,
        "total_expense": total_expense,
        "recent_transactions": recent_transactions,
        "pie_labels": pie_labels,
        "pie_values": pie_values,
        "line_labels": line_labels,
        "line_income_values": line_income_values,
        "line_expense_values": line_expense_values,
        "month_start": month_start,
        "month_end": month_end
    }


def generate_ai_insights(user_id, selected_month=None):
    db = get_db()

    if not selected_month:
        selected_month = datetime.now().strftime("%Y-%m")

    previous_month = shift_month(selected_month, -1)

    current_row = db.execute("""
        SELECT
            COALESCE(SUM(CASE WHEN transaction_type = 'income' THEN amount ELSE 0 END), 0) AS income_total,
            COALESCE(SUM(CASE WHEN transaction_type = 'expense' THEN amount ELSE 0 END), 0) AS expense_total,
            COUNT(*) AS total_transactions
        FROM transactions
        WHERE user_id = ?
          AND is_deleted = 0
          AND substr(transaction_date, 1, 7) = ?
    """, (user_id, selected_month)).fetchone()

    previous_row = db.execute("""
        SELECT
            COALESCE(SUM(CASE WHEN transaction_type = 'expense' THEN amount ELSE 0 END), 0) AS expense_total
        FROM transactions
        WHERE user_id = ?
          AND is_deleted = 0
          AND substr(transaction_date, 1, 7) = ?
    """, (user_id, previous_month)).fetchone()

    top_category_row = db.execute("""
        SELECT
            category,
            COALESCE(SUM(amount), 0) AS total
        FROM transactions
        WHERE user_id = ?
          AND is_deleted = 0
          AND transaction_type = 'expense'
          AND substr(transaction_date, 1, 7) = ?
        GROUP BY category
        ORDER BY total DESC
        LIMIT 1
    """, (user_id, selected_month)).fetchone()

    last_three_months_rows = db.execute("""
        SELECT
            substr(transaction_date, 1, 7) AS month,
            COALESCE(SUM(amount), 0) AS expense_total
        FROM transactions
        WHERE user_id = ?
          AND is_deleted = 0
          AND transaction_type = 'expense'
          AND substr(transaction_date, 1, 7) <= ?
        GROUP BY substr(transaction_date, 1, 7)
        ORDER BY month DESC
        LIMIT 3
    """, (user_id, selected_month)).fetchall()

    income_total = float(current_row["income_total"] or 0)
    expense_total = float(current_row["expense_total"] or 0)
    previous_expense_total = float(previous_row["expense_total"] or 0)

    predicted_next_expense = 0
    if last_three_months_rows:
        predicted_next_expense = round(
            sum(float(row["expense_total"] or 0) for row in last_three_months_rows) / len(last_three_months_rows),
            2
        )

    insights = []

    if previous_expense_total > 0:
        change_percent = ((expense_total - previous_expense_total) / previous_expense_total) * 100

        if change_percent > 10:
            insights.append({
                "title": "Overspending Detected",
                "message": f"You spent {change_percent:.1f}% more than {previous_month}. Try reducing non-essential spending this month.",
                "tone": "danger"
            })
        elif change_percent < -10:
            insights.append({
                "title": "Great Improvement",
                "message": f"You spent {abs(change_percent):.1f}% less than {previous_month}. Your spending control is improving.",
                "tone": "success"
            })
        else:
            insights.append({
                "title": "Stable Spending Pattern",
                "message": f"Your spending is close to last month, with only a {abs(change_percent):.1f}% change.",
                "tone": "info"
            })
    else:
        insights.append({
            "title": "No Previous Month Data",
            "message": f"There is not enough previous-month data before {selected_month} to compare spending trends.",
            "tone": "secondary"
        })

    if top_category_row and expense_total > 0:
        top_category = top_category_row["category"]
        top_category_total = float(top_category_row["total"] or 0)
        top_category_percent = (top_category_total / expense_total) * 100
        savings_hint = round(top_category_total * 0.10, 2)

        insights.append({
            "title": "Top Spending Category",
            "message": f"{top_category} is your biggest expense in {selected_month}, making up {top_category_percent:.1f}% of total expenses. Cutting 10% here could save about ₹{savings_hint:.2f}.",
            "tone": "warning"
        })
    else:
        insights.append({
            "title": "No Expense Category Data",
            "message": f"No expense category breakdown is available for {selected_month}. Add more transactions to get category insights.",
            "tone": "secondary"
        })

    if predicted_next_expense > 0:
        insights.append({
            "title": "Predicted Next Month Expense",
            "message": f"Based on your recent spending trend, your next month's expense may be around ₹{predicted_next_expense:.2f}.",
            "tone": "primary"
        })
    else:
        insights.append({
            "title": "Prediction Not Available",
            "message": "Not enough expense history is available yet to predict future spending.",
            "tone": "secondary"
        })

    if income_total > 0:
        savings_possible = income_total - expense_total
        if savings_possible > 0:
            insights.append({
                "title": "Savings Opportunity",
                "message": f"You could potentially save ₹{savings_possible:.2f} in {selected_month} if you keep spending at the current level.",
                "tone": "success"
            })
        else:
            insights.append({
                "title": "Budget Warning",
                "message": f"Your expenses in {selected_month} are higher than or equal to your income. Consider reducing variable costs like Food, Travel, or Shopping.",
                "tone": "danger"
            })

    return {
        "selected_month": selected_month,
        "previous_month": previous_month,
        "predicted_next_expense": predicted_next_expense,
        "insights": insights
    }


def get_selected_export_months(export_scope, selected_months, user_id):
    db = get_db()

    if export_scope == "selected" and selected_months:
        return sorted(list(set([m.strip() for m in selected_months if m.strip()])))

    all_months_rows = db.execute("""
        SELECT DISTINCT substr(transaction_date, 1, 7) AS month
        FROM transactions
        WHERE user_id = ? AND is_deleted = 0
        ORDER BY month ASC
    """, (user_id,)).fetchall()

    return [row["month"] for row in all_months_rows]


def fetch_export_transactions(user_id, months_to_export):
    db = get_db()

    if not months_to_export:
        return [], []

    placeholders = ",".join(["?"] * len(months_to_export))
    params = [user_id] + months_to_export

    transactions = db.execute(f"""
        SELECT id, title, transaction_type, category, amount, notes, transaction_date
        FROM transactions
        WHERE user_id = ?
          AND is_deleted = 0
          AND substr(transaction_date, 1, 7) IN ({placeholders})
        ORDER BY transaction_date ASC, id ASC
    """, params).fetchall()

    monthly_summary = db.execute(f"""
        SELECT
            substr(transaction_date, 1, 7) AS month,
            COALESCE(SUM(CASE WHEN transaction_type = 'income' THEN amount ELSE 0 END), 0) AS total_income,
            COALESCE(SUM(CASE WHEN transaction_type = 'expense' THEN amount ELSE 0 END), 0) AS total_expense,
            COUNT(*) AS total_transactions
        FROM transactions
        WHERE user_id = ?
          AND is_deleted = 0
          AND substr(transaction_date, 1, 7) IN ({placeholders})
        GROUP BY substr(transaction_date, 1, 7)
        ORDER BY month ASC
    """, params).fetchall()

    return transactions, monthly_summary


def build_overall_export_summary(monthly_summary):
    total_income = sum(float(row["total_income"] or 0) for row in monthly_summary)
    total_expense = sum(float(row["total_expense"] or 0) for row in monthly_summary)
    total_balance = total_income - total_expense
    total_transactions = sum(int(row["total_transactions"] or 0) for row in monthly_summary)

    return {
        "total_income": total_income,
        "total_expense": total_expense,
        "total_balance": total_balance,
        "total_transactions": total_transactions
    }


def export_transactions_excel(user_id, months_to_export):
    transactions, monthly_summary = fetch_export_transactions(user_id, months_to_export)
    overall_summary = build_overall_export_summary(monthly_summary)

    wb = Workbook()
    ws_summary = wb.active
    ws_summary.title = "Summary"

    header_fill = PatternFill(start_color="1F4E78", end_color="1F4E78", fill_type="solid")
    header_font = Font(color="FFFFFF", bold=True)

    ws_summary["A1"] = "Financial Report"
    ws_summary["A1"].font = Font(bold=True, size=16)

    ws_summary["A3"] = "Months Included"
    ws_summary["B3"] = ", ".join(months_to_export)

    ws_summary["A5"] = "Total Income"
    ws_summary["B5"] = overall_summary["total_income"]

    ws_summary["A6"] = "Total Expense"
    ws_summary["B6"] = overall_summary["total_expense"]

    ws_summary["A7"] = "Total Balance"
    ws_summary["B7"] = overall_summary["total_balance"]

    ws_summary["A8"] = "Total Transactions"
    ws_summary["B8"] = overall_summary["total_transactions"]

    ws_summary["A10"] = "Month"
    ws_summary["B10"] = "Income"
    ws_summary["C10"] = "Expense"
    ws_summary["D10"] = "Balance"
    ws_summary["E10"] = "Transactions"

    for cell in ws_summary[10]:
        cell.fill = header_fill
        cell.font = header_font

    row_num = 11
    for row in monthly_summary:
        income = float(row["total_income"] or 0)
        expense = float(row["total_expense"] or 0)
        balance = income - expense

        ws_summary[f"A{row_num}"] = row["month"]
        ws_summary[f"B{row_num}"] = income
        ws_summary[f"C{row_num}"] = expense
        ws_summary[f"D{row_num}"] = balance
        ws_summary[f"E{row_num}"] = int(row["total_transactions"] or 0)
        row_num += 1

    ws_data = wb.create_sheet("Transactions")
    ws_data.append(["ID", "Title", "Type", "Category", "Amount", "Notes", "Date"])

    for cell in ws_data[1]:
        cell.fill = header_fill
        cell.font = header_font

    for tx in transactions:
        ws_data.append([
            tx["id"],
            tx["title"],
            tx["transaction_type"],
            tx["category"],
            float(tx["amount"]),
            tx["notes"] or "",
            tx["transaction_date"]
        ])

    for ws in [ws_summary, ws_data]:
        for col in ws.columns:
            max_length = 0
            column_letter = col[0].column_letter
            for cell in col:
                try:
                    max_length = max(max_length, len(str(cell.value)))
                except Exception:
                    pass
            ws.column_dimensions[column_letter].width = min(max_length + 2, 30)

    output = BytesIO()
    wb.save(output)
    output.seek(0)
    return output


def export_transactions_pdf(user_id, months_to_export):
    transactions, monthly_summary = fetch_export_transactions(user_id, months_to_export)
    overall_summary = build_overall_export_summary(monthly_summary)

    output = BytesIO()
    doc = SimpleDocTemplate(output, pagesize=landscape(A4))
    styles = getSampleStyleSheet()
    elements = []

    elements.append(Paragraph("Financial Transactions Report", styles["Title"]))
    elements.append(Spacer(1, 12))
    elements.append(Paragraph(f"Months Included: {', '.join(months_to_export)}", styles["Normal"]))
    elements.append(Spacer(1, 12))

    summary_table_data = [
        ["Metric", "Value"],
        ["Total Income", f"₹{overall_summary['total_income']:.2f}"],
        ["Total Expense", f"₹{overall_summary['total_expense']:.2f}"],
        ["Total Balance", f"₹{overall_summary['total_balance']:.2f}"],
        ["Total Transactions", str(overall_summary["total_transactions"])]
    ]

    summary_table = Table(summary_table_data, hAlign="LEFT")
    summary_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.darkblue),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("BACKGROUND", (0, 1), (-1, -1), colors.whitesmoke),
    ]))
    elements.append(summary_table)
    elements.append(Spacer(1, 18))

    month_summary_data = [["Month", "Income", "Expense", "Balance", "Transactions"]]
    for row in monthly_summary:
        income = float(row["total_income"] or 0)
        expense = float(row["total_expense"] or 0)
        balance = income - expense
        month_summary_data.append([
            row["month"],
            f"₹{income:.2f}",
            f"₹{expense:.2f}",
            f"₹{balance:.2f}",
            str(row["total_transactions"])
        ])

    month_table = Table(month_summary_data, hAlign="LEFT")
    month_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.darkgreen),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("BACKGROUND", (0, 1), (-1, -1), colors.beige),
    ]))
    elements.append(Paragraph("Monthly Summary", styles["Heading2"]))
    elements.append(month_table)
    elements.append(Spacer(1, 18))

    transaction_data = [["Date", "Title", "Type", "Category", "Amount", "Notes"]]
    for tx in transactions:
        transaction_data.append([
            tx["transaction_date"],
            tx["title"],
            tx["transaction_type"],
            tx["category"],
            f"₹{float(tx['amount']):.2f}",
            (tx["notes"] or "")[:30]
        ])

    tx_table = Table(transaction_data, repeatRows=1)
    tx_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.black),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("BACKGROUND", (0, 1), (-1, -1), colors.whitesmoke),
    ]))
    elements.append(Paragraph("Transactions", styles["Heading2"]))
    elements.append(tx_table)

    doc.build(elements)
    output.seek(0)
    return output


# ----------------------------
# Candlestick utility helpers
# ----------------------------
def allowed_image_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_IMAGE_EXTENSIONS


def preprocess_candlestick_image(filepath):
    img = cv2.imread(filepath, cv2.IMREAD_GRAYSCALE)
    if img is None:
        raise ValueError("Unable to read uploaded image.")

    img = cv2.resize(img, (40, 40))
    img = img.astype("float32") / 255.0

    img = np.expand_dims(img, axis=-1)
    img = np.expand_dims(img, axis=0)
    return img


# ----------------------------
# Public routes
# ----------------------------
@app.route("/")
def index():
    return render_template("index.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        full_name = request.form.get("full_name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "").strip()
        confirm_password = request.form.get("confirm_password", "").strip()
        role = request.form.get("role", "user").strip()

        if not full_name or not email or not password or not confirm_password:
            flash("All fields are required.", "danger")
            return redirect(url_for("register"))

        if password != confirm_password:
            flash("Passwords do not match.", "danger")
            return redirect(url_for("register"))

        if role not in ["superadmin", "user"]:
            flash("Invalid role selected.", "danger")
            return redirect(url_for("register"))

        db = get_db()
        cursor = db.cursor()

        existing_user = cursor.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
        if existing_user and existing_user["is_deleted"] == 0:
            flash("Email already registered. Please login.", "warning")
            return redirect(url_for("login"))

        if existing_user and existing_user["is_deleted"] == 1:
            flash("This email belongs to a deleted account. Please contact superadmin.", "warning")
            return redirect(url_for("login"))

        hashed_password = generate_password_hash(password)

        cursor.execute("""
            INSERT INTO users (full_name, email, password, role, is_deleted)
            VALUES (?, ?, ?, ?, 0)
        """, (full_name, email, hashed_password, role))
        db.commit()

        flash("Registration successful. Please login.", "success")
        return redirect(url_for("login"))

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "").strip()

        if not email or not password:
            flash("Email and password are required.", "danger")
            return redirect(url_for("login"))

        db = get_db()
        user = db.execute("""
            SELECT * FROM users
            WHERE email = ? AND is_deleted = 0
        """, (email,)).fetchone()

        if user and check_password_hash(user["password"], password):
            session.clear()
            session["user_id"] = user["id"]
            session["full_name"] = user["full_name"]
            session["email"] = user["email"]
            session["role"] = user["role"]

            flash("Login successful.", "success")

            if user["role"] == "superadmin":
                return redirect(url_for("super_admin_dashboard"))
            return redirect(url_for("user_dashboard"))

        flash("Invalid email or password.", "danger")
        return redirect(url_for("login"))

    return render_template("login.html")


@app.route("/forgot-password", methods=["GET", "POST"])
def forgot_password():
    reset_link = None

    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()

        if not email:
            flash("Please enter your email.", "danger")
            return redirect(url_for("forgot_password"))

        db = get_db()
        user = db.execute("""
            SELECT * FROM users
            WHERE email = ? AND is_deleted = 0
        """, (email,)).fetchone()

        if not user:
            flash("No active account found with that email.", "warning")
            return redirect(url_for("forgot_password"))

        token = secrets.token_urlsafe(32)

        db.execute("INSERT INTO password_resets (email, token) VALUES (?, ?)", (email, token))
        db.commit()

        reset_link = url_for("reset_password", token=token, _external=True)
        flash("Password reset link generated successfully.", "success")

    return render_template("forgot_password.html", reset_link=reset_link)


@app.route("/reset-password/<token>", methods=["GET", "POST"])
def reset_password(token):
    db = get_db()
    reset_record = db.execute("""
        SELECT * FROM password_resets
        WHERE token = ?
    """, (token,)).fetchone()

    if not reset_record:
        flash("Invalid or expired reset link.", "danger")
        return redirect(url_for("forgot_password"))

    if request.method == "POST":
        password = request.form.get("password", "").strip()
        confirm_password = request.form.get("confirm_password", "").strip()

        if not password or not confirm_password:
            flash("Both password fields are required.", "danger")
            return redirect(url_for("reset_password", token=token))

        if password != confirm_password:
            flash("Passwords do not match.", "danger")
            return redirect(url_for("reset_password", token=token))

        hashed_password = generate_password_hash(password)

        db.execute("UPDATE users SET password = ? WHERE email = ?", (hashed_password, reset_record["email"]))
        db.execute("DELETE FROM password_resets WHERE email = ?", (reset_record["email"],))
        db.commit()

        flash("Password reset successful. Please login.", "success")
        return redirect(url_for("login"))

    return render_template("reset_password.html", token=token)


# ----------------------------
# Dashboard routes
# ----------------------------
@app.route("/superadmin/dashboard")
@login_required
@role_required("superadmin")
def super_admin_dashboard():
    db = get_db()

    total_users = db.execute("""
        SELECT COUNT(*) AS count
        FROM users
        WHERE role = 'user' AND is_deleted = 0
    """).fetchone()["count"]

    total_superadmins = db.execute("""
        SELECT COUNT(*) AS count
        FROM users
        WHERE role = 'superadmin' AND is_deleted = 0
    """).fetchone()["count"]

    recent_users = db.execute("""
        SELECT id, full_name, email, role, created_at
        FROM users
        WHERE is_deleted = 0
        ORDER BY id DESC
        LIMIT 5
    """).fetchall()

    deleted_users_count = db.execute("""
        SELECT COUNT(*) AS count
        FROM users
        WHERE is_deleted = 1
    """).fetchone()["count"]

    return render_template(
        "super_admin_dashboard.html",
        total_users=total_users,
        total_superadmins=total_superadmins,
        recent_users=recent_users,
        deleted_users_count=deleted_users_count
    )


@app.route("/user/dashboard")
@login_required
@role_required("user")
def user_dashboard():
    dashboard_data = build_dashboard_data(session["user_id"])
    return render_template("user_dashboard.html", **dashboard_data)


# ----------------------------
# Transactions routes
# ----------------------------
@app.route("/transactions")
@login_required
@role_required("user")
def transactions():
    db = get_db()
    user_id = session["user_id"]

    search_query = request.args.get("search", "").strip()
    filter_type = request.args.get("type", "").strip().lower()
    filter_category = request.args.get("category", "").strip()
    filter_month = request.args.get("month", "").strip()
    page = request.args.get("page", 1, type=int)

    per_page_raw = request.args.get("per_page", "10").strip().lower()
    if per_page_raw == "all":
        per_page = "all"
    else:
        try:
            per_page = int(per_page_raw)
            if per_page not in [5, 10, 20, 50]:
                per_page = 10
        except ValueError:
            per_page = 10

    where_clauses = ["user_id = ?", "is_deleted = 0"]
    params = [user_id]

    if filter_type in ["income", "expense"]:
        where_clauses.append("transaction_type = ?")
        params.append(filter_type)

    if filter_category:
        where_clauses.append("category = ?")
        params.append(filter_category)

    if filter_month:
        where_clauses.append("substr(transaction_date, 1, 7) = ?")
        params.append(filter_month)

    if search_query:
        where_clauses.append("""
            (
                LOWER(title) LIKE ?
                OR LOWER(transaction_type) LIKE ?
                OR LOWER(category) LIKE ?
                OR LOWER(COALESCE(notes, '')) LIKE ?
                OR CAST(amount AS TEXT) LIKE ?
                OR transaction_date LIKE ?
            )
        """)
        like_value = f"%{search_query.lower()}%"
        params.extend([like_value, like_value, like_value, like_value, like_value, like_value])

    where_sql = " AND ".join(where_clauses)

    count_query = f"""
        SELECT COUNT(*) AS count
        FROM transactions
        WHERE {where_sql}
    """
    total_filtered_transactions = db.execute(count_query, params).fetchone()["count"]

    base_select_query = f"""
        SELECT *
        FROM transactions
        WHERE {where_sql}
        ORDER BY transaction_date DESC, id DESC
    """

    if per_page == "all":
        all_transactions = db.execute(base_select_query, params).fetchall()
        current_page = 1
        total_pages = 1
    else:
        current_page = max(page, 1)
        total_pages = max(math.ceil(total_filtered_transactions / per_page), 1)

        if current_page > total_pages:
            current_page = total_pages

        offset = (current_page - 1) * per_page
        paginated_query = base_select_query + " LIMIT ? OFFSET ?"
        paginated_params = params + [per_page, offset]
        all_transactions = db.execute(paginated_query, paginated_params).fetchall()

    summary_where = ["user_id = ?", "is_deleted = 0"]
    summary_params = [user_id]

    if filter_month:
        summary_where.append("substr(transaction_date, 1, 7) = ?")
        summary_params.append(filter_month)

    summary_where_sql = " AND ".join(summary_where)

    summary_row = db.execute(f"""
        SELECT
            SUM(CASE WHEN transaction_type = 'income' THEN amount ELSE 0 END) AS income_total,
            SUM(CASE WHEN transaction_type = 'expense' THEN amount ELSE 0 END) AS expense_total
        FROM transactions
        WHERE {summary_where_sql}
    """, summary_params).fetchone()

    monthly_income = float(summary_row["income_total"] or 0)
    monthly_expense = float(summary_row["expense_total"] or 0)
    monthly_balance = monthly_income - monthly_expense

    counts_row = db.execute(f"""
        SELECT
            COUNT(*) AS total_count,
            SUM(CASE WHEN transaction_type = 'income' THEN 1 ELSE 0 END) AS income_count,
            SUM(CASE WHEN transaction_type = 'expense' THEN 1 ELSE 0 END) AS expense_count
        FROM transactions
        WHERE {summary_where_sql}
    """, summary_params).fetchone()

    category_counts = db.execute(f"""
        SELECT category, COUNT(*) AS category_count
        FROM transactions
        WHERE {summary_where_sql}
        GROUP BY category
        ORDER BY category_count DESC, category ASC
    """, summary_params).fetchall()

    available_months = db.execute("""
        SELECT DISTINCT substr(transaction_date, 1, 7) AS month
        FROM transactions
        WHERE user_id = ? AND is_deleted = 0
        ORDER BY month DESC
    """, (user_id,)).fetchall()

    if filter_month:
        summary_label = f"Selected Month ({filter_month})"
        ai_month = filter_month
    else:
        summary_label = "All Time"
        ai_month = datetime.now().strftime("%Y-%m")

    ai_data = generate_ai_insights(user_id, ai_month)

    query_string_without_page = (
        f"search={search_query}"
        f"&type={filter_type}"
        f"&category={filter_category}"
        f"&month={filter_month}"
        f"&per_page={per_page if per_page == 'all' else str(per_page)}"
    )

    return render_template(
        "transactions.html",
        transactions=all_transactions,
        monthly_income=monthly_income,
        monthly_expense=monthly_expense,
        monthly_balance=monthly_balance,
        filter_type=filter_type,
        filter_category=filter_category,
        filter_month=filter_month,
        search_query=search_query,
        per_page=per_page,
        current_page=current_page,
        total_pages=total_pages,
        total_filtered_transactions=total_filtered_transactions,
        overall_counts=counts_row,
        category_counts=category_counts,
        available_months=available_months,
        query_string_without_page=query_string_without_page,
        summary_label=summary_label,
        ai_insights=ai_data["insights"],
        ai_selected_month=ai_data["selected_month"],
        predicted_next_expense=ai_data["predicted_next_expense"]
    )


@app.route("/transactions/bulk-delete", methods=["POST"])
@login_required
@role_required("user")
def bulk_delete_transactions():
    selected_transaction_ids = request.form.getlist("selected_transactions")

    if not selected_transaction_ids:
        flash("Please select at least one transaction to delete.", "warning")
        return redirect(url_for("transactions"))

    db = get_db()
    safe_ids = []

    for transaction_id in selected_transaction_ids:
        try:
            safe_ids.append(int(transaction_id))
        except ValueError:
            continue

    if not safe_ids:
        flash("No valid transactions selected.", "warning")
        return redirect(url_for("transactions"))

    placeholders = ",".join(["?"] * len(safe_ids))
    query = f"""
        UPDATE transactions
        SET is_deleted = 1,
            updated_at = CURRENT_TIMESTAMP
        WHERE user_id = ?
          AND id IN ({placeholders})
          AND is_deleted = 0
    """

    db.execute(query, [session["user_id"]] + safe_ids)
    db.commit()

    flash("Selected transactions deleted successfully.", "success")
    return redirect(url_for("transactions"))


@app.route("/transactions/add", methods=["GET", "POST"])
@login_required
@role_required("user")
def add_transaction():
    if request.method == "POST":
        transaction_type = request.form.get("transaction_type", "").strip().lower()
        title = request.form.get("title", "").strip()
        amount = request.form.get("amount", "").strip()
        category = request.form.get("category", "").strip()
        transaction_date = request.form.get("transaction_date", "").strip()
        notes = request.form.get("notes", "").strip()

        if transaction_type not in ["income", "expense"]:
            flash("Invalid transaction type.", "danger")
            return redirect(url_for("add_transaction"))

        if not title or not amount or not category or not transaction_date:
            flash("Please fill all required fields.", "danger")
            return redirect(url_for("add_transaction"))

        try:
            amount = float(amount)
            if amount < 0:
                raise ValueError
        except ValueError:
            flash("Amount must be a valid positive number.", "danger")
            return redirect(url_for("add_transaction"))

        allowed_categories = get_allowed_categories(transaction_type)
        if category not in allowed_categories:
            flash("Invalid category selected.", "danger")
            return redirect(url_for("add_transaction"))

        db = get_db()
        db.execute("""
            INSERT INTO transactions (
                user_id,
                transaction_type,
                title,
                amount,
                category,
                notes,
                transaction_date,
                is_deleted
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, 0)
        """, (
            session["user_id"],
            transaction_type,
            title,
            amount,
            category,
            notes,
            transaction_date
        ))
        db.commit()

        flash("Transaction added successfully.", "success")
        return redirect(url_for("transactions"))

    today_date = datetime.now().strftime("%Y-%m-%d")
    return render_template(
        "add_transaction.html",
        expense_categories=EXPENSE_CATEGORIES,
        income_categories=INCOME_CATEGORIES,
        today_date=today_date
    )


@app.route("/transactions/edit/<int:transaction_id>", methods=["GET", "POST"])
@login_required
@role_required("user")
def edit_transaction(transaction_id):
    db = get_db()
    transaction = db.execute("""
        SELECT *
        FROM transactions
        WHERE id = ? AND user_id = ? AND is_deleted = 0
    """, (transaction_id, session["user_id"])).fetchone()

    if not transaction:
        flash("Transaction not found.", "danger")
        return redirect(url_for("transactions"))

    if request.method == "POST":
        transaction_type = request.form.get("transaction_type", "").strip().lower()
        title = request.form.get("title", "").strip()
        amount = request.form.get("amount", "").strip()
        category = request.form.get("category", "").strip()
        transaction_date = request.form.get("transaction_date", "").strip()
        notes = request.form.get("notes", "").strip()

        if transaction_type not in ["income", "expense"]:
            flash("Invalid transaction type.", "danger")
            return redirect(url_for("edit_transaction", transaction_id=transaction_id))

        if not title or not amount or not category or not transaction_date:
            flash("Please fill all required fields.", "danger")
            return redirect(url_for("edit_transaction", transaction_id=transaction_id))

        try:
            amount = float(amount)
            if amount < 0:
                raise ValueError
        except ValueError:
            flash("Amount must be a valid positive number.", "danger")
            return redirect(url_for("edit_transaction", transaction_id=transaction_id))

        allowed_categories = get_allowed_categories(transaction_type)
        if category not in allowed_categories:
            flash("Invalid category selected.", "danger")
            return redirect(url_for("edit_transaction", transaction_id=transaction_id))

        db.execute("""
            UPDATE transactions
            SET transaction_type = ?,
                title = ?,
                amount = ?,
                category = ?,
                notes = ?,
                transaction_date = ?,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ? AND user_id = ?
        """, (
            transaction_type,
            title,
            amount,
            category,
            notes,
            transaction_date,
            transaction_id,
            session["user_id"]
        ))
        db.commit()

        flash("Transaction updated successfully.", "success")
        return redirect(url_for("transactions"))

    return render_template(
        "edit_transaction.html",
        transaction=transaction,
        expense_categories=EXPENSE_CATEGORIES,
        income_categories=INCOME_CATEGORIES
    )


@app.route("/transactions/delete/<int:transaction_id>", methods=["POST"])
@login_required
@role_required("user")
def delete_transaction(transaction_id):
    db = get_db()
    transaction = db.execute("""
        SELECT *
        FROM transactions
        WHERE id = ? AND user_id = ? AND is_deleted = 0
    """, (transaction_id, session["user_id"])).fetchone()

    if not transaction:
        flash("Transaction not found.", "danger")
        return redirect(url_for("transactions"))

    db.execute("""
        UPDATE transactions
        SET is_deleted = 1,
            updated_at = CURRENT_TIMESTAMP
        WHERE id = ? AND user_id = ?
    """, (transaction_id, session["user_id"]))
    db.commit()

    flash("Transaction deleted successfully.", "info")
    return redirect(url_for("transactions"))


@app.route("/transactions/export/excel", methods=["POST"])
@login_required
@role_required("user")
def export_transactions_to_excel():
    export_scope = request.form.get("export_scope", "all").strip().lower()
    selected_months = request.form.getlist("selected_months")

    months_to_export = get_selected_export_months(export_scope, selected_months, session["user_id"])

    if not months_to_export:
        flash("No months available for export.", "warning")
        return redirect(url_for("transactions"))

    output = export_transactions_excel(session["user_id"], months_to_export)
    filename = f"financial_report_{'_'.join(months_to_export)}.xlsx"

    return send_file(
        output,
        as_attachment=True,
        download_name=filename,
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )


@app.route("/transactions/export/pdf", methods=["POST"])
@login_required
@role_required("user")
def export_transactions_to_pdf():
    export_scope = request.form.get("export_scope", "all").strip().lower()
    selected_months = request.form.getlist("selected_months")

    months_to_export = get_selected_export_months(export_scope, selected_months, session["user_id"])

    if not months_to_export:
        flash("No months available for export.", "warning")
        return redirect(url_for("transactions"))

    output = export_transactions_pdf(session["user_id"], months_to_export)
    filename = f"financial_report_{'_'.join(months_to_export)}.pdf"

    return send_file(
        output,
        as_attachment=True,
        download_name=filename,
        mimetype="application/pdf"
    )


# ----------------------------
# Candlestick Predictor Routes
# ----------------------------
@app.route("/candlestick/upload")
@login_required
def upload_image():
    return render_template(
        "upload_image.html",
        model_loaded=bool(candlestick_model),
        model_error=candlestick_model_error
    )


@app.route("/candlestick/predict", methods=["POST"])
@login_required
def candlestick_predict():
    if candlestick_model is None:
        flash(f"Candlestick model is not available. {candlestick_model_error or ''}", "danger")
        return redirect(url_for("upload_image"))

    if "image" not in request.files:
        flash("No image file uploaded.", "danger")
        return redirect(url_for("upload_image"))

    file = request.files["image"]

    if file.filename == "":
        flash("No file selected.", "danger")
        return redirect(url_for("upload_image"))

    if not allowed_image_file(file.filename):
        flash("Invalid file type. Please upload png, jpg, jpeg, or webp image.", "danger")
        return redirect(url_for("upload_image"))

    safe_filename = secure_filename(file.filename)
    timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
    final_filename = f"{timestamp}_{safe_filename}"
    filepath = os.path.join(UPLOAD_FOLDER, final_filename)

    try:
        file.save(filepath)

        x = preprocess_candlestick_image(filepath)

        probs = candlestick_model.predict(x, verbose=0)[0]
        pred_index = int(np.argmax(probs))
        result = LABELS[pred_index]

        confidence = round(float(probs[pred_index]) * 100, 2)
        probability_rows = [
            {"label": label, "probability": round(float(prob) * 100, 2)}
            for label, prob in zip(LABELS, probs)
        ]

        return render_template(
            "result.html",
            prediction=result,
            confidence=confidence,
            image_path=filepath,
            probs=probability_rows
        )

    except Exception as pred_ex:
        flash(f"Prediction failed: {str(pred_ex)}", "danger")
        return redirect(url_for("upload_image"))


# ----------------------------
# Superadmin user management
# ----------------------------
@app.route("/superadmin/all-users")
@login_required
@role_required("superadmin")
def all_users():
    db = get_db()

    active_users = db.execute("""
        SELECT id, full_name, email, role, created_at
        FROM users
        WHERE is_deleted = 0
        ORDER BY id DESC
    """).fetchall()

    deleted_users = db.execute("""
        SELECT id, full_name, email, role, created_at, deleted_at
        FROM users
        WHERE is_deleted = 1
        ORDER BY id DESC
    """).fetchall()

    return render_template(
        "all_users.html",
        active_users=active_users,
        deleted_users=deleted_users
    )


@app.route("/superadmin/update-role/<int:user_id>", methods=["GET", "POST"])
@login_required
@role_required("superadmin")
def update_role(user_id):
    db = get_db()
    user = db.execute("""
        SELECT id, full_name, email, role, created_at, is_deleted
        FROM users
        WHERE id = ?
    """, (user_id,)).fetchone()

    if not user:
        flash("User not found.", "danger")
        return redirect(url_for("all_users"))

    if request.method == "POST":
        if user["id"] == session.get("user_id"):
            flash("You cannot change your own role from this page.", "warning")
            return redirect(url_for("update_role", user_id=user_id))

        new_role = request.form.get("role", "").strip()

        if new_role not in ["superadmin", "user"]:
            flash("Invalid role selected.", "danger")
            return redirect(url_for("update_role", user_id=user_id))

        db.execute("UPDATE users SET role = ? WHERE id = ?", (new_role, user_id))
        db.commit()

        flash("User role updated successfully.", "success")
        return redirect(url_for("all_users"))

    return render_template("update_role.html", user=user)


@app.route("/superadmin/soft-delete-users", methods=["POST"])
@login_required
@role_required("superadmin")
def soft_delete_users():
    selected_user_ids = request.form.getlist("selected_users")

    if not selected_user_ids:
        flash("Please select at least one user to soft delete.", "warning")
        return redirect(url_for("all_users"))

    db = get_db()
    safe_ids = []

    for uid in selected_user_ids:
        try:
            parsed_id = int(uid)
            if parsed_id != session.get("user_id"):
                safe_ids.append(parsed_id)
        except ValueError:
            continue

    if not safe_ids:
        flash("No valid users selected for soft delete.", "warning")
        return redirect(url_for("all_users"))

    placeholders = ",".join(["?"] * len(safe_ids))
    query = f"""
        UPDATE users
        SET is_deleted = 1, deleted_at = CURRENT_TIMESTAMP
        WHERE id IN ({placeholders})
    """
    db.execute(query, safe_ids)
    db.commit()

    flash("Selected users soft deleted successfully.", "success")
    return redirect(url_for("all_users"))


@app.route("/superadmin/hard-delete-users", methods=["POST"])
@login_required
@role_required("superadmin")
def hard_delete_users():
    selected_user_ids = request.form.getlist("selected_users")

    if not selected_user_ids:
        flash("Please select at least one user to hard delete.", "warning")
        return redirect(url_for("all_users"))

    db = get_db()
    safe_ids = []

    for uid in selected_user_ids:
        try:
            parsed_id = int(uid)
            if parsed_id != session.get("user_id"):
                safe_ids.append(parsed_id)
        except ValueError:
            continue

    if not safe_ids:
        flash("No valid users selected for hard delete.", "warning")
        return redirect(url_for("all_users"))

    placeholders = ",".join(["?"] * len(safe_ids))
    query = f"DELETE FROM users WHERE id IN ({placeholders})"
    db.execute(query, safe_ids)
    db.commit()

    flash("Selected users hard deleted permanently.", "success")
    return redirect(url_for("all_users"))


@app.route("/superadmin/restore-users", methods=["POST"])
@login_required
@role_required("superadmin")
def restore_users():
    selected_user_ids = request.form.getlist("selected_deleted_users")

    if not selected_user_ids:
        flash("Please select at least one deleted user to restore.", "warning")
        return redirect(url_for("all_users"))

    db = get_db()
    safe_ids = []

    for uid in selected_user_ids:
        try:
            safe_ids.append(int(uid))
        except ValueError:
            continue

    if not safe_ids:
        flash("No valid deleted users selected.", "warning")
        return redirect(url_for("all_users"))

    placeholders = ",".join(["?"] * len(safe_ids))
    query = f"""
        UPDATE users
        SET is_deleted = 0, deleted_at = NULL
        WHERE id IN ({placeholders})
    """
    db.execute(query, safe_ids)
    db.commit()

    flash("Selected users restored successfully.", "success")
    return redirect(url_for("all_users"))


@app.route("/superadmin/delete-all-users-soft", methods=["POST"])
@login_required
@role_required("superadmin")
def delete_all_users_soft():
    db = get_db()

    db.execute("""
        UPDATE users
        SET is_deleted = 1, deleted_at = CURRENT_TIMESTAMP
        WHERE role = 'user' AND is_deleted = 0
    """)
    db.commit()

    flash("All normal users soft deleted successfully.", "success")
    return redirect(url_for("all_users"))


@app.route("/superadmin/delete-all-users-hard", methods=["POST"])
@login_required
@role_required("superadmin")
def delete_all_users_hard():
    db = get_db()

    db.execute("""
        DELETE FROM users
        WHERE role = 'user'
    """)
    db.commit()

    flash("All normal users hard deleted permanently.", "success")
    return redirect(url_for("all_users"))


# ----------------------------
# Logout
# ----------------------------
@app.route("/logout")
@login_required
def logout():
    session.clear()
    flash("You have been logged out successfully.", "info")
    return redirect(url_for("login"))


# ----------------------------
# Run app
# ----------------------------
if __name__ == "__main__":
    init_db()
    add_missing_user_columns()
    app.run(debug=True)