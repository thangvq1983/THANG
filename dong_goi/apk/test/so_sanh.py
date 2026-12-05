"""So sánh kết quả Python và Java (số: sai lệch tương đối 1e-9; chuỗi: giống hệt)."""
import json, math, sys
d = sys.argv[1]
P = json.load(open(f"{d}/_python.json"))
J = json.load(open(f"{d}/_java.json"))
diffs = []

def cmp(a, b, path):
    if isinstance(a, bool) or isinstance(b, bool):
        if a != b: diffs.append((path, a, b))
    elif isinstance(a, (int, float)) and isinstance(b, (int, float)):
        if not (a == b or abs(a - b) <= 1e-9 * max(1, abs(a), abs(b))) and not (isinstance(a, float) and math.isnan(a)):
            diffs.append((path, a, b))
    elif isinstance(a, dict) and isinstance(b, dict):
        for k in set(a) | set(b):
            if k not in a or k not in b:
                diffs.append((path + "/" + k, a.get(k, "<thiếu>"), b.get(k, "<thiếu>")))
            else:
                cmp(a[k], b[k], path + "/" + k)
    elif isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b):
            diffs.append((path + "#len", len(a), len(b)))
        for i, (x, y) in enumerate(zip(a, b)):
            cmp(x, y, f"{path}[{i}]")
    elif a != b:
        diffs.append((path, a, b))

cmp(P["out"], J["out"], "out")
cmp(P["chi_tiet"], J["chi_tiet"], "chi_tiet")
for x in diffs[:40]:
    print("KHÁC:", x)
print(f"{len(diffs)} khác biệt; số dòng: " + ", ".join(f"{k}={len(P['out'][k])}" for k in ("sap_nong", "dang_nong", "da_nong", "giam_sau")))
sys.exit(1 if diffs else 0)
