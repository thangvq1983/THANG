# -*- coding: utf-8 -*-
"""Sàn Binance Futures GIẢ LẬP (chỉ dùng cho test): kiểm tra chữ ký HMAC, quản lý vị thế, lệnh thị trường,
lệnh điều kiện (algo) SL/TP, khớp lệnh, lãi lỗ, phí. Không kết nối mạng thật."""
import hashlib
import hmac
import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qsl, urlparse

API_KEY, API_SECRET = "test-key", "test-secret"
FEE = 0.0004


class Exchange:
    def __init__(self, symbols, price=10.0):
        self.lock = threading.Lock()
        self.prices = {s: price for s in symbols}
        self.symbols = symbols
        self.positions = {}          # sym -> {"amt": float (âm = short), "entry": float}
        self.algos = []              # lệnh điều kiện
        self.orders = {}             # clientOrderId -> order
        self.trades = []             # khớp lệnh
        self.calls = []              # nhật ký gọi API (method, path, symbol)
        self.reject_algo = set()     # symbol bị từ chối đặt lệnh điều kiện
        self.drop_next_order = False  # tạo lệnh rồi "rớt mạng" không trả lời
        self.hide_order_lookup = False  # tra cứu lệnh theo mã luôn báo "không tồn tại" (giả lập sàn chậm cập nhật)
        self.reject_market = set()    # symbol bị từ chối mọi lệnh thị trường
        self.skew_ms = 0             # lệch giờ máy chủ
        self.leverage, self.margin_type = {}, {}
        self.wallet = 1000.0
        self.multi_assets = False
        self.restrictions = {"enableReading": True, "enableFutures": True, "enableWithdrawals": False,
                             "enableInternalTransfer": False, "permitsUniversalTransfer": False, "ipRestrict": True}
        self.next_id = 1

    def nid(self):
        self.next_id += 1
        return self.next_id

    # ---- khớp lệnh
    def fill(self, sym, side, qty, price, reduce_only, oid):
        p = self.positions.get(sym, {"amt": 0.0, "entry": 0.0})
        signed = -qty if side == "SELL" else qty
        realized = 0.0
        if reduce_only:
            if p["amt"] == 0 or (p["amt"] < 0) == (signed < 0):
                return 0.0
            qty = min(qty, abs(p["amt"]))
            signed = -qty if side == "SELL" else qty
        if p["amt"] != 0 and (p["amt"] < 0) != (signed < 0):  # giảm vị thế
            closing = min(abs(signed), abs(p["amt"]))
            realized = (p["entry"] - price) * closing if p["amt"] < 0 else (price - p["entry"]) * closing
            p["amt"] += closing if p["amt"] < 0 else -closing
        else:
            new_amt = p["amt"] + signed
            p["entry"] = (p["entry"] * abs(p["amt"]) + price * abs(signed)) / abs(new_amt)
            p["amt"] = new_amt
        commission = qty * price * FEE
        self.wallet += realized - commission
        self.trades.append({"symbol": sym, "side": side, "price": str(price), "qty": str(qty), "realizedPnl": str(realized),
                            "commission": str(commission), "orderId": oid, "time": int(time.time() * 1000)})
        if abs(p["amt"]) < 1e-12:
            self.positions.pop(sym, None)
        else:
            self.positions[sym] = p
        return qty

    def move_price(self, sym, px):
        """Giả lập giá chạy tới px: khớp các lệnh điều kiện (SL/TP) bị chạm, như sàn thật (theo giá đánh dấu)."""
        with self.lock:
            self.prices[sym] = px
            for a in self.algos:
                if a["symbol"] != sym or a["algoStatus"] != "NEW":
                    continue
                trg, buy = float(a["triggerPrice"]), a["side"] == "BUY"
                stop = a["orderType"] == "STOP_MARKET"
                hit = (px >= trg if buy else px <= trg) if stop else (px <= trg if buy else px >= trg)
                if hit:
                    a["algoStatus"] = "FINISHED"
                    self.fill(sym, a["side"], float(a["quantity"]), trg, True, self.nid())

    def trigger_stop(self, sym):
        """Giả lập giá chạm stop-loss của sym."""
        with self.lock:
            for a in self.algos:
                if a["symbol"] == sym and a["algoStatus"] == "NEW" and a["orderType"] == "STOP_MARKET":
                    px = float(a["triggerPrice"])
                    self.prices[sym] = px
                    self.fill(sym, a["side"], float(a["quantity"]), px, True, self.nid())
                    a["algoStatus"] = "FINISHED"
            for a in self.algos:
                if a["symbol"] == sym and a["algoStatus"] == "NEW":
                    a["algoStatus"] = "CANCELED"


def make_handler(ex):
    class H(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def send(self, obj, code=200):
            b = json.dumps(obj).encode()
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(b)))
            self.end_headers()
            self.wfile.write(b)

        def err(self, code, msg, status=400):
            self.send({"code": code, "msg": msg}, status)

        def handle_any(self, method):
            u = urlparse(self.path)
            raw_q = u.query
            q = dict(parse_qsl(raw_q))
            path = u.path
            now = int(time.time() * 1000) + ex.skew_ms
            ex.calls.append((method, path, q.get("symbol")))
            public = path in ("/fapi/v1/time", "/fapi/v1/exchangeInfo", "/fapi/v1/premiumIndex", "/fapi/v1/klines",
                              "/fapi/v1/depth")
            if not public:
                if self.headers.get("X-MBX-APIKEY") != API_KEY:
                    return self.err(-2015, "Invalid API-key", 401)
                body, _, sig = raw_q.rpartition("&signature=")
                good = hmac.new(API_SECRET.encode(), body.encode(), hashlib.sha256).hexdigest()
                if sig != good:
                    return self.err(-1022, "Signature for this request is not valid.")
                if abs(int(q["timestamp"]) - now) > int(q.get("recvWindow", 5000)):
                    return self.err(-1021, "Timestamp for this request is outside of the recvWindow.")
            with ex.lock:
                return self.route(method, path, q, now)

        def route(self, method, path, q, now):
            sym = q.get("symbol")
            if path == "/fapi/v1/time":
                return self.send({"serverTime": now})
            if path == "/fapi/v1/exchangeInfo":
                return self.send({"rateLimits": [], "symbols": [{
                    "symbol": s, "contractType": "PERPETUAL", "quoteAsset": "USDT", "status": "TRADING",
                    "filters": [{"filterType": "PRICE_FILTER", "tickSize": "0.001", "minPrice": "0.001", "maxPrice": "100000"},
                                {"filterType": "LOT_SIZE", "stepSize": "0.1", "minQty": "0.1", "maxQty": "100000"},
                                {"filterType": "MARKET_LOT_SIZE", "stepSize": "0.1", "minQty": "0.1", "maxQty": "100000"},
                                {"filterType": "MIN_NOTIONAL", "notional": "5"}]} for s in ex.symbols]})
            if path == "/fapi/v1/premiumIndex":
                return self.send({"symbol": sym, "markPrice": str(ex.prices[sym])})
            if path == "/fapi/v1/klines":
                p, lim = ex.prices[sym], int(q.get("limit", 100))
                t0 = (now // 3600000) * 3600000 - (lim - 1) * 3600000
                if q.get("interval") == "1m":
                    t0 = (now // 60000) * 60000 - (lim - 1) * 60000
                step = 60000 if q.get("interval") == "1m" else 3600000
                return self.send([[t0 + i * step, str(p), str(p * 1.01), str(p * 0.99), str(p), "100", t0 + (i + 1) * step - 1,
                                   "1000", 10, "50", "500", "0"] for i in range(lim)])
            if path == "/fapi/v1/depth":
                p = ex.prices[sym]
                return self.send({"bids": [[str(round(p * (1 - 0.0005 * i), 6)), "500"] for i in range(1, 30)],
                                  "asks": [[str(round(p * (1 + 0.0005 * i), 6)), "500"] for i in range(1, 30)]})
            if path == "/fapi/v1/multiAssetsMargin":
                return self.send({"multiAssetsMargin": ex.multi_assets})
            if path == "/sapi/v1/account/apiRestrictions":
                return self.send(ex.restrictions)
            if path == "/fapi/v1/positionSide/dual":
                return self.send({"dualSidePosition": False})
            if path == "/fapi/v3/account":
                un = sum((ex.prices[s] - p["entry"]) * p["amt"] for s, p in ex.positions.items())
                return self.send({"totalWalletBalance": str(ex.wallet), "totalMarginBalance": str(ex.wallet + un),
                                  "totalUnrealizedProfit": str(un), "availableBalance": str(ex.wallet + un)})
            if path == "/fapi/v3/positionRisk":
                return self.send([{"symbol": s, "positionAmt": str(p["amt"]), "entryPrice": str(p["entry"]),
                                   "markPrice": str(ex.prices[s]),
                                   "unRealizedProfit": str((ex.prices[s] - p["entry"]) * p["amt"]),
                                   "positionInitialMargin": str(abs(p["amt"]) * ex.prices[s] / ex.leverage.get(s, 1))}
                                  for s, p in ex.positions.items()])
            if path == "/fapi/v1/marginType" and method == "POST":
                if ex.margin_type.get(sym) == q["marginType"]:
                    return self.err(-4046, "No need to change margin type.")
                ex.margin_type[sym] = q["marginType"]
                return self.send({"code": 200, "msg": "success"})
            if path == "/fapi/v1/leverage" and method == "POST":
                ex.leverage[sym] = int(q["leverage"])
                return self.send({"symbol": sym, "leverage": int(q["leverage"])})
            if path == "/fapi/v1/order" and method == "POST":
                if q["type"] != "MARKET":
                    return self.err(-4120, "Order type not supported for this endpoint. Please use the Algo Order API.")
                cid = q["newClientOrderId"]
                if sym in ex.reject_market:
                    return self.err(-2019, "Margin is insufficient.")
                if cid in ex.orders:
                    return self.err(-4116, "ClientOrderId is duplicated.")
                oid = ex.nid()
                filled = ex.fill(sym, q["side"], float(q["quantity"]), ex.prices[sym], q.get("reduceOnly") == "true", oid)
                o = {"orderId": oid, "clientOrderId": cid, "symbol": sym, "status": "FILLED", "side": q["side"],
                     "executedQty": str(filled), "avgPrice": str(ex.prices[sym]), "type": "MARKET"}
                ex.orders[cid] = o
                if ex.drop_next_order:
                    ex.drop_next_order = False
                    self.close_connection = True
                    raise ConnectionAbortedError("giả lập rớt mạng sau khi sàn đã nhận lệnh")
                return self.send(o)
            if path == "/fapi/v1/order" and method == "GET":
                o = None if ex.hide_order_lookup else ex.orders.get(q.get("origClientOrderId"))
                return self.send(o) if o else self.err(-2013, "Order does not exist.")
            if path == "/fapi/v1/order" and method == "DELETE":
                return self.err(-2011, "Unknown order sent.")
            if path == "/fapi/v1/algoOrder" and method == "POST":
                if sym in ex.reject_algo:
                    return self.err(-4045, "Reach max stop order limit.")
                if q.get("reduceOnly") != "true":
                    return self.err(-1, "test: lệnh điều kiện của bot phải reduce-only")
                a = {"algoId": ex.nid(), "clientAlgoId": q["clientAlgoId"], "symbol": sym, "side": q["side"],
                     "orderType": q["type"], "triggerPrice": q["triggerPrice"], "quantity": q["quantity"],
                     "reduceOnly": True, "algoStatus": "NEW", "algoType": q["algoType"]}
                ex.algos.append(a)
                return self.send(a)
            if path == "/fapi/v1/algoOrder" and method == "GET":
                for a in ex.algos:
                    if a["clientAlgoId"] == q.get("clientAlgoId"):
                        return self.send(a)
                return self.err(-2013, "Order does not exist.")
            if path == "/fapi/v1/algoOrder" and method == "DELETE":
                for a in ex.algos:
                    if a["clientAlgoId"] == q.get("clientAlgoId") or str(a["algoId"]) == q.get("algoId"):
                        a["algoStatus"] = "CANCELED"
                return self.send({"code": 200})
            if path == "/fapi/v1/openAlgoOrders":
                return self.send([a for a in ex.algos if a["algoStatus"] == "NEW" and (not sym or a["symbol"] == sym)])
            if path == "/fapi/v1/openOrders":
                return self.send([])
            if path in ("/fapi/v1/algoOpenOrders", "/fapi/v1/allOpenOrders") and method == "DELETE":
                if path == "/fapi/v1/algoOpenOrders":
                    for a in ex.algos:
                        if a["symbol"] == sym and a["algoStatus"] == "NEW":
                            a["algoStatus"] = "CANCELED"
                return self.send({"code": 200, "msg": "ok"})
            if path == "/fapi/v1/userTrades":
                st = int(q.get("startTime", 0))
                return self.send([t for t in ex.trades if t["symbol"] == sym and t["time"] >= st])
            if path == "/fapi/v1/income":
                return self.send([{"symbol": sym, "incomeType": "FUNDING_FEE", "income": "-0.01"}] if sym else [])
            return self.err(-1, f"không hỗ trợ {method} {path}", 404)

        def do_GET(self):
            self.handle_any("GET")

        def do_POST(self):
            self.handle_any("POST")

        def do_DELETE(self):
            self.handle_any("DELETE")
    return H


def start(symbols):
    ex = Exchange(symbols)
    srv = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(ex))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return ex, srv, f"http://127.0.0.1:{srv.server_address[1]}"
