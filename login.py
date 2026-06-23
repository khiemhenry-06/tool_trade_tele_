"""
Đăng nhập Telegram MỘT LẦN để tạo file phiên (tg_session.session).
Sau khi chạy xong, dashboard và main.py sẽ dùng lại phiên này, không hỏi mã nữa.

    python login.py
"""
from telethon import TelegramClient
import config

with TelegramClient("tg_session", config.TELEGRAM_API_ID, config.TELEGRAM_API_HASH) as client:
    me = client.get_me()
    print("✅ Đăng nhập thành công:", me.username or me.first_name)
    print("   Đã tạo phiên. Giờ bạn có thể chạy 'python app.py' (dashboard) hoặc 'python main.py'.")
