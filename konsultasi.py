"""Menampilkan satu sesi konsultasi lengkap (untuk Bab 6.4)."""
import json, sys
from mesin import Mesin
kb = json.load(open(sys.argv[1], encoding="utf-8"))
jaw = {"G02": "sangat yakin", "G03": "yakin", "G04": "cukup yakin", "G07": "cukup yakin"}
m = Mesin(kb, jaw, suhu_c=27)
h = m.jalankan()
print("=== KONSULTASI: Tomat A (suhu 27 C) ===")
for baris in m.log: print("  " + baris)
print()
print(f"ditanya {len(h['pertanyaan'])} dari 10 gejala: {h['pertanyaan']}")
print()
for p, v in h["kematangan"].items(): print(f"{kb['kematangan'][p]}: {v*100:.2f}%")
print("Tindakan:", kb["tindakan"][h["utama"]])
for t, c in h["tambahan"]: print("Saran tambahan:", kb["tindakan"][t])
print(f"Prioritas jual: {h['prioritas']['z']:.1f}/100")