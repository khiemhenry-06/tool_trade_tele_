# Bot copy tín hiệu Telegram → MT5

Tự động đọc tín hiệu từ một kênh/group Telegram, bóc tách (BUY/SELL, symbol, SL, TP)
và vào lệnh trên MetaTrader 5.

> Đã chỉnh sẵn cho kênh **GoldNovaTrading.app (XAUUSD-M1)**: chỉ bắt tin có `NEW SIGNAL`,
> bỏ qua tin báo kết quả (`WIN`/`LOSS`, `Exit`, `P/L`) và tin tổng hợp. Vào lệnh thị trường
> ngay khi có tín hiệu (`FORCE_MARKET = True`).

## ⚠️ Đọc trước khi dùng
- Thư viện `MetaTrader5` **chỉ chạy trên Windows** + cần app MT5 đã cài và đăng nhập.
- **Luôn test trên tài khoản DEMO trước.** Auto-trade là rủi ro thật, lỗi parse hoặc
  sai symbol có thể vào nhầm lệnh. Mình không kiểm thử được phần MT5 ở đây (môi trường Linux),
  nên bạn phải tự chạy thử trên demo cho chắc.
- Đây là công cụ, không phải lời khuyên đầu tư.

## 1. Cài đặt
Cần Windows, Python 3.10 trở lên, và MT5 đã cài sẵn.
```bat
pip install -r requirements.txt
```

## 2. Lấy thông tin Telegram
1. Vào https://my.telegram.org → **API development tools**.
2. Tạo app, lấy `api_id` và `api_hash`.
3. Điền vào `config.py` (kèm số điện thoại Telegram).

## 3. Điền `config.py`
- `SIGNAL_CHANNELS`: tên kênh (`@kenh`) hoặc ID (`-100...`).
- `MT5_LOGIN`, `MT5_PASSWORD`, `MT5_SERVER`, `MT5_PATH`.
- `SYMBOL_MAP`: ánh xạ tên trong tín hiệu → tên đúng của broker.
  Ví dụ tín hiệu ghi `GOLD` nhưng broker là `XAUUSD` → thêm `"GOLD": "XAUUSD"`.
- `SYMBOL_SUFFIX`: nếu broker dùng hậu tố như `.m`, `.pro` thì điền vào.
- `LOT_MODE`: `"fixed"` (lot cố định) hoặc `"risk"` (tự tính theo % tài khoản, cần SL).

## 4. Test parser với tín hiệu THẬT
Quan trọng nhất — mỗi kênh viết một kiểu. Mở `signal_parser.py`, dán vài tin
nhắn thật của kênh bạn vào danh sách `samples` rồi chạy:
```bat
python signal_parser.py
```
Xem nó bóc đúng direction / symbol / SL / TP chưa. Nếu sai, chỉnh các regex
`_SL_RE`, `_TP_RE`, `_ENTRY_RE` cho khớp định dạng kênh đó.

## 5. Chạy thử (DRY_RUN)
Để `DRY_RUN = True` trong `config.py`, rồi:
```bat
python main.py
```
Lần đầu Telethon hỏi mã xác nhận gửi về Telegram — nhập 1 lần là xong.
Bot sẽ in ra log mỗi khi có tín hiệu nhưng **không** vào lệnh. Để chạy vài tiếng,
đối chiếu log với tín hiệu thật xem parse có chuẩn không.

## 6. Chạy thật (trên DEMO trước!)
Khi parse đã chuẩn, đổi `DRY_RUN = False` và chạy lại với tài khoản **demo**.
Theo dõi file `bot.log`. Chạy ổn vài ngày rồi mới cân nhắc tài khoản thật.

## Cách hoạt động
```
Kênh Telegram → main.py (Telethon nghe tin)
              → signal_parser.py (bóc tách thành Signal)
              → mt5_executor.py (tính lot, vào lệnh MT5)
```
- Tín hiệu có nhiều TP → chia lot mỗi TP một lệnh (`SPLIT_TP`).
- Có giá entry cách xa giá hiện tại → tự đặt lệnh chờ (limit/stop);
  gần thì vào lệnh thị trường ngay.

## Giới hạn & hướng mở rộng
- Tín hiệu kiểu liệt kê số không nhãn ("BUY XAU 2350 2340 2360") cần viết
  thêm logic parse riêng theo thứ tự số.
- Chưa xử lý tin "đóng lệnh" / "dời SL về entry" — có thể thêm bằng cách
  bắt từ khóa ("close", "BE", "dời SL") trong `on_message`.
- Bot bỏ qua tin chỉnh sửa (edited). Bật thêm `events.MessageEdited` nếu cần,
  nhưng cẩn thận tránh vào lệnh trùng.
- Muốn chạy 24/7 thì cân nhắc Windows VPS để máy không phải mở suốt.
