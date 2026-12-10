# Tạo ca ngẫu nhiên cho TinHieuTest.java và so với kết quả Python: python3 rec_tin_hieu.py <thư mục>
import json, os, random, subprocess, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
from coin_nong import tin_hieu_short as T
from coin_nong import ket_luan as KL
D = sys.argv[1]
os.makedirs(D, exist_ok=True)
rnd = random.Random(7)
cases, py = [], []
for n in range(400):
    k, p = [], 1.0
    for i in range(40 + rnd.randint(0, 80)):
        o = p
        p = max(1e-6, p * (1 + rnd.gauss(0, 0.04) + (0.35 if i == 30 else 0)))
        k.append({"t": i * 3_600_000, "o": o, "h": max(o, p) * (1 + abs(rnd.gauss(0, 0.02))), "l": min(o, p) * (1 - abs(rnd.gauss(0, 0.02))),
                  "c": p, "qv": rnd.choice([0.3e6, 1.5e6, 3e6])})
    f = rnd.choice([None, 0.0001, 0.0004999, 0.0005, 0.002, -0.001])
    g = rnd.choice([None, 1.5, 1.995, 2.0, 2.0049, 3.3])
    r0 = T.danh_gia(k, 30, 0.0001, 3.0)
    if r0.get("t_gay") and rnd.random() < 0.7:                      # cắt ngay sau nến gãy (VÀO) hoặc ngay trước (CHỜ / vào sớm)
        k = k[:r0["t_gay"] // 3_600_000 + rnd.randint(-1, 1)]
    gia = k[-1]["c"] * rnd.choice([1, 1.05, 0.9, 3])
    tin = rnd.choice([None, None, [{"loai": "HUY_SPOT", "trang_thai": "CÓ THỂ SHORT", "t": 5, "huong_dan": "h"}],
                      [{"loai": "HUY_SPOT", "trang_thai": "CHỜ", "t": 5, "huong_dan": "h"}]])
    gth = rnd.choice([None, gia, k[-1]["c"] * 0.97, min(x["l"] for x in k[31:]) * 0.999 if len(k) > 31 else None])                 # giá hiện tại cho danh_gia (vào sớm khi thủng mức gãy)
    c = {"k": k, "i0": 30, "f": f, "g": g, "gia": gia, "gth": gth, "tin": tin}
    cases.append(c)
    r = T.danh_gia(k, 30, f, g, gth)
    info = {"danh_sach": "da_nong", "funding": 0.0001, "vol24": 8e7, "tin_hieu_short": r}
    py.append({"th": r, "kh": T.ke_hoach(r, gia, 1000, 0.5), "kl": KL.ket_luan(info, None, tin, None, gia)})
json.dump(cases, open(os.path.join(D, "cases.json"), "w"))
json.dump(py, open(os.path.join(D, "py.json"), "w"), ensure_ascii=False)
print("python:", {s: sum(x["th"]["trang_thai"] == s for x in py) for s in ("NE", "CHO", "VAO", "QUA", "HET")},
      "vào sớm:", sum(bool(x["th"].get("vao_som")) for x in py), "lệnh chờ:", sum(bool((x["kh"] or {}).get("cho_kich_hoat")) for x in py))
