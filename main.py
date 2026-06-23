"""
Chạy bot bằng dòng lệnh (không cần dashboard).
    python main.py
Lần đầu sẽ cần đăng nhập Telegram — hãy chạy 'python login.py' trước cho gọn.
"""
import time
import config
import bot_core


def main():
    if config.DRY_RUN:
        bot_core.log.warning("⚠️  DRY_RUN — chỉ phân tích, KHÔNG vào lệnh thật.")
    bot_core.start(dry_run=config.DRY_RUN)

    # Giữ tiến trình sống cho tới khi Ctrl+C
    try:
        while bot_core.STATE["running"] or True:
            time.sleep(1)
            if not bot_core.STATE["running"] and bot_core._thread and not bot_core._thread.is_alive():
                break
    except KeyboardInterrupt:
        bot_core.log.info("Nhận Ctrl+C, đang dừng...")
        bot_core.stop()


if __name__ == "__main__":
    main()
