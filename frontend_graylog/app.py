from __future__ import annotations

import os
import uuid
from datetime import datetime, timedelta
from functools import wraps
from typing import Any, Dict, List
from urllib.parse import urlparse

from dotenv import load_dotenv
from flask import (
    Flask, abort, flash, jsonify, redirect, render_template, request,
    session, url_for,
)
from werkzeug.security import check_password_hash, generate_password_hash

load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY", "p08-dev-secret-key-a-changer-en-production")
app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    PERMANENT_SESSION_LIFETIME=3600,
)

# Compte de l'application (PAS un compte Graylog).
APP_USERNAME = os.getenv("APP_USERNAME", "admin")
APP_PASSWORD_HASH = generate_password_hash(os.getenv("APP_PASSWORD", "demo1234"))
APP_FULLNAME = os.getenv("APP_USER_FULLNAME", "Administrateur SOC")
APP_ROLE = os.getenv("APP_USER_ROLE", "Administrateur")


# ---------------------------------------------------------------------------
# Demo data (clearly identified as demo when Graylog is not connected)
# ---------------------------------------------------------------------------
def _now_iso(minutes_ago: int = 0) -> str:
    return (datetime.now() - timedelta(minutes=minutes_ago)).strftime("%Y-%m-%d %H:%M:%S")


def _demo_store() -> Dict[str, Any]:
    return {
        "streams": [
            {"id": "01", "title": "All Messages", "description": "All messages", "rules": 0, "status": "Running"},
            {"id": "02", "title": "web-logs", "description": "Web server logs", "rules": 2, "status": "Running"},
            {"id": "03", "title": "system-logs", "description": "System logs", "rules": 1, "status": "Running"},
            {"id": "04", "title": "security", "description": "Security events", "rules": 3, "status": "Running"},
        ],
        "event_definitions": [
            {"id": "ed1", "title": "High Error Rate", "description": "Triggers when error rate exceeds threshold", "status": "Enabled"},
            {"id": "ed2", "title": "Security Threat", "description": "Detects potential security threats", "status": "Enabled"},
        ],
        "notifications": [
            {"id": "n1", "title": "Email Admin", "type": "Email", "status": "Enabled"},
        ],
        "dashboards": [
            {"id": "d1", "title": "System Overview", "description": "System metrics and activity"},
            {"id": "d2", "title": "Security Dashboard", "description": "Security events and alerts"},
            {"id": "d3", "title": "Web Logs", "description": "Web server log analytics"},
        ],
        "inputs": [
            {"id": "i1", "title": "Syslog UDP", "type": "Syslog UDP", "node": "graylog-node-1", "status": "Running", "throughput": "1,245 msg/s"},
            {"id": "i2", "title": "GELF TCP", "type": "GELF TCP", "node": "graylog-node-1", "status": "Running", "throughput": "820 msg/s"},
            {"id": "i3", "title": "Beats", "type": "Beats", "node": "graylog-node-2", "status": "Stopped", "throughput": "0 msg/s"},
            {"id": "i4", "title": "Raw/Plaintext TCP", "type": "Raw/Plaintext TCP", "node": "graylog-node-2", "status": "Running", "throughput": "312 msg/s"},
        ],
        "nodes": [
            {"id": "n1", "node_id": "a1b2c3d4-0001", "node": "graylog-node-1", "status": "Running", "throughput": "2,065 msg/s", "uptime": "14d 3h 22m"},
            {"id": "n2", "node_id": "a1b2c3d4-0002", "node": "graylog-node-2", "status": "Running", "throughput": "312 msg/s", "uptime": "7d 11h 05m"},
        ],
        "outputs": [
            {"id": "o1", "title": "Syslog Export", "type": "Syslog", "destination": "192.168.1.10:514", "status": "Running"},
            {"id": "o2", "title": "Kafka Output", "type": "Kafka", "destination": "kafka-cluster:9092", "status": "Running"},
        ],
    }


def _store() -> Dict[str, Any]:
    if "demo_store" not in session:
        session["demo_store"] = _demo_store()
        session.modified = True
    return session["demo_store"]


def _save_store(store: Dict[str, Any]) -> None:
    session["demo_store"] = store
    session.modified = True


# ---------------------------------------------------------------------------
# Auth helpers (login must remain unchanged)
# ---------------------------------------------------------------------------
def _is_safe_path(path: str) -> bool:
    ref = urlparse(request.host_url)
    test = urlparse(path)
    return test.scheme in ("",) and test.netloc in ("", ref.netloc)


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("user"):
            if request.path.startswith("/api/"):
                return jsonify({"error": "Authentification requise."}), 401
            next_url = request.full_path if request.query_string else request.path
            return redirect(url_for("login", next=next_url))
        return view(*args, **kwargs)
    return wrapped


def _redirect_after_login() -> str:
    next_url = request.form.get("next") or request.args.get("next") or ""
    if next_url and _is_safe_path(next_url):
        return next_url
    return url_for("overview")


def _ctx(**extra: Any) -> Dict[str, Any]:
    ctx = {
        "current_user": session.get("user", {}),
        "demo_mode": True,
    }
    ctx.update(extra)
    return ctx


# ---------------------------------------------------------------------------
# Auth routes - DO NOT TOUCH LOGIN BEHAVIOR
# ---------------------------------------------------------------------------
@app.route("/login", methods=["GET", "POST"])
def login():
    if session.get("user"):
        return redirect(url_for("overview"))

    error = None
    next_url = request.args.get("next", "")
    if request.method == "POST":
        username = (request.form.get("username") or "").strip()
        password = request.form.get("password") or ""
        next_url = request.form.get("next") or next_url
        if not username or not password:
            error = "Veuillez renseigner l'identifiant et le mot de passe."
        elif username == APP_USERNAME and check_password_hash(APP_PASSWORD_HASH, password):
            session.clear()
            session.permanent = True
            session["user"] = {
                "username": username,
                "fullname": APP_FULLNAME,
                "role": APP_ROLE,
            }
            session["demo_store"] = _demo_store()
            flash("Connexion reussie. Bienvenue dans la console Graylog.", "success")
            return redirect(_redirect_after_login())
        else:
            error = "Identifiant ou mot de passe incorrect."

    return render_template("login.html", error=error, next=next_url)


@app.route("/logout")
def logout():
    session.clear()
    flash("Vous avez ete deconnecte.", "info")
    return redirect(url_for("login"))


# ---------------------------------------------------------------------------
# Pages - New Graylog UI
# ---------------------------------------------------------------------------
@app.route("/")
@login_required
def overview():
    return render_template("overview.html", **_ctx(active_page="overview", page_title="Overview"))


@app.route("/search")
@login_required
def search_page():
    return render_template("search.html", **_ctx(active_page="search", page_title="Search"))


@app.route("/streams")
@login_required
def streams_page():
    return render_template("streams.html", **_ctx(active_page="streams", page_title="Streams"))


@app.route("/alerts")
@login_required
def alerts_page():
    return render_template("alerts.html", **_ctx(active_page="alerts", page_title="Alerts"))


@app.route("/dashboards")
@login_required
def dashboards_page():
    return render_template("dashboards.html", **_ctx(active_page="dashboards", page_title="Dashboards"))


@app.route("/system/inputs")
@login_required
def inputs_page():
    return render_template("inputs.html", **_ctx(active_page="inputs", page_title="Inputs"))


@app.route("/system/nodes")
@login_required
def nodes_page():
    return render_template("nodes.html", **_ctx(active_page="nodes", page_title="Nodes"))


@app.route("/system/outputs")
@login_required
def outputs_page():
    return render_template("outputs.html", **_ctx(active_page="outputs", page_title="Outputs"))


# ---------------------------------------------------------------------------
# Demo data APIs
# ---------------------------------------------------------------------------
def _demo_messages() -> List[Dict[str, Any]]:
    base = [
        ("2024-01-15 10:23:45", "web-server-01", "INFO", "GET /api/users 200 45ms"),
        ("2024-01-15 10:23:42", "app-server-02", "WARN", "High memory usage detected: 85%"),
        ("2024-01-15 10:23:40", "db-server-01", "ERROR", "Connection timeout after 30s"),
        ("2024-01-15 10:23:38", "web-server-01", "INFO", "POST /api/login 200 120ms"),
        ("2024-01-15 10:23:35", "security-node", "WARN", "Failed login attempt from 10.0.0.55"),
        ("2024-01-15 10:23:30", "app-server-01", "INFO", "Scheduled job completed successfully"),
        ("2024-01-15 10:23:28", "db-server-01", "ERROR", "Deadlock detected on transactions table"),
        ("2024-01-15 10:23:25", "web-server-02", "INFO", "GET /health 200 5ms"),
    ]
    return [{"timestamp": t, "source": s, "level": l, "message": m} for t, s, l, m in base]


@app.route("/api/overview")
@login_required
def api_overview():
    return jsonify({
        "demo": True,
        "stats": {"total_messages": "2.5K", "warnings": 128, "errors": 37},
        "activity": {
            "labels": ["00:00", "02:00", "04:00", "06:00", "08:00", "10:00", "12:00", "14:00", "16:00", "18:00", "20:00", "22:00"],
            "messages": [140, 90, 110, 70, 160, 220, 180, 260, 200, 310, 240, 170],
            "errors": [5, 2, 8, 3, 12, 6, 15, 9, 18, 7, 11, 4],
        },
        "recent": _demo_messages()[:5],
    })


@app.route("/api/search")
@login_required
def api_search():
    q = (request.args.get("q") or "").strip().lower()
    range_sel = request.args.get("range", "Last 1 hour")
    messages = _demo_messages()
    if q:
        messages = [m for m in messages if q in m["message"].lower() or q in m["source"].lower() or q in m["level"].lower()]
    return jsonify({
        "demo": True,
        "query": q,
        "range": range_sel,
        "total": 2458 if not q else len(messages),
        "histogram": {
            "labels": ["09:30","09:32","09:34","09:36","09:38","09:40","09:42","09:44","09:46","09:48","09:50","09:52","09:54","09:56","09:58","10:00","10:02","10:04","10:06","10:08","10:10","10:12","10:14","10:16","10:18","10:20","10:22","10:24","10:26","10:28"],
            "info":  [18,25,12,30,22,14,28,20,35,16,24,32,15,27,19,33,21,14,29,24,17,31,20,26,13,34,22,18,27,23],
            "warn":  [3,5,2,6,4,2,5,3,7,2,4,6,2,5,3,6,4,2,5,4,3,6,3,5,2,7,4,3,5,4],
            "error": [1,2,0,2,1,0,2,1,3,1,1,2,0,2,1,2,1,0,2,1,1,2,1,2,0,3,1,1,2,1],
        },
        "messages": messages,
    })


@app.route("/api/streams", methods=["GET", "POST"])
@login_required
def api_streams():
    store = _store()
    if request.method == "POST":
        payload = request.get_json(silent=True) or {}
        title = (payload.get("title") or "").strip()
        if not title:
            return jsonify({"error": "Le titre du stream est requis."}), 400
        item = {
            "id": uuid.uuid4().hex[:6],
            "title": title,
            "description": (payload.get("description") or "").strip() or "New stream",
            "rules": int(payload.get("rules") or 0),
            "status": "Running",
        }
        store["streams"].append(item)
        _save_store(store)
        return jsonify({"ok": True, "stream": item, "demo": True})
    return jsonify({"demo": True, "streams": store["streams"]})


@app.route("/api/streams/<sid>", methods=["PUT", "DELETE"])
@login_required
def api_stream_detail(sid):
    store = _store()
    streams = store["streams"]
    item = next((s for s in streams if s["id"] == sid), None)
    if not item:
        return jsonify({"error": "Stream introuvable."}), 404
    if request.method == "DELETE":
        store["streams"] = [s for s in streams if s["id"] != sid]
        _save_store(store)
        return jsonify({"ok": True, "demo": True})
    payload = request.get_json(silent=True) or {}
    if "title" in payload:
        item["title"] = (payload.get("title") or item["title"]).strip()
    if "description" in payload:
        item["description"] = (payload.get("description") or item["description"]).strip()
    if "rules" in payload:
        try: item["rules"] = int(payload.get("rules"))
        except Exception: pass
    if "status" in payload:
        item["status"] = payload.get("status")
    _save_store(store)
    return jsonify({"ok": True, "stream": item, "demo": True})


@app.route("/api/alerts")
@login_required
def api_alerts():
    store = _store()
    return jsonify({"demo": True, "event_definitions": store["event_definitions"], "notifications": store["notifications"]})


@app.route("/api/alerts/definitions", methods=["POST"])
@login_required
def api_alert_def_create():
    store = _store()
    payload = request.get_json(silent=True) or {}
    title = (payload.get("title") or "").strip()
    if not title:
        return jsonify({"error": "Titre requis."}), 400
    item = {"id": uuid.uuid4().hex[:6], "title": title, "description": (payload.get("description") or "").strip(), "status": "Enabled"}
    store["event_definitions"].append(item)
    _save_store(store)
    return jsonify({"ok": True, "item": item, "demo": True})


@app.route("/api/alerts/definitions/<did>", methods=["PUT"])
@login_required
def api_alert_def_update(did):
    store = _store()
    item = next((x for x in store["event_definitions"] if x["id"] == did), None)
    if not item:
        return jsonify({"error": "Introuvable."}), 404
    payload = request.get_json(silent=True) or {}
    item["title"] = (payload.get("title") or item["title"]).strip()
    item["description"] = (payload.get("description") or item["description"]).strip()
    item["status"] = payload.get("status", item["status"])
    _save_store(store)
    return jsonify({"ok": True, "item": item, "demo": True})


@app.route("/api/dashboards", methods=["GET", "POST"])
@login_required
def api_dashboards():
    store = _store()
    if request.method == "POST":
        payload = request.get_json(silent=True) or {}
        title = (payload.get("title") or "").strip()
        if not title:
            return jsonify({"error": "Titre requis."}), 400
        item = {"id": uuid.uuid4().hex[:6], "title": title, "description": (payload.get("description") or "").strip()}
        store["dashboards"].append(item)
        _save_store(store)
        return jsonify({"ok": True, "dashboard": item, "demo": True})
    return jsonify({
        "demo": True,
        "dashboards": store["dashboards"],
        "messages_per_minute": {
            "labels": ["10:00", "10:05", "10:10", "10:15", "10:20", "10:25", "10:30", "10:35", "10:40", "10:45", "10:50", "10:55"],
            "primary": [120, 160, 140, 190, 170, 210, 180, 230, 200, 250, 220, 240],
            "secondary": [80, 110, 95, 130, 120, 150, 135, 170, 155, 180, 165, 175],
        },
        "log_levels": {"labels": ["INFO", "WARN", "ERROR"], "values": [72, 18, 10]},
        "stats": {"total_messages": "2.5K", "sources": 12, "streams": len(store["streams"])},
    })


@app.route("/api/inputs", methods=["GET", "POST"])
@login_required
def api_inputs():
    store = _store()
    if request.method == "POST":
        payload = request.get_json(silent=True) or {}
        title = (payload.get("title") or "").strip()
        input_type = (payload.get("type") or "").strip()
        if not title or not input_type:
            return jsonify({"error": "Titre et type requis."}), 400
        item = {"id": uuid.uuid4().hex[:6], "title": title, "type": input_type, "node": payload.get("node", "graylog-node-1"), "status": "Running", "throughput": "0 msg/s"}
        store["inputs"].append(item)
        _save_store(store)
        return jsonify({"ok": True, "input": item, "demo": True})
    q = (request.args.get("q") or "").strip().lower()
    status = (request.args.get("status") or "").strip().lower()
    items = store["inputs"]
    if q:
        items = [i for i in items if q in i["title"].lower() or q in i["type"].lower() or q in i["node"].lower()]
    if status:
        items = [i for i in items if i["status"].lower() == status]
    return jsonify({"demo": True, "inputs": items, "types": ["Syslog UDP", "Syslog TCP", "GELF UDP", "GELF TCP", "Beats", "Raw/Plaintext TCP", "Raw/Plaintext UDP", "JSON Path from HTTP API"]})


@app.route("/api/inputs/<iid>", methods=["PUT", "DELETE"])
@login_required
def api_input_detail(iid):
    store = _store()
    item = next((x for x in store["inputs"] if x["id"] == iid), None)
    if not item:
        return jsonify({"error": "Input introuvable."}), 404
    if request.method == "DELETE":
        store["inputs"] = [x for x in store["inputs"] if x["id"] != iid]
        _save_store(store)
        return jsonify({"ok": True, "demo": True})
    payload = request.get_json(silent=True) or {}
    for k in ["title", "type", "node", "status"]:
        if k in payload and str(payload[k]).strip():
            item[k] = str(payload[k]).strip()
    _save_store(store)
    return jsonify({"ok": True, "input": item, "demo": True})


@app.route("/api/nodes")
@login_required
def api_nodes():
    store = _store()
    return jsonify({
        "demo": True,
        "nodes": store["nodes"],
        "cluster_health": {"status": "Healthy", "nodes": len(store["nodes"]), "active_inputs": len([i for i in store["inputs"] if i["status"] == "Running"]), "total_throughput": "2,377 msg/s"},
    })


@app.route("/api/outputs", methods=["GET", "POST"])
@login_required
def api_outputs():
    store = _store()
    if request.method == "POST":
        payload = request.get_json(silent=True) or {}
        title = (payload.get("title") or "").strip()
        if not title:
            return jsonify({"error": "Titre requis."}), 400
        item = {"id": uuid.uuid4().hex[:6], "title": title, "type": payload.get("type", "Syslog"), "destination": payload.get("destination", ""), "status": "Running"}
        store["outputs"].append(item)
        _save_store(store)
        return jsonify({"ok": True, "output": item, "demo": True})
    return jsonify({"demo": True, "outputs": store["outputs"]})


@app.route("/api/outputs/<oid>", methods=["PUT", "DELETE"])
@login_required
def api_output_detail(oid):
    store = _store()
    item = next((x for x in store["outputs"] if x["id"] == oid), None)
    if not item:
        return jsonify({"error": "Output introuvable."}), 404
    if request.method == "DELETE":
        store["outputs"] = [x for x in store["outputs"] if x["id"] != oid]
        _save_store(store)
        return jsonify({"ok": True, "demo": True})
    payload = request.get_json(silent=True) or {}
    for k in ["title", "type", "destination", "status"]:
        if k in payload and str(payload[k]).strip():
            item[k] = str(payload[k]).strip()
    _save_store(store)
    return jsonify({"ok": True, "output": item, "demo": True})


# ---------------------------------------------------------------------------
# Errors
# ---------------------------------------------------------------------------
@app.errorhandler(404)
def not_found(_error):
    if request.path.startswith("/api/"):
        return jsonify({"error": "Ressource introuvable."}), 404
    if session.get("user"):
        return render_template("error.html", **_ctx(page_title="Page introuvable", code=404, message="La page demandee n'existe pas ou a ete deplacee.")), 404
    return redirect(url_for("login"))


@app.errorhandler(500)
def server_error(_error):
    if request.path.startswith("/api/"):
        return jsonify({"error": "Erreur interne du serveur."}), 500
    return render_template("error.html", **_ctx(
        page_title="Erreur serveur", code=500,
        message="Une erreur interne est survenue. Verifiez la configuration et les logs Flask."
    )), 500


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
