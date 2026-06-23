# GoldNova Bridge — Bot copy tín hiệu Telegram → MT5

Tự động đọc tín hiệu từ kênh Telegram, bóc tách (BUY/SELL, Entry, SL, TP) và vào lệnh
trên MetaTrader 5. Có **dashboard web** để bật/tắt, đổi cài đặt và xem log trực tiếp.

> Đã chỉnh sẵn cho kênh **GoldNovaTrading.app (XAUUSD-M1)**: chỉ bắt tin `NEW SIGNAL`,
> bỏ qua tin kết quả (`WIN`/`LOSS`, `Exit`, `P/L`) và tin tổng hợp; vào lệnh thị trường ngay.

## ⚠️ Đọc trước khi dùng
- `MetaTrader5` **chỉ chạy trên Windows** + cần app MT5 đã cài và đăng nhập.
- **Luôn test trên tài khoản DEMO trước.** Lỗi parse hoặc sai symbol có thể vào nhầm lệnh.
- Đây là công cụ, không phải lời khuyên đầu tư.

## Cài đặt (Windows, Python 3.10+)
```bat
pip install -r requirements.txt
```

## Các bước chạy
1. **Điền `config.py`**: api_id/api_hash + số điện thoại Telegram, kênh tín hiệu, tài khoản MT5.
   Quan trọng: nếu broker đặt tên vàng là `XAUUSDm`, `XAUUSD.pro`... thì điền `SYMBOL_SUFFIX`.
2. **Đăng nhập Telegram một lần** (tạo phiên, nhập mã gửi về máy):
   ```bat
   python login.py
   ```
3. **Mở dashboard**:
   ```bat
   python app.py
   ```
   Rồi vào trình duyệt: http://127.0.0.1:5000

## Dùng dashboard
- **Biển báo chế độ** to ở trên: vàng = TEST (không vào lệnh thật), đỏ = LIVE (vào lệnh thật).
- **Công tắc TEST / LIVE** + nút **BẬT BOT / TẮT BOT**. Chuyển LIVE sẽ có hộp xác nhận.
- **Cài đặt rủi ro**: lot, hậu tố symbol, kênh, số TP... Bấm **Lưu** (phải tắt bot mới sửa được).
  Thay đổi được lưu vào `overrides.json` nên giữ nguyên sau khi khởi động lại.
- **Tín hiệu gần đây** + **Nhật ký trực tiếp** cập nhật ~1,5 giây/lần.
- **Vị thế đang mở** hiện ra khi chạy LIVE và đã kết nối MT5.

Khuyên dùng: bật chế độ **TEST** trước, theo dõi vài tiếng xem parse có đúng không, rồi mới
chuyển **LIVE** trên tài khoản demo.

## Không cần giao diện?
Chạy thẳng bằng dòng lệnh (đọc `DRY_RUN` trong `config.py`):
```bat
python main.py
```

## Cấu trúc
```
config.py         cấu hình + secrets (dashboard ghi đè qua overrides.json)
signal_parser.py  bóc tách tin nhắn -> Signal  (chạy riêng để test parser)
mt5_executor.py   kết nối & gửi lệnh MT5
bot_core.py       lõi chạy bot (dùng chung cho web và CLI)
login.py          đăng nhập Telegram 1 lần
app.py            dashboard web (Flask)
main.py           chạy bằng dòng lệnh
templates/index.html   giao diện dashboard
```

## Kiểm tra parser với tin thật
```bat
python signal_parser.py
```
Dán thêm tin thật vào danh sách `samples` để chắc parser bóc đúng định dạng kênh bạn theo dõi.

## Giới hạn
- Tín hiệu kiểu liệt kê số không nhãn cần viết thêm logic parse riêng.
- Chưa xử lý tin "đóng lệnh" / "dời SL"; có thể thêm trong `bot_core.on_message`.
- Dashboard dùng server phát triển của Flask (đủ cho 1 máy cá nhân, không để mở ra internet).
