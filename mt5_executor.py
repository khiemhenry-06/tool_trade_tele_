"""
Kết nối MT5 và gửi lệnh.
LƯU Ý: thư viện MetaTrader5 CHỈ chạy trên Windows và cần terminal MT5 đã cài đặt.
"""
import logging
import MetaTrader5 as mt5

import config
from signal_parser import Signal

log = logging.getLogger("mt5")

# Thử lần lượt các kiểu filling cho tới khi broker chấp nhận
_FILLINGS = [mt5.ORDER_FILLING_IOC, mt5.ORDER_FILLING_FOK, mt5.ORDER_FILLING_RETURN]


def connect() -> bool:
    kwargs = dict(login=config.MT5_LOGIN, password=config.MT5_PASSWORD,
                  server=config.MT5_SERVER)
    ok = mt5.initialize(config.MT5_PATH, **kwargs) if config.MT5_PATH \
        else mt5.initialize(**kwargs)
    if not ok:
        log.error("MT5 initialize thất bại: %s", mt5.last_error())
        return False
    acc = mt5.account_info()
    if acc is None:
        log.error("Không lấy được account_info: %s", mt5.last_error())
        return False
    log.info("Đã kết nối MT5: #%s | %s | balance=%.2f %s",
             acc.login, acc.server, acc.balance, acc.currency)
    return True


def shutdown():
    mt5.shutdown()


def get_positions():
    """Trả về danh sách vị thế đang mở do bot/khác tạo."""
    poss = mt5.positions_get()
    if not poss:
        return []
    out = []
    for p in poss:
        out.append({
            "ticket": p.ticket,
            "symbol": p.symbol,
            "type": "BUY" if p.type == mt5.POSITION_TYPE_BUY else "SELL",
            "volume": p.volume,
            "price_open": p.price_open,
            "sl": p.sl,
            "tp": p.tp,
            "profit": p.profit,
        })
    return out


def _broker_symbol(name: str) -> str:
    name = config.SYMBOL_MAP.get(name.upper(), name.upper())
    return name + config.SYMBOL_SUFFIX


def _round_lot(lot: float, info) -> float:
    step = info.volume_step or 0.01
    lot = round(round(lot / step) * step, 8)
    return max(info.volume_min, min(info.volume_max, lot))


def _calc_lot(info, entry, sl) -> float:
    """Tính khối lượng theo cấu hình (fixed hoặc risk %)."""
    if config.LOT_MODE != "risk" or not sl or not entry:
        return _round_lot(config.FIXED_LOT, info)
    acc = mt5.account_info()
    risk_amount = acc.balance * config.RISK_PERCENT / 100.0
    dist = abs(entry - sl)
    tick_size = info.trade_tick_size or info.point
    tick_value = info.trade_tick_value
    if tick_size <= 0 or tick_value <= 0:
        return _round_lot(config.FIXED_LOT, info)
    loss_per_lot = (dist / tick_size) * tick_value
    if loss_per_lot <= 0:
        return _round_lot(config.FIXED_LOT, info)
    return _round_lot(risk_amount / loss_per_lot, info)


def _order_type_and_price(direction, entry, tick, info):
    """Quyết định lệnh thị trường hay lệnh chờ (limit/stop)."""
    # Kênh scalping "Hành động ngay" -> vào thị trường luôn
    if config.FORCE_MARKET:
        if direction == "BUY":
            return mt5.ORDER_TYPE_BUY, tick.ask, mt5.TRADE_ACTION_DEAL
        return mt5.ORDER_TYPE_SELL, tick.bid, mt5.TRADE_ACTION_DEAL

    threshold = config.PENDING_THRESHOLD_POINTS * info.point
    if direction == "BUY":
        market = tick.ask
        if entry is None or abs(entry - market) <= threshold:
            return mt5.ORDER_TYPE_BUY, market, mt5.TRADE_ACTION_DEAL
        if entry < market:
            return mt5.ORDER_TYPE_BUY_LIMIT, entry, mt5.TRADE_ACTION_PENDING
        return mt5.ORDER_TYPE_BUY_STOP, entry, mt5.TRADE_ACTION_PENDING
    else:
        market = tick.bid
        if entry is None or abs(entry - market) <= threshold:
            return mt5.ORDER_TYPE_SELL, market, mt5.TRADE_ACTION_DEAL
        if entry > market:
            return mt5.ORDER_TYPE_SELL_LIMIT, entry, mt5.TRADE_ACTION_PENDING
        return mt5.ORDER_TYPE_SELL_STOP, entry, mt5.TRADE_ACTION_PENDING


def _send(req):
    """Gửi lệnh, tự thử lại với các kiểu filling khác nếu broker không hỗ trợ."""
    last = None
    for f in _FILLINGS:
        req["type_filling"] = f
        r = mt5.order_send(req)
        last = r
        if r is None:
            continue
        if r.retcode == mt5.TRADE_RETCODE_DONE:
            return r
        if r.retcode != mt5.TRADE_RETCODE_INVALID_FILL:
            return r  # lỗi khác (không phải do filling) -> trả luôn
    return last


def place(signal: Signal):
    symbol = _broker_symbol(signal.symbol)
    info = mt5.symbol_info(symbol)
    if info is None:
        log.error("Không tìm thấy symbol '%s' ở broker (kiểm tra SYMBOL_MAP / SYMBOL_SUFFIX)", symbol)
        return
    if not info.visible:
        mt5.symbol_select(symbol, True)
        info = mt5.symbol_info(symbol)

    tick = mt5.symbol_info_tick(symbol)
    otype, price, action = _order_type_and_price(signal.direction, signal.entry, tick, info)

    # Danh sách TP cần vào
    tps = signal.tps[:config.MAX_TP] if signal.tps else [None]
    if not config.SPLIT_TP and signal.tps:
        tps = [signal.tps[0]]

    total_lot = _calc_lot(info, signal.entry or price, signal.sl)
    vol = _round_lot(total_lot / len(tps), info) if len(tps) > 1 else total_lot
    if vol < info.volume_min:
        vol = info.volume_min

    d = info.digits
    for tp in tps:
        req = {
            "action": action,
            "symbol": symbol,
            "volume": vol,
            "type": otype,
            "price": round(price, d),
            "deviation": config.DEVIATION,
            "magic": config.MAGIC,
            "comment": "tg-signal",
            "type_time": mt5.ORDER_TIME_GTC,
        }
        if signal.sl:
            req["sl"] = round(signal.sl, d)
        if tp:
            req["tp"] = round(tp, d)

        r = _send(req)
        if r is None or r.retcode != mt5.TRADE_RETCODE_DONE:
            log.error("✗ Lệnh lỗi %s %s vol=%s tp=%s -> retcode=%s %s",
                      signal.direction, symbol, vol, tp,
                      getattr(r, "retcode", None),
                      getattr(r, "comment", mt5.last_error()))
        else:
            log.info("✓ %s %s vol=%s @ %.*f sl=%s tp=%s ticket=%s",
                     signal.direction, symbol, vol, d, price, signal.sl, tp, r.order)
