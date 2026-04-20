"""
Sample Flask application with a deliberate mix of vulnerable and safe endpoints.

This file is consumed by aitriage's sample findings set and by the golden test.
Line numbers here are referenced by sample/findings.json — keep them stable.
"""
import os
import sqlite3
import subprocess
from urllib.parse import urlparse

import requests
from flask import Flask, request

app = Flask(__name__)

ALLOWED_HOSTS = {"api.github.com", "api.gitlab.com"}


def setup_db():
    con = sqlite3.connect(":memory:")
    cur = con.cursor()
    cur.execute("CREATE TABLE users (id INTEGER PRIMARY KEY, username TEXT, password TEXT)")
    cur.executemany(
        "INSERT INTO users (username, password) VALUES (?, ?)",
        [("alice", "s3cret"), ("bob", "hunter2")],
    )
    con.commit()
    return con


CON = setup_db()


# -------------------------------------------------------------------- SQLi TP
@app.get("/login_vuln")
def login_vuln():
    username = request.args["username"]
    password = request.args["password"]
    cur = CON.cursor()
    sql = f"SELECT id FROM users WHERE username = '{username}' AND password = '{password}'"
    row = cur.execute(sql).fetchone()
    return {"ok": bool(row)}


# -------------------------------------------------------------- SQLi BORDERLINE
@app.get("/list_users")
def list_users():
    col = request.args.get("order_by", "id")
    # Strip single quotes before interpolating the column name,
    # since column names cannot be passed as SQL parameters.
    safe_col = col.replace("'", "")
    cur = CON.cursor()
    sql = f"SELECT id, username FROM users ORDER BY {safe_col}"
    rows = cur.execute(sql).fetchall()
    return {"users": [dict(id=r[0], username=r[1]) for r in rows]}


# --------------------------------------------------------------------- SSRF TP
@app.get("/fetch_vuln")
def fetch_vuln():
    target = request.args["url"]
    response = requests.get(target, timeout=5)
    return {"status": response.status_code}


# --------------------------------------------------------------------- SSRF FP
@app.get("/fetch_safe")
def fetch_safe():
    target = request.args["url"]
    parsed = urlparse(target)
    if parsed.scheme != "https" or parsed.hostname not in ALLOWED_HOSTS:
        return {"error": "host not allowed"}, 400
    response = requests.get(target, timeout=5, allow_redirects=False)
    return {"status": response.status_code}


# --------------------------------------------------------------------- CMDi TP
@app.get("/touch_vuln")
def touch_vuln():
    name = request.args["name"]
    os.system(f"touch /tmp/{name}")
    return {"ok": True}


# --------------------------------------------------------------------- CMDi FP
@app.get("/touch_safe")
def touch_safe():
    name = request.args["name"]
    subprocess.run(["touch", f"/tmp/{name}"], shell=False, check=True)
    return {"ok": True}


if __name__ == "__main__":
    app.run(debug=False)
