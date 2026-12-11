import json, sys, itertools
kb = json.load(open(sys.argv[1], encoding="utf-8"))
R = kb["aturan"]; A = kb["aturan_tindakan"]; semua = R + A
out = []
def prem(r): return frozenset(r["if"])
def pasangan(lst): return itertools.combinations(lst, 2)

for a, b in pasangan(semua):
    if prem(a) == prem(b) and a["then"] == b["then"]:
        out.append(f"REDUNDAN      {a['id']} dan {b['id']}: syarat dan kesimpulan sama")
    elif a["then"] == b["then"] and a["op"] == b["op"] == "AND":
        if prem(a) < prem(b): out.append(f"SUBSUMSI      {b['id']} tertelan {a['id']}")
        elif prem(b) < prem(a): out.append(f"SUBSUMSI      {a['id']} tertelan {b['id']}")
    if prem(a) == prem(b) and a["then"] != b["then"]:
        out.append(f"KONFLIK       {a['id']} dan {b['id']}: syarat sama, kesimpulan beda")

# sirkular: kesimpulan suatu aturan menjadi syarat aturan yang kesimpulannya ada di syarat aturan itu
for a, b in pasangan(semua):
    if a["then"] in b["if"] and b["then"] in a["if"]:
        out.append(f"SIRKULAR      {a['id']} <-> {b['id']}")

dipakai = {x for r in semua for x in r["if"]}
for g in kb["gejala"]:
    if g not in dipakai: out.append(f"TAK TERJANGKAU {g} tidak dipakai aturan mana pun")
for p in kb["kematangan"]:
    if p not in {r["then"] for r in R}: out.append(f"BUNTU         {p} tidak pernah disimpulkan")
    if p not in dipakai: out.append(f"TAK LENGKAP   {p} tidak punya aturan tindakan")
for t in kb["tindakan"]:
    if t not in {r["then"] for r in A}: out.append(f"BUNTU         {t} tidak pernah disimpulkan")

def bisa_bersama(a, b):
    sa = {x for x in a["if"]}; sb = {x for x in b["if"]}
    for grup in kb["eksklusif"]:
        if sa & set(grup) and sb & set(grup) and not (sa & sb & set(grup)):
            return False
    return True
atur = [r for r in A if r["then"] not in kb["tambahan"]]
for a, b in pasangan(atur):
    if a["then"] != b["then"] and bisa_bersama(a, b):
        urut = kb["prioritas_tindakan"]
        ok = a["then"] in urut and b["then"] in urut
        out.append(f"POTENSI KONFLIK {a['id']} ({a['then']}) dan {b['id']} ({b['then']}) bisa terpicu bersama"
                   + (" -> diselesaikan urutan prioritas" if ok else " -> BELUM ada urutan"))
for r in semua:
    if r["cf"] is None: out.append(f"CF KOSONG     {r['id']}: angka keyakinan pakar belum ada")
    if not r.get("sumber"): out.append(f"TANPA SUMBER  {r['id']}")

print("=== AUDIT BASIS PENGETAHUAN ===")
print("\n".join(out) if out else "0 temuan")
print(f"Total temuan: {len(out)}")