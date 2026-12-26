# 🌱 JagaStok Agent — AI Agent Penyelamat Stok Warung

**AI AGENT HACKATHON 2026 (Cosmicraft Labs, Unstop)** · Solo entry preparation
Tema: *AI agent untuk masalah nyata yang terabaikan, open innovation.*

## Masalah yang terabaikan
Warung kecil & dapur komunitas kehilangan modal setiap hari karena stok
kedaluwarsa sebelum terjual — bukan karena tidak ada pembeli, tapi karena
tidak ada yang menghitung: *berapa yang akan tersisa saat tanggal basi tiba,
dan apa aksi termurah hari ini?* Software inventory enterprise terlalu mahal
dan rumit untuk warung; akhirnya makanan layak jadi sampah dan modal kecil mati.

## Solusi: agent, bukan chat wrapper
JagaStok adalah agent multi-step yang **merencanakan lalu memanggil tools**
secara berurutan, dengan jejak (trace) yang terlihat pengguna:

1. **planner** — menyusun rencana kerja dari tujuan
2. **parse_inventory** — membaca stok (nama, qty, satuan, sisa hari, harga, penjualan/hari)
3. **forecast_demand** — permintaan/hari dari data penjualan, fallback baseline kategori
4. **expiry_risk** — sisa tak-terjual sebelum basi + nilai rupiah yang terancam
5. **action_planner** — per item: promo kilat / bundel / olah matang / donasi / FIFO / stop-reorder, lengkap alasan + urgensi, diurutkan nilai terancam terbesar
6. **promo_writer** — teks promo WhatsApp siap kirim (angka dihitung, bukan dikarang LLM)
7. **verifier** — agent memeriksa konsistensi angkanya sendiri sebelum melapor
8. **budget_guard** (opsional) — saran reorder dibatasi stok sehat saja

Keputusan inti **deterministik dan offline** — tidak butuh API key berbayar,
tidak bisa halusinasi harga. LLM bersifat opsional hanya untuk memoles teks
promo bila `LLM_API_KEY` + `LLM_API_URL` (+ `LLM_MODEL`) di-set di environment;
gagal pun agent tetap jalan.

## Cara jalan
Butuh Python 3.10+ saja, **tanpa dependency**.

```bash
python3 app.py            # buka http://localhost:8765
python3 agent.py          # mode CLI dengan data contoh
python3 test_agent.py     # tes
```

API: `GET /` (UI) · `GET /health` · `GET /api/sample` · `POST /api/run`
dengan JSON `{"inventory": "...", "budget": 0}`.

Contoh baris stok: `Susu UHT 1L, 24, pcs, 2, 18000, 3`
(nama, jumlah, satuan, sisa hari kedaluwarsa, harga, penjualan per hari).

## Arsitektur
```
Browser UI (app.py, HTML/CSS/JS inline)
        │  POST /api/run
        ▼
run_agent() orchestrator (agent.py)
  planner → parse → forecast → risk → action plan → promo → verifier
        │
        └─ (opsional) LLM polish teks promo via env
```
Satu file agent, satu file server (stdlib `http.server`) — gampang di-deploy
ke layanan gratis mana pun yang menjalankan Python (`PORT` dari env).

## Dampak
- Mengubah "stok basi = rugi diam-diam" menjadi daftar aksi hari ini yang terurut nilai.
- Promo + donasi menyalurkan makanan layak ke pembeli/komunitas, bukan sampah.
- Guard reorder mencegah modal mati di stok lambat — masalah klasik usaha mikro.

## Keterbatasan jujur
Forecast memakai rata-rata penjualan + baseline kategori (belum musiman/hari
raya); input masih manual/CSV-teks (belum OCR struk); belum multi-toko.
Itu roadmap, bukan klaim yang sudah ada.
