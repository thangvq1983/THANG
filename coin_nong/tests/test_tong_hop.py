# -*- coding: utf-8 -*-
from coin_nong import san_khac as SK
from coin_nong import tong_hop as TH


def test_chuan_hoa_khoa():
    assert SK.chuan_hoa("BTC") == "BTC"
    assert SK.chuan_hoa("kPEPE") == "PEPE"
    assert SK.khoa_binance("1000PEPEUSDT") == "PEPE"
    assert SK.chuan_hoa("1MBABYDOGE") == "BABYDOGE"
    assert SK.khoa_binance("KAVAUSDT") == "KAVA"          # chữ K hoa không phải tiền tố
    assert SK.khoa_binance("1INCHUSDT") == "1INCH"


def test_doc_cac_san():
    okx = SK.doc_okx({"data": [{"instId": "BTC-USDT-SWAP", "last": "100", "open24h": "80", "volCcy24h": "2"},
                               {"instId": "BTC-USD-SWAP", "last": "1"}]},
                     {"data": [{"instId": "BTC-USDT-SWAP", "fundingRate": "0.0001"}]},
                     {"data": [{"instId": "BTC-USDT-SWAP", "oiUsd": "5000"}]})
    assert okx == {"BTC": {"gia": 100.0, "pct24": 25.0, "vol24": 200.0, "funding": 0.0001, "oi": 5000.0}}
    by = SK.doc_bybit({"result": {"list": [{"symbol": "ETHUSDT", "lastPrice": "2", "price24hPcnt": "-0.1", "turnover24h": "9",
                                            "fundingRate": "-0.0002", "openInterestValue": "7"}]}})
    assert by["ETH"]["pct24"] == -10.0 and by["ETH"]["oi"] == 7.0
    bg = SK.doc_bitget({"data": [{"symbol": "SOLUSDT", "lastPr": "10", "change24h": "0.05", "usdtVolume": "3",
                                  "fundingRate": "0.0003", "holdingAmount": "4", "markPrice": "10"}]})
    assert bg["SOL"]["oi"] == 40.0 and abs(bg["SOL"]["pct24"] - 5) < 1e-9
    gt = SK.doc_gate([{"contract": "XRP_USDT", "last": "1", "change_percentage": "2", "volume_24h_quote": "5",
                       "funding_rate": "0.0001", "total_size": "100", "quanto_multiplier": "10", "mark_price": "1"}])
    assert gt["XRP"]["oi"] == 1000.0
    hl = SK.doc_hyperliquid([{"universe": [{"name": "kPEPE"}, {"name": "OLD", "isDelisted": True}]},
                             [{"markPx": "2", "prevDayPx": "1", "funding": "0.00001", "openInterest": "3", "dayNtlVlm": "6"}, {}]])
    assert list(hl) == ["PEPE"] and abs(hl["PEPE"]["funding"] - 0.00008) < 1e-12 and hl["PEPE"]["oi"] == 6.0


def test_tong_hop_coin_va_thi_truong():
    san = {"OKX": {"BTC": {"funding": 0.0002, "oi": 100.0, "vol24": 5.0}}, "Gate": {"BTC": {"funding": -0.0001, "oi": 300.0, "vol24": None}}}
    t = SK.tong_hop_coin("BTC", san, {"funding": 0.0001, "oi": None, "vol24": 10.0})
    assert t["so_san"] == 3 and t["funding_duong"] == 2 and t["funding_am"] == 1
    assert abs(t["funding_tb"] - (0.0002 * 100 - 0.0001 * 300) / 400) < 1e-15
    assert t["oi_tong"] == 400.0 and t["vol_tong"] == 15.0
    rows = [{"sym": "BTCUSDT", "pct24": 1, "xe20": 0.1, "funding": 0.0001, "r7": 0.05, "gia": 1},
            {"sym": "ETHUSDT", "pct24": -1, "xe20": -0.1, "funding": 0.0003}]
    tq = SK.thi_truong_chung(rows, san)
    assert tq["ty_le_tang24"] == 0.5 and tq["ty_le_tren_ema20d"] == 0.5 and tq["btc"]["r7"] == 0.05
    assert tq["oi_san"] == {"OKX": 100.0, "Gate": 300.0}


def test_oi_doi_theo_lich_su():
    s = SK.SanKhac()
    s.trang_thai = {"OKX": "1 coin", "Gate": "1 coin"}
    s.data = {"OKX": {"BTC": {"oi": 100.0}}, "Gate": {"BTC": {"oi": 100.0}}}
    s._ghi_lich_su(0)
    s.data = {"OKX": {"BTC": {"oi": 150.0}}}                 # Gate lỗi ở lần sau → chỉ so sàn có ở cả hai lần
    s.trang_thai = {"OKX": "1 coin", "Gate": "lỗi: X"}
    s._ghi_lich_su(4 * 3600)
    assert abs(s.oi_doi("BTC", 4, 4 * 3600) - 0.5) < 1e-12
    assert s.oi_doi("BTC", 24, 4 * 3600) is None


def _k(n, gia=lambda i: 100 + i):
    return [{"t": i * 3_600_000, "o": gia(i), "h": gia(i) * 1.01, "l": gia(i) * 0.99, "c": gia(i), "qv": 1e6, "tb": 6e5} for i in range(n)]


def test_chi_so_va_phieu():
    c = TH.chi_so(_k(800))
    assert c["r7"] > 0 and c["xe20"] > 0 and abs(c["taker"] - 0.6) < 1e-12 and c["pos30"] > 0.9
    assert TH.chi_so(_k(20)) is None
    assert TH.chi_so(_k(100))["xe20"] is None
    mau = {"r7": [0.0, 0.01, 0.02, 0.03, 0.04], "funding": [0.00005, 0.0001, 0.0002, 0.0003, 0.0004], "taker": [0.5] * 5}
    r = dict(c, funding=0.0002, vol24=1e8)
    tq = {"ty_le_tren_ema20d": 0.7, "btc": {"xe20": 0.02, "r7": 0.03}}
    p = TH.phieu(r, mau, tq)
    assert [x["huong"] for x in p["chi_tiet"]] == [1, 1, 0, 1, 1, 1] and p["diem"] == 5 and p["nghieng"] == "LONG"
    assert TH.phan_vi(0.025, [0.0, 0.01, 0.02, 0.03]) == 0.75


def test_quyet_dinh_chi_theo_tin_hieu_da_kiem_chung():
    ph = {"diem": 5, "nghieng": "LONG"}
    assert TH.quyet_dinh({"huong": "SHORT", "muc": "short", "nhan": "SHORT NGAY"}, ph)["lenh"] == "SHORT"
    assert TH.quyet_dinh({"huong": "ĐỨNG NGOÀI", "muc": "cam", "nhan": "KHÔNG VÀO"}, ph)["lenh"] == "KHÔNG VÀO"
    q = TH.quyet_dinh(None, ph)                        # phiếu nghiêng LONG mạnh vẫn KHÔNG thành lệnh
    assert q["lenh"] == "CHỜ" and "chỉ để tham khảo" in q["ly_do"]


def test_hang_giong_pandas():
    import random
    import pandas as pd
    random.seed(4)
    v = [random.choice([0.0001, -0.0002, 0.0003, None]) or random.random() for _ in range(57)]
    s = pd.Series(v).rank(pct=True)
    mau = sorted(v)
    for x, p in zip(v, s):
        assert abs(TH.hang(x, mau) - p) < 1e-12


def test_dau_hieu():
    rows = [{"sym": f"C{i}", "vol24": 30e6, "r24": i / 100, "vsurge": 1 + i / 50, "funding": 0.0001 - i * 1e-6} for i in range(20)]
    rows.append({"sym": "X", "vol24": 30e6, "r24": 0.5, "vsurge": 5.0, "funding": -0.01})
    mau = TH.mau_xep_hang(rows)
    d = TH.dau_hieu(rows[-1], mau)
    assert d["so"] == 3 and d["ma"] == ["tang24", "vol", "fund"]
    assert TH.dau_hieu(rows[0], mau)["so"] == 0
    assert TH.dau_hieu(dict(rows[-1], vol24=1e6), mau) is None
    tk = TH.thong_ke_dau_hieu(3)
    assert tk and tk["sau"]["giam4"] > 0.6
