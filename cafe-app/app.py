from flask import Flask, render_template, request, redirect, session
import sqlite3
from datetime import datetime

app = Flask(__name__)
app.secret_key = "secret_key_123"

# 複数スタッフOK
USERS = {
    "staff1": "1234",
    "staff2": "5678"
}


def get_db():
    conn = sqlite3.connect("stock.db")
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()

    conn.execute("""
    CREATE TABLE IF NOT EXISTS items (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        stock INTEGER,
        unit TEXT
    )
    """)

    conn.execute("""
    CREATE TABLE IF NOT EXISTS histories (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        item_id INTEGER,
        item_name TEXT,
        action TEXT,
        amount INTEGER,
        staff TEXT,
        created_at TEXT
    )
    """)

    conn.commit()
    conn.close()


init_db()


def is_logged_in():
    return session.get("login")


@app.route("/login", methods=["GET", "POST"])
def login():
    error = ""

    if request.method == "POST":
        user = request.form.get("username")
        pw = request.form.get("password")

        if user in USERS and USERS[user] == pw:
            session["login"] = True
            session["user"] = user
            return redirect("/")
        else:
            error = "ログイン失敗"

    return render_template("login.html", error=error)


@app.route("/logout")
def logout():
    session.clear()
    return redirect("/login")


@app.route("/")
def index():
    if not is_logged_in():
        return redirect("/login")

    conn = get_db()

    items = conn.execute("SELECT * FROM items").fetchall()
    histories = conn.execute("SELECT * FROM histories ORDER BY id DESC").fetchall()

    conn.close()

    return render_template("index.html",
                           items=items,
                           histories=histories)


@app.route("/add", methods=["POST"])
def add():
    name = request.form.get("name")
    unit = request.form.get("unit")

    conn = get_db()
    conn.execute("INSERT INTO items (name, stock, unit) VALUES (?, ?, ?)",
                 (name, 0, unit))
    conn.commit()
    conn.close()

    return redirect("/")


@app.route("/stock/<int:item_id>", methods=["POST"])
def stock(item_id):
    action = request.form.get("action")
    amount = int(request.form.get("amount"))
    staff = session.get("user")

    conn = get_db()
    item = conn.execute("SELECT * FROM items WHERE id=?", (item_id,)).fetchone()

    if action == "入庫":
        conn.execute("UPDATE items SET stock = stock + ? WHERE id=?",
                     (amount, item_id))
    else:
        if item["stock"] >= amount:
            conn.execute("UPDATE items SET stock = stock - ? WHERE id=?",
                         (amount, item_id))

    conn.execute("""
    INSERT INTO histories (item_id, item_name, action, amount, staff, created_at)
    VALUES (?, ?, ?, ?, ?, ?)
    """, (item_id, item["name"], action, amount, staff,
          datetime.now().strftime("%Y-%m-%d %H:%M:%S")))

    conn.commit()
    conn.close()

    return redirect("/")


@app.route("/delete/<int:item_id>", methods=["POST"])
def delete(item_id):
    conn = get_db()
    conn.execute("DELETE FROM histories WHERE item_id=?", (item_id,))
    conn.execute("DELETE FROM items WHERE id=?", (item_id,))
    conn.commit()
    conn.close()

    return redirect("/")


if __name__ == "__main__":
    app.run()