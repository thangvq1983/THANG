import time

from coin_nong.thi_truong import ThiTruong


class Cli:
    def __init__(self, syms):
        self.syms = syms

    def exchange_info(self):
        return {"symbols": self.syms}


def _s(sym, status="TRADING", ct="PERPETUAL", ut="COIN", q="USDT", t=0):
    return {"symbol": sym, "status": status, "contractType": ct, "underlyingType": ut, "quoteAsset": q, "onboardDate": t}


def test_universe_coin_moi_va_loai_tru():
    now = int(time.time() * 1000)
    cli = Cli([_s("BTCUSDT"), _s("牛来USDT", t=now - 3600_000), _s("ALLUSDT", ut="INDEX"),
               _s("TSLAUSDT", ct="TRADIFI_PERPETUAL", ut="EQUITY"), _s("BTCUSDC", q="USDC"),
               _s("OLDUSDT", status="SETTLING"), _s("NEWUSDT", status="PENDING_TRADING", t=now + 86400_000),
               _s("TREOUSDT", status="PENDING_TRADING", t=now - 400 * 86400_000), _s("BTCDOMUSDT", ut=None)])
    tt = ThiTruong.__new__(ThiTruong)
    tt.cli = cli
    tt._universe()
    assert set(tt.onboard) == {"BTCUSDT", "牛来USDT"}
    assert [x["sym"] for x in tt.sap_ny] == ["NEWUSDT"]
