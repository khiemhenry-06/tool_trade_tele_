"""
Bot copy tín hiệu Telegram -> MT5 (điểm khởi chạy).

Cách chạy:
    python main.py

Lần đầu chạy, Telethon sẽ hỏi mã xác nhận gửi về Telegram của bạn (đăng nhập 1 lần).
"""
import logging

from telethon import TelegramClient, events

import config
from signal_parser import parse_signal, passes_filter

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler("bot.log", encoding="utf-8"),
    ],
)
log = logging.getLogger("main")

# Chỉ import MT5 khi chạy thật (để vẫn test DRY_RUN được trên máy không có MT5)
executor = None
if not config.DRY_RUN:
    import mt5_executor as executor

client = TelegramClient("tg_session", config.TELEGRAM_API_ID, config.TELEGRAM_API_HASH)


@client.on(events.NewMessage(chats=config.SIGNAL_CHANNELS))
async def on_message(event):
    text = event.message.message or ""
    preview = text.replace("\n", " | ")[:200]
    log.info("📩 Tin mới: %s", preview)

    if not passes_filter(text, config.REQUIRE_KEYWORDS, config.BLOCK_KEYWORDS):
        log.info("   → Không phải tín hiệu mới (tin kết quả/tổng hợp), bỏ qua.")
        return

    sig = parse_signal(text, symbol_keys=set(config.SYMBOL_MAP.keys()))
    if not sig:
        log.info("   → Không nhận diện được tín hiệu, bỏ qua.")
        return

    if config.STRICT_SYMBOLS and sig.symbol.upper() not in config.SYMBOL_MAP:
        log.info("   → Symbol '%s' không có trong SYMBOL_MAP, bỏ qua.", sig.symbol)
        return

    log.info("   → Parse: %s %s | entry=%s sl=%s tps=%s",
             sig.direction, sig.symbol, sig.entry, sig.sl, sig.tps)

    if config.DRY_RUN:
        log.info("   → [DRY_RUN] KHÔNG gửi lệnh thật.")
        return

    try:
        executor.place(sig)
    except Exception as e:
        log.exception("Lỗi khi gửi lệnh: %s", e)


def main():
    if config.DRY_RUN:
        log.warning("⚠️  Đang chạy DRY_RUN — chỉ phân tích, KHÔNG vào lệnh thật.")
    else:
        if not executor.connect():
            log.error("Không kết nối được MT5. Thoát.")
            return

    log.info("👂 Bắt đầu lắng nghe kênh: %s", config.SIGNAL_CHANNELS)
    try:
        client.start(phone=config.TELEGRAM_PHONE)
        client.run_until_disconnected()
    finally:
        if not config.DRY_RUN and executor:
            executor.shutdown()


if __name__ == "__main__":
    main()
