"""Mesin inferensi Asisten Stok Tomat: backward chaining + certainty factor + fuzzifikasi suhu + FIS Sugeno orde-0."""
import json, sys

AMBANG = 0.2
SKALA = {"tidak": 0.0, "sedikit yakin": 0.2, "cukup yakin": 0.4, "yakin": 0.6, "sangat yakin": 0.8, "pasti": 1.0}
SKOR_KEMATANGAN = {"P01": 0, "P02": 50, "P03": 100}

# ---- fuzzifikasi suhu tempat simpan (titik 22, 24, 26, 28 = usulan tim) ----
def mu_sejuk(t): return 1.0 if t <= 22 else (0.0 if t >= 24 else (24 - t) / 2)
def mu_biasa(t):
    if t <= 22 or t >= 28: return 0.0
    if t < 24: return (t - 22) / 2
    if t <= 26: return 1.0
    return (28 - t) / 2
def mu_panas(t): return 0.0 if t <= 26 else (1.0 if t >= 28 else (t - 26) / 2)

# ---- himpunan fuzzy untuk prioritas ----
def mu_m(m):
    rendah = max(0.0, (50 - m) / 50) if m <= 50 else 0.0
    sedang = max(0.0, 1 - abs(m - 50) / 50)
    tinggi = max(0.0, (m - 50) / 50) if m >= 50 else 0.0
    return {"Rendah": rendah, "Sedang": sedang, "Tinggi": tinggi}
def mu_l(l):
    lunak = min(l / 50, 1.0)
    return {"Keras": 1 - lunak, "Lunak": lunak}
Z = {("Tinggi", "Lunak"): 100, ("Tinggi", "Keras"): 70, ("Sedang", "Lunak"): 80,
     ("Sedang", "Keras"): 40, ("Rendah", "Lunak"): 50, ("Rendah", "Keras"): 10}

def gabung(c1, c2): return c1 + c2 * (1 - c1)

class Mesin:
    def __init__(self, kb, jawaban, suhu_c=None, suhu_kata=None):
        self.kb, self.jawaban = kb, jawaban
        self.suhu_c, self.suhu_kata = suhu_c, suhu_kata
        self.urutan = []          # pertanyaan yang benar-benar diajukan
        self.memo_p = {}
        self.picu = []            # aturan yang terpicu: (id, nilai premis, cf aturan)
        self.log = []             # catatan sesi konsultasi

    def tanya(self, g):
        baru = g not in self.urutan
        if baru: self.urutan.append(g)
        if g == "F01":
            if self.suhu_c is not None: v = mu_panas(self.suhu_c)
            else: v = 1.0 if self.suhu_kata == "panas" else 0.0
        else:
            v = SKALA[self.jawaban.get(g, "tidak")]
        if baru: self.log.append(f"TANYA  {g} {self.kb['gejala'][g]}? -> CF user {v:.1f}")
        return v

    def nilai(self, kode):
        return self.cf_p(kode) if kode.startswith("P") else self.tanya(kode)

    def nilai_premis(self, r):
        if r["op"] == "AND":
            m = 1.0
            for k in r["if"]:
                v = self.nilai(k)                   # bertanya ke pengguna hanya di sini
                m = min(m, v)
                if v < AMBANG: return v             # backward chaining= satu syarat gagal: berhenti, sisa premis (syarat) tidak ditanyakan
        return max(self.nilai(k) for k in r["if"])

    def cf_p(self, p):                              # keyakinan kematangan p
        if p in self.memo_p: return self.memo_p[p]
        total = 0.0
        for r in self.kb["aturan"]:
            if r["then"] != p: continue
            v = self.nilai_premis(r)
            if v >= AMBANG:
                c = r["cf"] * v
                self.picu.append((r["id"], v, c))
                lama = total
                total = gabung(total, c)
                if lama == 0: self.log.append(f"{r['id']} terpicu: {r['cf']:.2f} x {v:.2f} = {c:.4f}")
                else: self.log.append(f"{r['id']} terpicu: {r['cf']:.2f} x {v:.2f} = {c:.4f}, gabung -> {total:.4f}")
            else:
                self.log.append(f"{r['id']} tidak terpicu (premis {v:.2f} < {AMBANG})")
        self.memo_p[p] = total
        return total

    def jalankan(self):
        kb, hasil = self.kb, {}
        A = {r["id"]: r for r in kb["aturan_tindakan"]}
        # 1. kerusakan lebih dulu: bila terpicu, tomat dibuang dan penilaian berhenti
        v = self.nilai_premis(A["A3"])
        if v >= AMBANG:
            c = A["A3"]["cf"] * v
            self.picu.append(("A3", v, c))
            self.log.append(f"A3 terpicu: 1.00 x {v:.2f} = {c:.4f}; tomat rusak, penilaian berhenti")
            hasil.update(kematangan=None, tindakan=[("T3", c)], utama="T3", tambahan=[], prioritas=None)
            hasil["pertanyaan"] = list(self.urutan); return hasil
        # 2. kematangan
        cf = {p: self.cf_p(p) for p in ("P01", "P02", "P03")}
        # 3. kondisi fisik
        g08, g07 = self.tanya("G08"), self.tanya("G07")
        # 4. aturan tindakan
        terpicu = []
        for rid in ("A2", "A1", "A7", "A4", "A5", "A6"):
            r = A[rid]; v = self.nilai_premis(r)
            if v >= AMBANG:
                c = None if r["cf"] is None else r["cf"] * v
                self.picu.append((rid, v, c)); terpicu.append((r["then"], c))
                self.log.append(f"{rid} terpicu (premis {v:.2f}): {r['then']}" + ("" if c is None else f", CF {c:.4f}"))
            else:
                self.log.append(f"{rid} tidak terpicu (premis {v:.2f} < {AMBANG})")
        urut = kb["prioritas_tindakan"]
        utama = next((t for t in urut if any(t == x[0] for x in terpicu)), None)
        tambahan = [x for x in terpicu if x[0] in kb["tambahan"]]
        # 5. prioritas Sugeno
        jml = sum(cf.values())
        m = sum(cf[p] * SKOR_KEMATANGAN[p] for p in cf) / jml if jml else None
        l = 100 * max(g07, g08)
        pr = None
        if m is not None:
            mm, ll = mu_m(m), mu_l(l)
            num = den = 0.0
            for (a, b), z in Z.items():
                alfa = min(mm[a], ll[b]); num += alfa * z; den += alfa
            pr = {"M": m, "L": l, "z": num / den}
        hasil.update(kematangan=cf, tindakan=terpicu, utama=utama, tambahan=tambahan, prioritas=pr)
        hasil["pertanyaan"] = list(self.urutan)
        return hasil

def tampil(nama, h, picu):
    print(f"--- {nama} ---")
    print("Pertanyaan diajukan:", len(h["pertanyaan"]), h["pertanyaan"])
    print("Aturan terpicu:", [(i, round(v, 4), None if c is None else round(c, 4)) for i, v, c in picu])
    if h["kematangan"]: print("CF kematangan:", {k: round(v, 4) for k, v in h["kematangan"].items()})
    print("Tindakan utama:", h["utama"], "| tambahan:", [(t, None if c is None else round(c, 4)) for t, c in h["tambahan"]])
    if h["utama"] == "T3": print("CF buang:", round(h["tindakan"][0][1], 4))
    if h["prioritas"]: print("Prioritas Sugeno:", {k: round(v, 4) for k, v in h["prioritas"].items()})

if __name__ == "__main__":
    kb = json.load(open(sys.argv[1], encoding="utf-8"))
    kasus = {
        "Tomat A (kuning-oranye, mulai lunak, 27 C)": (
            {"G02": "sangat yakin", "G03": "yakin", "G04": "cukup yakin", "G07": "cukup yakin"}, 27, None),
        "Tomat B (merah cerah, mulai lunak, 25 C)": (
            {"G05": "yakin", "G06": "sangat yakin", "G07": "yakin"}, 25, None),
        "Tomat C (berjamur)": ({"G09": "pasti"}, 25, None),
    }
    for nama, (jaw, t, kata) in kasus.items():
        m = Mesin(kb, jaw, suhu_c=t, suhu_kata=kata)
        h = m.jalankan(); tampil(nama, h, m.picu)