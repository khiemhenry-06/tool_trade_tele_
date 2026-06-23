"""
Cấu hình cho bot copy tín hiệu Telegram -> MT5.
Điền thông tin của bạn vào các chỗ có dấu <...>.
"""

# ===================== AN TOÀN =====================
# True  = CHỈ đọc & phân tích tín hiệu, ghi log, KHÔNG gửi lệnh thật (chế độ test).
# False = gửi lệnh THẬT vào MT5.
# >>> Luôn chạy DRY_RUN = True trước, xem log parse có đúng không rồi mới đổi.
DRY_RUN = True

# ===================== TELEGRAM =====================
# Lấy api_id và api_hash tại https://my.telegram.org -> "API development tools"
TELEGRAM_API_ID = 1234567
TELEGRAM_API_HASH = "<api_hash_cua_ban>"
TELEGRAM_PHONE = "+84xxxxxxxxx"        # số điện thoại đăng nhập Telegram

# Kênh/group cần "nghe". Có thể là @username, hoặc ID dạng số (-100...).
# Thêm bao nhiêu kênh cũng được.
SIGNAL_CHANNELS = [
    "@ten_kenh_tin_hieu",
    # -1001234567890,
]

# ===================== MT5 =====================
MT5_LOGIN = 12345678                   # số tài khoản MT5
MT5_PASSWORD = "<mat_khau_mt5>"
MT5_SERVER = "<ten_server_broker>"     # ví dụ: Exness-MT5Trial
# Đường dẫn terminal64.exe. Để "" nếu MT5 đã mở sẵn và đăng nhập rồi.
MT5_PATH = r"C:\Program Files\MetaTrader 5\terminal64.exe"

# ===================== QUẢN LÝ LỆNH =====================
# "fixed" = lot cố định | "risk" = tính lot theo % rủi ro tài khoản (cần có SL)
LOT_MODE = "fixed"
FIXED_LOT = 0.01                       # dùng khi LOT_MODE = "fixed"
RISK_PERCENT = 1.0                     # dùng khi LOT_MODE = "risk" (1.0 = 1% balance/lệnh)

# Nếu tín hiệu có nhiều TP (TP1, TP2, TP3): chia nhỏ lot, mỗi TP một lệnh?
SPLIT_TP = True
MAX_TP = 3                             # số TP tối đa sẽ vào lệnh

# Nếu tín hiệu có giá entry cách giá hiện tại xa hơn ngưỡng này -> đặt lệnh chờ
# (limit/stop). Trong ngưỡng -> vào lệnh thị trường ngay. Đơn vị: points.
PENDING_THRESHOLD_POINTS = 50

# Hậu tố ký hiệu của broker, ví dụ ".m", ".pro", "z" (để "" nếu không có)
SYMBOL_SUFFIX = ""

# Ánh xạ tên trong tín hiệu -> tên chuẩn của broker (CHỮ HOA)
SYMBOL_MAP = {
    "GOLD": "XAUUSD",
    "XAUUSD": "XAUUSD",
    "EURUSD": "EURUSD",
    "GBPUSD": "GBPUSD",
    "US30": "US30",
    "NAS100": "NAS100",
    # thêm theo nhu cầu...
}

# Chỉ vào lệnh với các symbol có trong SYMBOL_MAP (an toàn, tránh false-trigger)
STRICT_SYMBOLS = True

# ===================== LỌC TIN NHẮN =====================
# Tin PHẢI chứa ít nhất một trong các từ này mới được coi là tín hiệu MỚI.
# Kênh GoldNovaTrading đánh dấu tín hiệu mới bằng "NEW SIGNAL".
REQUIRE_KEYWORDS = ["NEW SIGNAL"]
# Bỏ qua tin chứa BẤT KỲ từ nào sau đây (tin báo kết quả / tổng hợp, KHÔNG phải lệnh mới).
BLOCK_KEYWORDS = ["WIN", "LOSS", "Exit", "P/L", "Tổng hợp", "→"]

# Luôn vào lệnh THỊ TRƯỜNG ngay, bỏ qua việc đặt lệnh chờ theo giá entry.
# Hợp với kênh scalping M1 "Hành động ngay". Giá entry vẫn dùng để tính lot khi LOT_MODE="risk".
FORCE_MARKET = True

DEVIATION = 20                         # độ trượt giá cho phép (points)
MAGIC = 555000                         # mã nhận diện lệnh do bot tạo

# ===================== (nội bộ) =====================
# Nạp các thay đổi đã lưu từ dashboard web, nếu có. Không sửa tay phần này.
import json as _json, os as _os
_OVERRIDES = _os.path.join(_os.path.dirname(__file__), "overrides.json")
if _os.path.exists(_OVERRIDES):
    try:
        with open(_OVERRIDES, encoding="utf-8") as _f:
            for _k, _v in _json.load(_f).items():
                globals()[_k] = _v
    except Exception as _e:
        print("Không đọc được overrides.json:", _e)
