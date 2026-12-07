#!/usr/bin/env python3
"""
Простая веб-версия калькулятора с кодированием Чёрча.
Flask + HTML/CSS (светлая/тёмная тема).
"""

from __future__ import annotations
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from flask import Flask, render_template, request, jsonify, Response
from core.calculator import ChurchCalculator
from db.database import get_db

WEB_DIR = Path(__file__).resolve().parent
app = Flask(
    __name__,
    template_folder=str(WEB_DIR / "templates"),
    static_folder=str(WEB_DIR / "static"),
)
calc = ChurchCalculator()
db = get_db()


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/calculate", methods=["POST"])
def api_calculate():
    data = request.get_json(force=True) or {}
    try:
        a = int(data.get("a", 0))
        op = str(data.get("op", "+")).strip()
        b_raw = data.get("b")
        b = int(b_raw) if b_raw is not None and str(b_raw).strip() != "" else None

        record = calc.calculate(a, op, b, source="web")
        db.save_record(record)

        return jsonify({
            "ok": True,
            "expression": record.expression,
            "result": record.result,
            "remainder": record.remainder,
            "church": record.church_repr_result,
            "duration_ms": record.duration_ms,
        })
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 400


@app.route("/api/info/<int:n>")
def api_info(n: int):
    try:
        info = calc.get_info(n)
        return jsonify({"ok": True, **info})
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 400


@app.route("/api/history")
def api_history():
    limit = request.args.get("limit", 30, type=int)
    records = db.get_history(limit=limit)
    return jsonify({
        "ok": True,
        "items": [
            {
                "expression": r.expression,
                "result": r.result,
                "church": r.church_repr_result,
                "duration_ms": r.duration_ms,
                "source": r.source,
                "timestamp": r.timestamp.isoformat() if r.timestamp else None,
            }
            for r in records
        ],
    })


@app.route("/api/history/clear", methods=["POST"])
def api_clear_history():
    db.clear_history()
    return jsonify({"ok": True})


@app.route("/api/history/export.csv")
def api_export_csv():
    import csv
    import io

    records = db.get_history(limit=10000)
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow([
        "expression", "operand1", "operator", "operand2",
        "result", "remainder", "church_repr", "duration_ms",
        "source", "timestamp",
    ])
    for r in records:
        w.writerow([
            r.expression,
            r.operand1,
            r.operator,
            r.operand2 if r.operand2 is not None else "",
            r.result,
            r.remainder if getattr(r, "remainder", None) is not None else "",
            r.church_repr_result,
            r.duration_ms,
            r.source,
            r.timestamp.isoformat() if r.timestamp else "",
        ])
    data = buf.getvalue()
    return Response(
        data,
        mimetype="text/csv; charset=utf-8",
        headers={
            "Content-Disposition": "attachment; filename=church_history.csv",
        },
    )


def main():
    import argparse
    import signal
    import sys

    parser = argparse.ArgumentParser(description="Church Calculator Web")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=5000)
    parser.add_argument("--debug", action="store_true")
    args = parser.parse_args()

    # Чтобы Ctrl+C сразу завершал процесс (reloader и потоки иначе «зависают»)
    signal.signal(signal.SIGINT, signal.SIG_DFL)
    if hasattr(signal, "SIGTERM"):
        signal.signal(signal.SIGTERM, signal.SIG_DFL)

    print(f"Church Calculator Web → http://{args.host}:{args.port}")
    print("Остановка: Ctrl+C")
    try:
        app.run(
            host=args.host,
            port=args.port,
            debug=args.debug,
            use_reloader=False,
            threaded=True,
        )
    except KeyboardInterrupt:
        print("\nОстановка сервера...")
        sys.exit(0)


if __name__ == "__main__":
    main()
