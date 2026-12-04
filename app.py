import os
import time

import pymysql
from flask import Flask, redirect, render_template, request

app = Flask(__name__)

# DB settings come from environment variables (so the same code works
# on EC2, in Docker, and with Amazon RDS)
DB_HOST = os.environ.get("DB_HOST", "localhost")
DB_USER = os.environ.get("DB_USER", "appuser")
DB_PASSWORD = os.environ.get("DB_PASSWORD", "apppass123")
DB_NAME = os.environ.get("DB_NAME", "appdb")


def get_connection():
    # retry: the database may need a few seconds to start
    for _ in range(30):
        try:
            return pymysql.connect(
                host=DB_HOST, user=DB_USER, password=DB_PASSWORD,
                database=DB_NAME, cursorclass=pymysql.cursors.DictCursor,
                autocommit=True,
            )
        except pymysql.MySQLError as err:
            print("Waiting for database...", err, flush=True)
            time.sleep(3)
    raise RuntimeError("Could not connect to the database")


def init_db():
    conn = get_connection()
    with conn.cursor() as cur:
        cur.execute(
            "CREATE TABLE IF NOT EXISTS notes ("
            "id INT AUTO_INCREMENT PRIMARY KEY, "
            "content VARCHAR(255) NOT NULL, "
            "created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)"
        )
    conn.close()


@app.route("/")
def index():
    conn = get_connection()
    with conn.cursor() as cur:
        cur.execute("SELECT * FROM notes ORDER BY id DESC")
        notes = cur.fetchall()
    conn.close()
    return render_template("index.html", notes=notes, db_host=DB_HOST)


@app.route("/add", methods=["POST"])
def add():
    content = request.form.get("content", "").strip()
    if content:
        conn = get_connection()
        with conn.cursor() as cur:
            cur.execute("INSERT INTO notes (content) VALUES (%s)", (content,))
        conn.close()
    return redirect("/")


if __name__ == "__main__":
    init_db()
    app.run(host="0.0.0.0", port=5000)  # 0.0.0.0 = reachable from outside
