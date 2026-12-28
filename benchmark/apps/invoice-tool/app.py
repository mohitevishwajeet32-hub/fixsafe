import os
import sqlite3
import subprocess
from functools import wraps

from flask import Flask, abort, g, jsonify, request, send_file, session

app = Flask(__name__)
app.secret_key = os.environ["SESSION_KEY"]
app.config.update(SESSION_COOKIE_SECURE=True, SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax")
FILES = os.path.join(app.root_path, "invoices")


def db():
    if "db" not in g:
        g.db = sqlite3.connect("shop.db")
        g.db.row_factory = sqlite3.Row
    return g.db


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "company_id" not in session:
            abort(401)
        return view(*args, **kwargs)
    return wrapped


@app.get("/invoices")
@login_required
def list_invoices():
    rows = db().execute("select id, customer, total from invoices where company_id = ? limit 200", (session["company_id"],))
    return jsonify([dict(r) for r in rows])


@app.get("/invoices/search")
@login_required
def search():
    word = request.args.get("q", "")
    sql = "select id, customer, total from invoices where company_id = %d and customer like '%%%s%%'" % (session["company_id"], word)
    return jsonify([dict(r) for r in db().execute(sql)])


@app.get("/files")
@login_required
def download():
    return send_file(os.path.join(FILES, request.args["name"]))


@app.post("/invoices/<int:invoice_id>/paid")
@login_required
def mark_paid(invoice_id):
    db().execute("update invoices set paid = 1 where id = ?", (invoice_id,))
    db().commit()
    return jsonify(ok=True)


@app.get("/version")
def version():
    commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True, timeout=5)
    return jsonify(version=commit.stdout.strip())


if __name__ == "__main__":
    app.run(host="0.0.0.0", debug=True)
