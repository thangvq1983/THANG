# So py.json với java.json do rec_tin_hieu.py + TinHieuTest tạo: python3 so_sanh_tin_hieu.py <thư mục>
import json, math, os, sys
D = sys.argv[1]
a = json.load(open(os.path.join(D, "py.json"))); b = json.load(open(os.path.join(D, "java.json")))
def cmp(x, y, p, out):
    if isinstance(x, dict) and isinstance(y, dict):
        for k in set(x) | set(y): cmp(x.get(k), y.get(k), p + "/" + k, out)
    elif isinstance(x, list) and isinstance(y, list) and len(x) == len(y):
        for i, (u, v) in enumerate(zip(x, y)): cmp(u, v, f"{p}[{i}]", out)
    elif isinstance(x, (int, float)) and isinstance(y, (int, float)) and not isinstance(x, bool):
        if not math.isclose(x, y, rel_tol=1e-9, abs_tol=1e-12): out.append((p, x, y))
    elif x != y: out.append((p, x, y))
out = []; cmp(a, b, "", out)
print(len(out), "khác biệt", out[:5])
