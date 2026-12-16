"""Tạo ca thử cho theo_doi (ghi / chấm / thống kê) và kết quả Python – so với TheoDoiTest.java: python3 rec_theo_doi.py <thư mục>"""
import json, os, random, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
from coin_nong import theo_doi as TD
D = sys.argv[1]
os.makedirs(D, exist_ok=True)
rd = random.Random(11)
M, H = TD.M15, TD.H
cases, py = [], []
for n in range(300):
    t0 = 1_796_000_000_000 + rd.randint(0, 4) * M
    lenh = rd.choice(["SHORT", "LONG"])
    e = rd.uniform(0.01, 5)
    sl = e * (1 + (0.1 if lenh == "SHORT" else -0.1) * rd.uniform(0.3, 2))
    tp = rd.choice([None, e * (1 + (-0.1 if lenh == "SHORT" else 0.1) * rd.uniform(0.3, 2))])
    rows = [{"sym": rd.choice(["AUSDT", "BUSDT"]), "lenh": lenh, "trang_thai": rd.choice(["VAO", "VAO", "CHO"]),
             "loai": rd.choice(["nong", "sap", "tin"]), "vao": e, "sl": rd.choice([sl, sl, None]), "tp1": tp,
             "dong_luc_ms": rd.choice([None, t0 + rd.randint(1, 30) * M]), "tin_cay": rd.choice(["⭐ Mạnh", "Thử nghiệm"])}
            for _ in range(rd.randint(0, 3))]
    nk0 = [{"sym": "AUSDT", "loai": "nong", "lenh": "SHORT", "t": t0 - rd.choice([H, 80 * H]), "vao": 1.0, "sl": 1.1, "tp": 0.9,
            "het": t0 + H, "manh": False, "kq": rd.choice([None, "TP", "SL", "HET", "LOI"]), "R": rd.uniform(-1.2, 1), "t_dong": None,
            "gia_dong": None, "t_kt": rd.choice([0, t0 - 5 * 60000])} for _ in range(rd.randint(0, 3))]
    for x in nk0:
        if x["kq"] is None:
            x["R"] = None
    k, p = [], e
    for i in range(rd.randint(0, 40)):
        o = p
        p = max(1e-6, p * (1 + rd.gauss(0, 0.03)))
        k.append([t0 + (i - 2) * M, repr(o), repr(max(o, p) * (1 + abs(rd.gauss(0, 0.02)))),
                  repr(min(o, p) * (1 - abs(rd.gauss(0, 0.02)))), repr(p), "0", t0 + (i - 1) * M - 1])
    now = t0 + rd.choice([M, 10 * M, 50 * M, 400 * H])
    c = {"rows": rows, "nk": nk0, "k": k, "now": now, "t0": t0}
    cases.append(c)
    nk = [dict(x) for x in nk0]
    moi = TD.ghi(nk, rows, t0)
    ch = [TD.cham(x, k, now) for x in nk if x["kq"] is None]
    py.append({"moi": moi, "nk": nk, "cham": ch, "can": TD.can_cham(nk, now), "tk": TD.thong_ke(nk + [x for x in ch if x])})
json.dump(cases, open(os.path.join(D, "cases.json"), "w"))
json.dump(py, open(os.path.join(D, "python.json"), "w"), ensure_ascii=False)
print("ok", len(cases), "chấm:", {k: sum(1 for x in py for r in x["cham"] if (r or {}).get("kq") == k) for k in ("TP", "SL", "HET", "LOI")})
