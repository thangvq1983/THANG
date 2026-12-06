# -*- coding: utf-8 -*-
"""Sinh README.md từ ../tong_hop_kiem_chung.json (chạy sau ghi.py)."""
import json, os
H = os.path.dirname(os.path.abspath(__file__))
d = json.load(open(os.path.join(H, "..", "tong_hop_kiem_chung.json"), encoding="utf-8"))
f = lambda s: "–" if not s or s.get("n", 0) == 0 or s.get("ci") is None else f"{s['tb_ngay']:+.2f}% [{s['ci'][0]:+.2f}, {s['ci'][1]:+.2f}]"
L = ["# Kiểm chứng: quyết định LONG / SHORT cho MỌI coin (bản 2.4.0)", "",
     "Câu hỏi: gộp các chỉ số Binance, các sàn khác và toàn thị trường thì có ra được quyết định LONG / SHORT có lãi cho mọi coin không?", "",
     "## Cách làm",
     f"- **Dữ liệu**: nến 1h của {d['so_coin']} coin USDT vĩnh cửu Binance (gồm coin đã hủy niêm yết) và toàn bộ lịch sử funding (`fdl_all.py`), từ 2024-01 đến 2026-11.",
     f"- **Quyết định**: {d['dinh_nghia']} ({d['so_quan_sat']:,} lần, {d['so_ngay']} ngày; `build.py`)",
     f"- **Chi phí**: {d['chi_phi']}",
     f"- **Giai đoạn**: {d['giai_doan']}. Giai đoạn đầu phần lớn là thị trường tăng, giai đoạn sau phần lớn là thị trường giảm. Một quy tắc chỉ đáng tin khi có lãi ở CẢ HAI.",
     "- Các quy tắc được chọn TRƯỚC khi xem kết quả (`an.py`, `an_vote.py`); bảng dưới là toàn bộ, không bỏ bớt quy tắc nào.", "",
     "## Kết quả (lãi trung bình mỗi ngày sau phí, [khoảng tin cậy 95%])", "| Quy tắc | Trong mẫu | Ngoài mẫu |", "|---|---|---|"]
L += [f"| {q['ten']} | {f(q['IS'])} | {f(q['OOS'])} |" for q in d["moc"] + d["quy_tac"]]
L += ["", "### Gộp phiếu 6 chỉ số (giống cách phần mềm tính \"phiếu\")", "| Ngưỡng | Trong mẫu | Ngoài mẫu |", "|---|---|---|"]
L += [f"| {q['ten']} | {f(q['IS'])} | {f(q['OOS'])} |" for q in d["phieu"]["ket_qua"]]
L += ["", d["phieu"].get("tom_tat", ""), "", f"### Các sàn khác: funding Binance so với Hyperliquid ({d['san_khac']['giai_doan']}; `hl_dl.py`, `an_hl.py`)",
      "| Quy tắc | Nửa đầu | Nửa sau |", "|---|---|---|"]
L += [f"| {q['ten']} | {f(q.get('A'))} | {f(q.get('B'))} |" for q in d["san_khac"]["ket_qua"]]
L += ["", d["san_khac"]["tom_tat"] + " OKX, Bybit, Bitget, Gate chỉ cho lấy lịch sử funding ngắn (vài tuần đến 3 tháng), không đủ để kiểm chứng.", "",
      "## Kết luận", d["ket_luan"], "", "Đây là công cụ tham khảo, không phải khuyến nghị đầu tư.", ""]
open(os.path.join(H, "README.md"), "w", encoding="utf-8").write("\n".join(L))
