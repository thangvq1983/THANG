# Gộp phiếu: mỗi chỉ số cho +1 (LONG) / -1 (SHORT) / 0; tổng điểm quyết định. Đúng như cách "tổng hợp để ra quyết định cuối".
from an import *
xe, r7, r1, f, tk, vs, p30 = g("xe20"), g("r7"), g("r1"), g("f"), g("taker"), g("vsurge"), g("pos30")
R7, RT, RF = rank("r7"), rank("taker"), rank("f")
v = np.zeros(len(t))
v += np.where((xe > 0) & (r7 > 0), 1, np.where((xe < 0) & (r7 < 0), -1, 0))          # xu hướng coin
v += np.where(R7 >= 0.8, 1, np.where(R7 <= 0.2, -1, 0))                               # đà so với thị trường
v += np.where(RF <= 0.2, 1, np.where(RF >= 0.8, -1, 0))                               # funding ngược chiều đám đông
v += np.where(RT >= 0.8, 1, np.where(RT <= 0.2, -1, 0))                               # mua/bán chủ động
v += np.where((B > 0.6) & (BXE > 0), 1, np.where((B < 0.4) & (BXE < 0), -1, 0))       # thị trường chung
v += np.where(BR7 > 0, 1, -1)                                                          # BTC 7 ngày
for k in (2, 3, 4, 5):
    bao(f"Phiếu ≥ +{k} → LONG", v >= k, 1); bao(f"Phiếu ≤ -{k} → SHORT", v <= -k, -1)
import json; json.dump(KQ, open("/tmp/claude-0/all/kq_phieu.json", "w"), ensure_ascii=False)
