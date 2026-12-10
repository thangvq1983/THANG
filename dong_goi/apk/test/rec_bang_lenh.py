"""Tạo các ca thử cho bảng lệnh và kết quả Python (so với BangLenhTest.java)."""
import json, os, random, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", ".."))
from coin_nong import bang_lenh as BL

H = 3_600_000


def ca(rd):
    T = 1_796_000_000_000
    tin, d = {}, {"dang_nong": [], "da_nong": [], "giam_sau": []}
    for i in range(rd.randint(0, 4)):
        s = f"T{i}USDT"
        g = rd.uniform(0.01, 5)
        tt = rd.choice(["CÓ THỂ SHORT", "CHỜ", "HẾT CỬA SỔ"])
        loai = rd.choice(["HUY_SPOT", "HUY_SPOT", "HUY_FUTURES"])
        e = {"sym": s, "loai": loai, "trang_thai": tt, "gia": g, "t": T - i * H, "phut": rd.randint(0, 20000),
             "vao_tu_ms": T + 30 * 60000, "vao_den_ms": T + 120 * 60000, "huong_dan": "x"}
        if tt == "CÓ THỂ SHORT":
            e["ke_hoach"] = {"vao": g, "sl": g * 1.15, "sl_pct": 15, "thoat_luc_ms": T + 8 * H, "giu_gio": 8,
                             "rui_ro_usdt": 10.0, "gia_tri_lenh": 60.0, "don_bay_toi_da": 3}
        tin[s] = [e]
    for i in range(rd.randint(0, 5)):
        s = rd.choice(["T0USDT", f"G{i}USDT"])
        g = rd.uniform(0.01, 5)
        tr = rd.random() < 0.6
        kl = {"huong": "LONG" if tr else "ĐỨNG NGOÀI", "muc": "long" if tr else "dung"}
        d["giam_sau"].append({"sym": s, "gia": g, "trong_cua_so": tr, "kl": kl,
                              "ke_hoach_long": {"vao": g, "sl": g * 0.8, "sl_pct": 20, "tp": g * 1.2, "tp_pct": 20.0, "giu_gio": 72, "thoat_luc_ms": T + 72 * H,
                                                "rui_ro_usdt": 5.0, "gia_tri_lenh": 24.6, "don_bay_toi_da": 2}})
    for lst in ("dang_nong", "da_nong"):
        for i in range(rd.randint(0, 5)):
            s = rd.choice(["T1USDT", "G0USDT", f"N{lst[1]}{i}USDT"])
            g = rd.uniform(0.01, 5)
            tt = rd.choice(["VAO", "CHO", "NE", "QUA"])
            th = {"trang_thai": tt, "dinh": g * 1.3, "muc_gay": g * 1.1, "dieu_kien": {"t_nong": T - 10 * H}, "manh": rd.random() < 0.4}
            if tt == "CHO" and rd.random() < 0.7:
                th["sl_cho"] = g * 1.35
            if tt == "VAO":
                th.update(sl=g * rd.uniform(0.9, 1.4), vao_truoc_ms=T + H, dong_truoc_ms=T + 73 * H)
            cam = rd.random() < 0.25
            kl = {"huong": "SHORT" if tt == "VAO" and not cam else "ĐỨNG NGOÀI",
                  "muc": "cam" if cam else "short" if tt == "VAO" else "cho" if tt == "CHO" else "dung"}
            d[lst].append({"sym": s, "gia": g, "tin_hieu_short": th, "kl": kl})
    d["time"] = T - rd.choice([0, 5, 20]) * 60000
    return {"d": d, "tin": tin, "von": rd.choice([500, 1000, 3000]), "rr": rd.choice([0.3, 1, 2]),
            "now": rd.choice([None, T, T + 2 * H])}


if __name__ == "__main__":
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    rd = random.Random(7)
    cases = [ca(rd) for _ in range(400)]
    json.dump(cases, open(f"{out}/cases.json", "w"), ensure_ascii=False)
    json.dump([BL.tao(c["d"], c["tin"], c["von"], c["rr"], c["now"]) for c in cases], open(f"{out}/python.json", "w"), ensure_ascii=False)
    print("ok", len(cases), "dòng:", sum(len(BL.tao(c["d"], c["tin"], c["von"], c["rr"], c["now"])) for c in cases))
