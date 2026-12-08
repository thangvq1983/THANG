# -*- coding: utf-8 -*-
from coin_nong import scalping as SC

M = 60_000


def k1m(n=240, gia=1.0, buoc=0.0, bien=0.01, qv=10_000.0, mua=0.5):
    out = []
    for i in range(n):
        o = gia + buoc * i
        c = o + buoc
        out.append([i * M, str(o), str(max(o, c) * (1 + bien)), str(min(o, c) * (1 - bien)), str(c), "0", i * M + M - 1,
                    str(qv), 10, "0", str(qv * mua), "0"])
    return out


def k1d(dau=1.0, cuoi=1.0):
    return [[d * 86_400_000, str(dau), str(max(dau, cuoi) * 1.05), str(min(dau, cuoi) * 0.95), str(dau if d < 30 else cuoi), "0", 0,
             "1000000", 0, "0", "500000", "0"] for d in range(31)]


def depth(mid=1.0, buoc=0.0001, q=5_000.0, tuong=None):
    bids = [[str(mid - buoc * (i + 1)), str(q)] for i in range(100)]
    asks = [[str(mid + buoc * (i + 1)), str(q)] for i in range(100)]
    if tuong:
        bids[tuong][1] = str(q * 10)
    return {"bids": bids, "asks": asks}


def raw(**kw):
    r = {"sym": "TESTUSDT", "now": 240 * M, "k1m": k1m(), "k1d": k1d(), "depth": depth(),
         "trades": [{"T": 240 * M - i * 1000, "p": "1.0", "q": "100", "m": i % 3 == 0} for i in range(120)],
         "prem": {"markPrice": "1.0", "lastFundingRate": "0.0001", "nextFundingTime": 240 * M + 60 * M},
         "loc": {"tick": 0.0001, "step": 1, "min_qty": 1, "min_notional": 5}}
    r.update(kw)
    return r


CFG = {"phi_taker": 0.05, "phi_maker": 0.02, "von": 1000, "rui_ro_pct": 0.5}


def test_du_dieu_kien():
    o = SC.tinh(raw(), CFG)
    assert o["muc"] == "duoc", [k for k in o["kiem_tra"] if not k["ok"]]
    assert abs(o["spread_pct"] - 0.02) < 1e-9
    assert abs(o["phi"]["taker_khu_hoi_pct"] - 0.12) < 1e-9
    assert o["dong_lenh"]["so_gd"] == 120 and o["dong_lenh"]["ban60"] > 0
    assert len(o["nen"]) == 240 and len(o["duong"]["vwap"]) == 240


def test_bom_sap_va_spread_rong_la_cam():
    o = SC.tinh(raw(k1d=k1d(10.0, 0.3)), CFG)
    kt = {k["ten"]: k for k in o["kiem_tra"]}
    assert not kt["Coin không trong đợt bơm/sập"]["ok"] and kt["Coin không trong đợt bơm/sập"]["nang"]
    assert o["muc"] == "khong"
    o = SC.tinh(raw(depth=depth(buoc=0.001)), CFG)     # spread 0,2%
    assert o["muc"] == "khong"


def test_bien_dong_nho_hon_phi():
    o = SC.tinh(raw(k1m=k1m(bien=0.0002)), CFG)
    kt = {k["ten"]: k for k in o["kiem_tra"]}
    assert not kt["Biến động đủ lớn so với phí"]["ok"] and o["muc"] == "khong"


def test_sat_gio_funding_va_tuong_lenh():
    o = SC.tinh(raw(prem={"markPrice": "1", "lastFundingRate": "0", "nextFundingTime": 240 * M + 2 * M}, depth=depth(tuong=20)), CFG)
    kt = {k["ten"]: k for k in o["kiem_tra"]}
    assert not kt["Không sát giờ funding"]["ok"] and o["muc"] == "can_than"
    assert any(w["ben"] == "mua" and abs(w["gia"] - 0.9979) < 1e-9 for w in o["so_lenh"]["tuong"])


def test_boi_canh_xu_huong_tang():
    o = SC.tinh(raw(k1m=k1m(buoc=0.001, mua=0.7), depth=depth(q=5000)), CFG)
    assert o["boi_canh"]["diem"] >= 2 and o["chi_bao"]["ema9"] > o["chi_bao"]["ema21"]
    assert o["dong_lenh"]["mua15p"] > o["dong_lenh"]["ban15p"]


def test_thieu_nen():
    assert "loi" in SC.tinh(raw(k1m=k1m(30)), CFG)


def test_bo_loc():
    info = {"symbols": [{"symbol": "AUSDT", "contractType": "PERPETUAL", "status": "TRADING", "quoteAsset": "USDT",
                         "filters": [{"filterType": "PRICE_FILTER", "tickSize": "0.001"}, {"filterType": "LOT_SIZE", "stepSize": "0.1", "minQty": "0.1"},
                                     {"filterType": "MIN_NOTIONAL", "notional": "5"}]},
                        {"symbol": "BUSDT", "contractType": "PERPETUAL", "status": "SETTLING", "quoteAsset": "USDT", "filters": []}]}
    assert SC.bo_loc(info) == {"AUSDT": {"tick": 0.001, "step": 0.1, "min_qty": 0.1, "min_notional": 5.0}}
