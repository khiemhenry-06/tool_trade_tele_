"""
Lõi chạy bot, dùng chung cho CLI (main.py) và dashboard web (app.py).

Cung cấp:
- LOG_BUFFER / EVENTS : bộ đệm trong RAM để dashboard hiển thị.
- STATE              : trạng thái hiện tại (đang chạy, dry_run, MT5 đã kết nối...).
- start() / stop()   : bật/tắt bot trong một thread riêng.
"""
import asyncio
import logging
import threading
from collections import deque
from datetime import datetime

from telethon import TelegramClient, events

import config
from signal_parser import parse_signal, passes_filter

# ---- bộ đệm cho dashboard ----
LOG_BUFFER = deque(maxlen=600)      # các dòng log gần nhất
EVENTS = deque(maxlen=60)           # các tín hiệu đã nhận diện gần nhất

STATE = {
    "running": False,
    "dry_run": bool(config.DRY_RUN),
    "mt5_connected": False,
    "channels": list(config.SIGNAL_CHANNELS),
    "started_at": None,
}

_thread = None
_loop = None
_client = None
_executor = None                   # module mt5_executor (nạp khi chạy thật)


# ===================== LOGGING =====================
class _BufferHandler(logging.Handler):
    def emit(self, record):
        if record.name == "werkzeug":      # bỏ log HTTP của Flask
            return
        LOG_BUFFER.append({
            "t": datetime.now().strftime("%H:%M:%S"),
            "level": record.levelname,
            "msg": record.getMessage(),
        })


def setup_logging():
    root = logging.getLogger()
    if any(isinstance(h, _BufferHandler) for h in root.handlers):
        return
    root.setLevel(logging.INFO)
    logging.getLogger("werkzeug").setLevel(logging.WARNING)
    fmt = logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s")
    sh = logging.StreamHandler(); sh.setFormatter(fmt)
    fh = logging.FileHandler("bot.log", encoding="utf-8"); fh.setFormatter(fmt)
    root.addHandler(sh)
    root.addHandler(fh)
    root.addHandler(_BufferHandler())


setup_logging()
log = logging.getLogger("bot")


# ===================== XỬ LÝ TIN =====================
def _make_handler():
    async def on_message(event):
        text = event.message.message or ""
        log.info("📩 %s", text.replace("\n", " | ")[:160])

        if not passes_filter(text, config.REQUIRE_KEYWORDS, config.BLOCK_KEYWORDS):
            log.info("   → bỏ qua (tin kết quả/tổng hợp)")
            return

        sig = parse_signal(text, symbol_keys=set(config.SYMBOL_MAP.keys()))
        if not sig:
            log.info("   → không nhận diện được tín hiệu")
            return
        if config.STRICT_SYMBOLS and sig.symbol.upper() not in config.SYMBOL_MAP:
            log.info("   → symbol '%s' ngoài danh sách, bỏ qua", sig.symbol)
            return

        EVENTS.appendleft({
            "t": datetime.now().strftime("%H:%M:%S"),
            "direction": sig.direction,
            "symbol": sig.symbol,
            "entry": sig.entry,
            "sl": sig.sl,
            "tps": sig.tps,
            "mode": "TEST" if STATE["dry_run"] else "LIVE",
        })
        log.info("   → %s %s | entry=%s sl=%s tp=%s",
                 sig.direction, sig.symbol, sig.entry, sig.sl, sig.tps)

        if STATE["dry_run"]:
            log.info("   → [TEST] không gửi lệnh thật")
            return
        try:
            _executor.place(sig)
        except Exception as e:
            log.exception("Lỗi gửi lệnh: %s", e)
    return on_message


def _run():
    global _loop, _client, _executor
    _loop = asyncio.new_event_loop()
    asyncio.set_event_loop(_loop)

    # Kết nối MT5 nếu chạy thật
    if not STATE["dry_run"]:
        try:
            import mt5_executor as _mt5mod
            _executor = _mt5mod
            STATE["mt5_connected"] = _executor.connect()
            if not STATE["mt5_connected"]:
                log.error("Không kết nối được MT5 — dừng bot.")
                STATE["running"] = False
                return
        except Exception as e:
            log.exception("Lỗi nạp/kết nối MT5: %s", e)
            STATE["running"] = False
            return

    _client = TelegramClient("tg_session", config.TELEGRAM_API_ID,
                             config.TELEGRAM_API_HASH, loop=_loop)
    try:
        _loop.run_until_complete(_client.connect())
        if not _loop.run_until_complete(_client.is_user_authorized()):
            log.error("Chưa đăng nhập Telegram. Hãy chạy 'python login.py' một lần rồi thử lại.")
            STATE["running"] = False
            return

        _client.add_event_handler(
            _make_handler(),
            events.NewMessage(chats=config.SIGNAL_CHANNELS),
        )
        STATE["running"] = True
        STATE["channels"] = list(config.SIGNAL_CHANNELS)
        STATE["started_at"] = datetime.now().strftime("%H:%M:%S")
        log.info("👂 Đang nghe kênh: %s (%s)", config.SIGNAL_CHANNELS,
                 "TEST" if STATE["dry_run"] else "LIVE")
        _loop.run_until_complete(_client.run_until_disconnected())
    except Exception as e:
        log.exception("Bot dừng do lỗi: %s", e)
    finally:
        STATE["running"] = False
        log.info("⏹ Bot đã dừng.")


def start(dry_run=None):
    global _thread
    if STATE["running"]:
        return False
    if dry_run is not None:
        STATE["dry_run"] = bool(dry_run)
    LOG_BUFFER.clear()
    _thread = threading.Thread(target=_run, daemon=True)
    _thread.start()
    return True


def stop():
    if _client is not None and _loop is not None:
        try:
            _loop.call_soon_threadsafe(
                lambda: asyncio.ensure_future(_client.disconnect()))
        except Exception:
            pass
    if _executor is not None:
        try:
            _executor.shutdown()
        except Exception:
            pass
    STATE["mt5_connected"] = False
    STATE["running"] = False
    return True


def get_positions():
    """Danh sách vị thế đang mở (nếu đã kết nối MT5)."""
    if _executor is None or not STATE["mt5_connected"]:
        return []
    try:
        return _executor.get_positions()
    except Exception as e:
        log.error("Không lấy được vị thế: %s", e)
        return []
