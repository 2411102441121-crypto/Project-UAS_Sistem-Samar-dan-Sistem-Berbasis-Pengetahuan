"""Asisten Stok Tomat: antarmuka Streamlit. Jalankan: streamlit run app.py"""
import json, os
import pandas as pd
import streamlit as st
from mesin import Mesin, SKALA

BASE = os.path.dirname(os.path.abspath(__file__))
KB = json.load(open(os.path.join(BASE, "basis_pengetahuan.json"), encoding="utf-8"))
KATA = list(SKALA.keys())
PERTANYAAN = [
    ("Tanda kerusakan", ["G09"]),
    ("Warna kulit", ["G01", "G02", "G03", "G04", "G05", "G06"]),
    ("Kondisi saat dipegang", ["G07", "G08"]),
]
CONTOH = {
    "(isi sendiri)": {},
    "Tomat A: kuning-oranye, mulai lunak": {"G02": "sangat yakin", "G03": "yakin", "G04": "cukup yakin", "G07": "cukup yakin"},
    "Tomat B: merah cerah, mulai lunak": {"G05": "yakin", "G06": "sangat yakin", "G07": "yakin"},
    "Tomat C: berjamur": {"G09": "pasti"},
}
WARNA = {"Hijau": "G01", "Kuning": "G02", "Oranye": "G03", "Agak merah": "G04", "Dominan merah": "G05", "Merah cerah": "G06"}
SINGKAT = {"T1": "Jual hari ini", "T2": "Olah (sambal/saus)", "T3": "Buang", "T4": "Simpan dulu",
           "T5": "Pindahkan ke tempat teduh", "T6": "Belah satu untuk cek dalam", "T7": "Jual lebih dulu bila layak"}
KONDISI = {"Keras": None, "Mulai lunak": "G07", "Terlalu lunak": "G08", "Rusak (berjamur, berbau, berlendir, busuk)": "G09"}

st.set_page_config(page_title="Asisten Stok Tomat", layout="wide")
st.title("Asisten Stok Tomat")
st.caption("Menilai kematangan tomat, menyarankan tindakan, dan mengurutkan mana yang dijual dulu. Hanya alat bantu; keputusan akhir ada pada penjual.")

# ---------- tempat simpan (dipakai kedua tab) ----------
with st.sidebar:
    st.subheader("Tempat simpan")
    mode = st.radio("Suhu tempat simpan", ["Ada termometer", "Tidak ada termometer"], key="mode_suhu")
    suhu_c = suhu_kata = None
    if mode == "Ada termometer":
        suhu_c = st.number_input("Suhu (°C)", 10.0, 45.0, 25.0, 0.5, key="suhu_c")
    else:
        suhu_kata = st.selectbox("Terasa", ["sejuk", "biasa", "panas"], index=1, key="suhu_kata")
    st.caption("Sejuk sekitar 18-22°C, biasa 23-27°C, panas di atas 28°C (keterangan pakar).")

def nama_p(h):
    if h["kematangan"] is None: return "Rusak", None
    k = h["kematangan"]; p = max(k, key=k.get)
    return (KB["kematangan"][p], k[p]) if k[p] > 0 else ("Tidak terdeteksi", None)

def cf_tindakan(h, kode):
    return next((c for t, c in h["tindakan"] if t == kode), None)

def teks_tindakan(h, kode):
    c = cf_tindakan(h, kode)
    return KB["tindakan"][kode] + ("" if c is None else f" ({c*100:.0f}%)")

def singkat(h, kode):
    c = cf_tindakan(h, kode)
    return SINGKAT[kode] + ("" if c is None else f" ({c*100:.0f}%)")

def jalankan(jawaban):
    m = Mesin(KB, jawaban, suhu_c=suhu_c, suhu_kata=suhu_kata)
    return m, m.jalankan()

def penjelasan(m):
    aturan = {r["id"]: r for r in KB["aturan"] + KB["aturan_tindakan"]}
    baris = []
    for rid, v, c in m.picu:
        r = aturan[rid]
        premis = f" {r['op']} ".join(r["if"])
        hitung = f"nilai premis {v:.2f}, tanpa CF" if c is None else f"nilai premis {v:.2f} x CF pakar {r['cf']:.2f} = {c:.2f}"
        baris.append(f"- **{rid}** (IF {premis} THEN {r['then']}): {hitung}. Sumber: {r['sumber']}.")
    return "\n".join(baris)

tab1, tab2 = st.tabs(["Periksa satu tomat", "Urutan jual stok"])

# ---------- Tab 1 ----------
def muat_contoh():
    pilih = CONTOH[st.session_state["contoh"]]
    for g in KB["gejala"]:
        if g != "F01": st.session_state[f"q_{g}"] = pilih.get(g, "tidak")

with tab1:
    st.selectbox("Muat contoh", list(CONTOH), key="contoh", on_change=muat_contoh)
    kiri, kanan = st.columns([1, 1], gap="large")
    with kiri:
        with st.form("periksa"):
            for judul, kode in PERTANYAAN:
                st.markdown(f"**{judul}**")
                for g in kode:
                    st.select_slider(f"{g} · {KB['gejala'][g]}?", options=KATA, value="tidak", key=f"q_{g}")
            kirim = st.form_submit_button("Periksa", type="primary")
    with kanan:
        if kirim:
            jawaban = {g: st.session_state[f"q_{g}"] for g in KB["gejala"] if g != "F01"}
            m, h = jalankan(jawaban)
            nama, cf = nama_p(h)
            c1, c2 = st.columns([3, 2])
            c1.caption("Kematangan")
            c1.markdown(f"### {nama}")
            if cf is not None: c1.caption(f"keyakinan {cf*100:.1f}%")
            c2.metric("Prioritas jual", "—" if h["prioritas"] is None else f"{h['prioritas']['z']:.0f} / 100")
            if h["utama"]:
                st.success(f"Tindakan: {teks_tindakan(h, h['utama'])}")
            else:
                st.warning("Belum ada tindakan yang cocok dengan ciri yang diisi. Periksa kembali isian atau tanyakan ke penjual berpengalaman.")
            for t, c in h["tambahan"]:
                st.info(teks_tindakan(h, t))
            n = len(h["pertanyaan"])
            st.caption(f"Sistem memakai {n} dari 10 isian untuk kesimpulan ini.")
            with st.expander("Alasan (aturan yang terpicu)"):
                st.markdown(penjelasan(m))
        else:
            st.info("Isi ciri tomat di sebelah kiri, lalu tekan Periksa. Geser ke \"tidak\" untuk ciri yang tidak ada.")

# ---------- Tab 2 ----------
with tab2:
    st.write("Isi tomat yang ada di kios. Sistem mengurutkan mana yang sebaiknya dijual dulu. Suhu tempat simpan diambil dari panel kiri.")
    awal = pd.DataFrame([
        {"Tomat": "Keranjang 1", "Warna": "Dominan merah", "Kondisi": "Mulai lunak", "Keyakinan": "sangat yakin"},
        {"Tomat": "Keranjang 2", "Warna": "Kuning", "Kondisi": "Keras", "Keyakinan": "sangat yakin"},
        {"Tomat": "Keranjang 3", "Warna": "Hijau", "Kondisi": "Keras", "Keyakinan": "pasti"},
        {"Tomat": "Keranjang 4", "Warna": "Kuning", "Kondisi": "Mulai lunak", "Keyakinan": "yakin"},
        {"Tomat": "Keranjang 5", "Warna": "Merah cerah", "Kondisi": "Rusak (berjamur, berbau, berlendir, busuk)", "Keyakinan": "pasti"},
    ])
    data = st.data_editor(
        awal, num_rows="dynamic", width="stretch", hide_index=True, key="stok",
        column_config={
            "Warna": st.column_config.SelectboxColumn(options=list(WARNA), required=True),
            "Kondisi": st.column_config.SelectboxColumn(options=list(KONDISI), required=True),
            "Keyakinan": st.column_config.SelectboxColumn(options=[k for k in KATA if k != "tidak"], required=True),
        })
    hasil = []
    for _, b in data.dropna(subset=["Warna", "Kondisi", "Keyakinan"]).iterrows():
        jawaban = {WARNA[b["Warna"]]: b["Keyakinan"]}
        if KONDISI[b["Kondisi"]]: jawaban[KONDISI[b["Kondisi"]]] = b["Keyakinan"]
        m, h = jalankan(jawaban)
        nama, cf = nama_p(h)
        buang = h["utama"] == "T3"
        hasil.append({"Tomat": b["Tomat"], "Kematangan": nama,
                      "Keyakinan": "" if cf is None else f"{cf*100:.0f}%",
                      "Prioritas": None if h["prioritas"] is None else round(h["prioritas"]["z"], 1),
                      "Tindakan": "—" if not h["utama"] else singkat(h, h["utama"]),
                      "_buang": buang})
    if hasil:
        df = pd.DataFrame(hasil)
        df = pd.concat([df[~df["_buang"]].sort_values("Prioritas", ascending=False), df[df["_buang"]]]).drop(columns="_buang")
        df.insert(0, "Urutan", [str(i) if p == p and p is not None else "buang" for i, p in zip(range(1, len(df) + 1), df["Prioritas"])])
        st.subheader("Urutan jual")
        df["Prioritas"] = df["Prioritas"].map(lambda x: "—" if x is None or x != x else f"{x:.0f}")
        st.dataframe(df, width="stretch", hide_index=True)
        st.caption("Tomat rusak ditaruh paling bawah dan disarankan dibuang. Prioritas 0-100: makin besar makin cepat dijual.")