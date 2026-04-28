from flask import Flask, render_template, request, redirect, session
import sqlite3

app = Flask(__name__)
app.secret_key = "secret123"

DB_NAME = "cafe.db"

def get_db():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn


# =====================
# ログイン
# =====================
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        conn = get_db()
        user = conn.execute("""
            SELECT * FROM users
            WHERE username = ? AND password = ?
        """, (username, password)).fetchone()
        conn.close()

        if user:
            session["user"] = username
            return redirect("/")
        else:
            return "ログイン失敗"

    return render_template("login.html")


# =====================
# ログアウト
# =====================
@app.route("/logout")
def logout():
    session.pop("user", None)
    return redirect("/login")


# =====================
# ログインチェック
# =====================
def login_required():
    if "user" not in session:
        return redirect("/login")


# =====================
# メイン画面
# =====================
@app.route("/")
def index():
    if "user" not in session:
        return redirect("/login")

    conn = get_db()
    products = conn.execute("SELECT * FROM products").fetchall()
    logs = conn.execute("""
        SELECT stock_logs.*, products.name
        FROM stock_logs
        JOIN products ON stock_logs.product_id = products.id
        ORDER BY id DESC
    """).fetchall()
    conn.close()

    return render_template("index.html", products=products, logs=logs)


# =====================
# 商品追加
# =====================
@app.route("/add", methods=["POST"])
def add_product():
    if "user" not in session:
        return redirect("/login")

    name = request.form["name"]
    unit_id = request.form["unit_id"]

    conn = get_db()
    conn.execute("INSERT INTO products (name, unit_id, stock) VALUES (?, ?, 0)", (name, unit_id))
    conn.commit()
    conn.close()

    return redirect("/")


# =====================
# 入庫
# =====================
@app.route("/in/<int:product_id>", methods=["POST"])
def stock_in(product_id):
    if "user" not in session:
        return redirect("/login")

    quantity = int(request.form["quantity"])

    conn = get_db()
    conn.execute("UPDATE products SET stock = stock + ? WHERE id = ?", (quantity, product_id))
    conn.execute("INSERT INTO stock_logs (product_id, status_id, quantity) VALUES (?, 1, ?)", (product_id, quantity))
    conn.commit()
    conn.close()

    return redirect("/")


# =====================
# 出庫
# =====================
@app.route("/out/<int:product_id>", methods=["POST"])
def stock_out(product_id):
    if "user" not in session:
        return redirect("/login")

    quantity = int(request.form["quantity"])

    conn = get_db()
    conn.execute("UPDATE products SET stock = stock - ? WHERE id = ?", (quantity, product_id))
    conn.execute("INSERT INTO stock_logs (product_id, status_id, quantity) VALUES (?, 2, ?)", (product_id, quantity))
    conn.commit()
    conn.close()

    return redirect("/")


# =====================
# 起動
# =====================
if __name__ == "__main__":
    app.run(debug=True, port=5001)