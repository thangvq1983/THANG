"""So sánh bảng lệnh Python và Java."""
import json, sys
d = sys.argv[1]
P, J = json.load(open(f"{d}/python.json")), json.load(open(f"{d}/java.json"))
diffs = []


def cmp(a, b, p):
    if isinstance(a, (int, float)) and isinstance(b, (int, float)) and not isinstance(a, bool):
        if abs(a - b) > 1e-9 * max(1, abs(a), abs(b)):
            diffs.append((p, a, b))
    elif isinstance(a, dict) and isinstance(b, dict):
        for k in set(a) | set(b):
            cmp(a.get(k, "<thiếu>"), b.get(k, "<thiếu>"), p + "/" + k)
    elif isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b):
            diffs.append((p + "#len", len(a), len(b)))
        for i, (x, y) in enumerate(zip(a, b)):
            cmp(x, y, f"{p}[{i}]")
    elif a != b:
        diffs.append((p, a, b))


cmp(P, J, "")
for x in diffs[:30]:
    print("KHÁC:", x)
print(len(diffs), "khác biệt")
sys.exit(1 if diffs else 0)
