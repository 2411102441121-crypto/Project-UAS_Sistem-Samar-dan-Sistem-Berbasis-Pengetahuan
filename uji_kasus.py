"""Uji 20 sampel (Pertanyaan_Tomat_2.docx). Gejala diisi HANYA dari ciri yang disebut Ibu pada alasannya.
Protokol: ciri yang disebut = 'pasti' (1.0); ciri tidak disebut = 0. None = ciri warna tidak disebut, tidak diuji."""
import json, sys
from mesin import Mesin
kb = json.load(open(sys.argv[1], encoding="utf-8"))
P = "pasti"
# no: (gejala, kematangan Ibu, tindakan Ibu, catatan)
K = {
 1:({"G01":P},"P01","T4",""), 2:({"G01":P},"P01","T4",""), 3:({"G01":P},"P01","T4",""),
 4:({"G01":P},"P01","T4","ada 'sedikit perubahan warna' tanpa warna disebut"),
 5:({"G01":P},"P01","T4",""),
 6:({"G02":P},"P02","T4",""), 7:({"G02":P},"P02","T4",""), 8:({"G03":P},"P02","T4",""),
 9:({"G04":P},"P02","T4",""),
 10:(None,"P02","T4","warna tidak disebut ('belum seluruhnya merah')"),
 11:({"G05":P},"P03","T1","merah, keras"), 12:({"G05":P},"P03","T1",""), 13:({"G06":P},"P03","T1",""),
 14:(None,"P03","T1","warna tidak disebut"),
 15:({"G05":P},"P03","T1","'merah merata' dibaca G05"),
 16:(None,"P03","T7","warna tidak disebut; mulai lunak"), 17:(None,"P03","T7","warna tidak disebut; mulai lunak"),
 18:({"G08":P},None,"T2","hanya tindakan dibandingkan; warna tidak disebut"),
 19:({"G09":P},None,"T3",""), 20:({"G09":P},None,"T3",""),
}
print("no | Ibu(kematangan,tindakan) | aplikasi(kematangan,utama,tambahan) | cocok")
for n,(j,pk,pt,cat) in K.items():
    if j is None: print(f"{n:2} | {pk},{pt} | TIDAK DIUJI ({cat})"); continue
    h=Mesin(kb,j,suhu_c=None).jalankan()
    km=h["kematangan"] or {}
    mat=max(km.items(),key=lambda x:x[1]) if km else (None,0.0); mt=mat[0] if mat[1]>0 else None
    ok_k = (mt==pk); ok_t=(h["utama"]==pt)
    print(f"{n:2} | {pk},{pt} | {mt}({mat[1]:.2f}),{h['utama']},{[t for t,_ in h['tambahan']]} | kematangan {'ya' if ok_k else 'TIDAK'}, tindakan {'ya' if ok_t else 'TIDAK'} {cat}")