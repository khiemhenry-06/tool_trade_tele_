"""
Bóc tách tin nhắn tín hiệu dạng chữ thành dữ liệu lệnh.

LƯU Ý QUAN TRỌNG: mỗi kênh tín hiệu viết một kiểu khác nhau. File này xử lý
các kiểu PHỔ BIẾN (có nhãn BUY/SELL, SL, TP...). Bạn NÊN chạy:

    python signal_parser.py

rồi dán vài tin nhắn THẬT của kênh bạn theo dõi để xem parser bóc đúng chưa,
sau đó chỉnh lại các regex bên dưới cho khớp định dạng của kênh đó.
"""
import re
from dataclasses import dataclass, field
from typing import Optional, List


@dataclass
class Signal:
    direction: str                       # "BUY" hoặc "SELL"
    symbol: str
    entry: Optional[float] = None
    sl: Optional[float] = None
    tps: List[float] = field(default_factory=list)
    raw: str = ""


_PRICE = r'(\d+(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?)'

_DIR_RE = re.compile(r'\b(buy|sell|long|short|mua|b[áa]n)\b', re.I)
_ENTRY_RE = re.compile(r'(?:entry|enter|@|gi[áa]|v[àa]o|tại)\s*[:=]?\s*' + _PRICE, re.I)
_SL_RE = re.compile(r'(?:sl|stop\s*loss|s/?l|c[ắa]t\s*l[ỗo])\s*[:=]?\s*' + _PRICE, re.I)
_TP_RE = re.compile(r'(?:tp\d?|take\s*profit|t/?p|ch[ốo]t|m[ụu]c\s*ti[êe]u)\s*[:=]?\s*' + _PRICE, re.I)

# Các từ KHÔNG phải symbol khi dò dự phòng
_STOP = {"NOW", "ENTRY", "ENTER", "SL", "TP", "BUY", "SELL", "LONG", "SHORT",
         "AT", "AND", "THE", "MUA", "BAN", "GIA", "VAO", "NGAY"}


def _to_float(s: str) -> float:
    s = s.strip()
    # dạng phân tách hàng nghìn: 38,500 hoặc 1,234.56
    if re.match(r'^\d{1,3}(,\d{3})+(\.\d+)?$', s):
        s = s.replace(',', '')
    else:
        s = s.replace(',', '.')
    return float(s)


def _first(regex: re.Pattern, text: str) -> Optional[float]:
    m = regex.search(text)
    return _to_float(m.group(1)) if m else None


def _find_symbol(text: str, dir_end: int, symbol_keys) -> Optional[str]:
    up = text.upper()
    # 1) ưu tiên các symbol đã khai báo trong SYMBOL_MAP (khớp dài trước)
    if symbol_keys:
        for k in sorted(symbol_keys, key=len, reverse=True):
            if re.search(r'\b' + re.escape(k) + r'\b', up):
                return k
    # 2) dự phòng: token chữ ngay sau từ chỉ hướng (BUY/SELL...)
    after = text[dir_end:]
    for m in re.finditer(r'\b([A-Za-z]{3,12}\d{0,3})\b', after):
        tok = m.group(1).upper()
        if tok not in _STOP:
            return tok
    return None


def parse_signal(text: str, symbol_keys=None) -> Optional[Signal]:
    """Trả về Signal nếu nhận diện được, ngược lại None."""
    if not text:
        return None

    dm = _DIR_RE.search(text)
    if not dm:
        return None
    d = dm.group(1).lower()
    direction = "BUY" if d in ("buy", "long", "mua") else "SELL"

    symbol = _find_symbol(text, dm.end(), symbol_keys)
    if not symbol:
        return None

    entry = _first(_ENTRY_RE, text)
    sl = _first(_SL_RE, text)
    tps = []
    for m in _TP_RE.finditer(text):
        try:
            tps.append(_to_float(m.group(1)))
        except ValueError:
            pass

    return Signal(direction, symbol, entry, sl, tps, raw=text.strip())


def passes_filter(text: str, require=None, block=None) -> bool:
    """Lọc tin trước khi parse: phải chứa từ trong `require` và không chứa từ trong `block`."""
    up = (text or "").upper()
    if require and not any(k.upper() in up for k in require):
        return False
    if block and any(k.upper() in up for k in block):
        return False
    return True


# ===================== TEST PARSER =====================
if __name__ == "__main__":
    KEYS = {"GOLD", "XAUUSD", "EURUSD", "GBPUSD", "US30", "NAS100"}
    REQUIRE = ["NEW SIGNAL"]
    BLOCK = ["WIN", "LOSS", "Exit", "P/L", "Tổng hợp", "→"]

    # Các tin THẬT từ kênh GoldNovaTrading.app (XAUUSD-M1)
    samples = [
        # 1) Tín hiệu MỚI - SELL  (phải vào lệnh)
        "🚀 GoldNovaTrading.app - NEW SIGNAL\nXAUUSD • M1\n🔴 SELL\n"
        "Entry: 4,159.54\n🎯 TP: 4,157.54\n🛑 SL: 4,165.54\nRR: 1:0.3\n"
        "🕐 Mở lệnh: 09:32:00\n📢 Hành động ngay!",

        # 2) Tín hiệu MỚI - BUY  (phải vào lệnh)
        "🚀 GoldNovaTrading.app - NEW SIGNAL\nXAUUSD • M1\n🟢 BUY\n"
        "Entry: 4,192.43\n🎯 TP: 4,194.43\n🛑 SL: 4,186.43\nRR: 1:0.3\n"
        "🕐 Mở lệnh: 07:58:00\n📢 Hành động ngay!",

        # 3) Tin KẾT QUẢ - phải BỎ QUA
        "Win :\n🚀 GoldNovaTrading.app\nXAUUSD • M1\n🔴 SELL → ✅ WIN\n"
        "Entry: 4,159.54\nExit: 4,157.54\nP/L: +2$ (+0.05%)\n🕐 09:31:00 → 09:34:00",

        # 4) Tin TỔNG HỢP - phải BỎ QUA
        "📊 GoldNovaTrading.app — Tổng hợp 10 phiên (tín hiệu + kết quả)\n"
        "Phương pháp: UT Bot\n1. 🟢 BUY | XAUUSD • M1\n"
        "Entry 4,192.11 | 05:00:00 → ✅ WIN\nExit 4,194.11 | P/L +2$ (+0.05%)",
    ]

    for s in samples:
        print("-" * 64)
        print("MSG :", s.replace("\n", " | ")[:90], "...")
        if not passes_filter(s, REQUIRE, BLOCK):
            print("=>  [BỎ QUA] không phải tín hiệu mới")
            continue
        sig = parse_signal(s, symbol_keys=KEYS)
        print("=> ", sig)

