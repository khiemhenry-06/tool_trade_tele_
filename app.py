"""
Dashboard web điều khiển bot (chạy trên chính máy Windows có MT5).

    python app.py
Rồi mở trình duyệt: http://127.0.0.1:5000

Lưu ý: chạy 'python login.py' một lần trước để đăng nhập Telegram.
"""
import json
import os

from flask import Flask, jsonify, request, render_template

import config
import bot_core

app = Flask(__name__)
OVERRIDES = os.path.join(os.path.dirname(__file__), "overrides.json")

# (khóa JSON gửi từ web) -> (tên thuộc tính trong config, hàm ép kiểu)
EDITABLE = {
    "DRY_RUN": ("DRY_RUN", bool),
    "LOT_MODE": ("LOT_MODE", str),
    "FIXED_LOT": ("FIXED_LOT", float),
    "RISK_PERCENT": ("RISK_PERCENT", float),
    "SYMBOL_SUFFIX": ("SYMBOL_SUFFIX", str),
    "SPLIT_TP": ("SPLIT_TP", bool),
    "MAX_TP": ("MAX_TP", int),
    "FORCE_MARKET": ("FORCE_MARKET", bool),
    "DEVIATION": ("DEVIATION", int),
    "SIGNAL_CHANNELS": ("SIGNAL_CHANNELS", list),
}


def _current_settings():
    return {k: getattr(config, attr) for k, (attr, _) in EDITABLE.items()}


def _save_overrides():
    data = _current_settings()
    with open(OVERRIDES, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/status")
def status():
    return jsonify({
        "running": bot_core.STATE["running"],
        "dry_run": bot_core.STATE["dry_run"],
        "mt5_connected": bot_core.STATE["mt5_connected"],
        "channels": bot_core.STATE["channels"],
        "started_at": bot_core.STATE["started_at"],
        "settings": _current_settings(),
    })


@app.route("/api/feed")
def feed():
    return jsonify({
        "logs": list(bot_core.LOG_BUFFER)[-200:],
        "events": list(bot_core.EVENTS)[:30],
    })


@app.route("/api/positions")
def positions():
    return jsonify({"positions": bot_core.get_positions()})


@app.route("/api/start", methods=["POST"])
def start():
    body = request.get_json(silent=True) or {}
    dry = bool(body.get("dry_run", config.DRY_RUN))
    ok = bot_core.start(dry_run=dry)
    return jsonify({"ok": ok, "running": bot_core.STATE["running"]})


@app.route("/api/stop", methods=["POST"])
def stop():
    bot_core.stop()
    return jsonify({"ok": True, "running": bot_core.STATE["running"]})


@app.route("/api/settings", methods=["POST"])
def save_settings():
    if bot_core.STATE["running"]:
        return jsonify({"ok": False, "error": "Hãy TẮT bot trước khi đổi cài đặt."}), 400
    body = request.get_json(silent=True) or {}
    applied = {}
    for key, (attr, cast) in EDITABLE.items():
        if key not in body:
            continue
        val = body[key]
        try:
            if cast is bool:
                val = bool(val)
            elif cast is list:
                if isinstance(val, str):
                    val = [s.strip() for s in val.split(",") if s.strip()]
            else:
                val = cast(val)
        except (ValueError, TypeError):
            continue
        setattr(config, attr, val)
        applied[key] = val
    bot_core.STATE["dry_run"] = bool(config.DRY_RUN)
    _save_overrides()
    return jsonify({"ok": True, "applied": applied})


if __name__ == "__main__":
    print("Dashboard: http://127.0.0.1:5000")
    app.run(host="127.0.0.1", port=5000, debug=False, use_reloader=False)
