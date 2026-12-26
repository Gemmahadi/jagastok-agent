#!/usr/bin/env python3
"""JagaStok Agent — multi-step, tool-using agent (deterministic core).

No paid API required. Optional LLM polish only if LLM_API_KEY + LLM_API_URL
are set in the environment; the agent works fully without them.
"""
import json, os, re, statistics, urllib.request
from dataclasses import dataclass, asdict

@dataclass
class Item:
    name: str; qty: float; unit: str; expiry_days: float; price: float
    daily_sales: float = 0.0

# ---------- Tool 1: parser ----------
def tool_parse_inventory(text):
    """Parse lines: name, qty, unit, expiry_days, price[, daily_sales]"""
    items, errors = [], []
    for i, raw in enumerate(text.strip().splitlines(), 1):
        line = raw.strip()
        if not line or line.lower().startswith("nama"):
            continue
        parts = [p.strip() for p in re.split(r"[,;\t]", line)]
        if len(parts) < 5:
            errors.append(f"Baris {i} dilewati (butuh 5 kolom): {line[:60]}"); continue
        try:
            items.append(Item(parts[0], float(parts[1]), parts[2],
                              float(parts[3]), float(parts[4]),
                              float(parts[5]) if len(parts) > 5 else 0.0))
        except ValueError:
            errors.append(f"Baris {i} angka tidak valid: {line[:60]}")
    return items, errors

# ---------- Tool 2: demand forecast ----------
BASELINE = {"susu":3,"roti":4,"telur":5,"nasi":6,"ayam":2,"sayur":3,"buah":3,
            "kopi":2,"gula":1,"beras":2,"mie":4,"tahu":4,"tempe":4,"ikan":2,"daging":1.5}
def tool_forecast(item):
    if item.daily_sales > 0:
        return item.daily_sales, "data penjualan pengguna"
    for k, v in BASELINE.items():
        if k in item.name.lower():
            return v, f"baseline kategori '{k}'"
    return 1.0, "baseline umum (1/hari)"

# ---------- Tool 3: expiry / waste risk ----------
def tool_risk(item, demand):
    sellable = demand * max(item.expiry_days, 0)
    leftover = max(item.qty - sellable, 0)
    waste_value = leftover * item.price
    ratio = leftover / item.qty if item.qty else 0
    if item.expiry_days <= 0: level = "KEDALUWARSA"
    elif ratio >= 0.5 or item.expiry_days <= 1: level = "KRITIS"
    elif ratio >= 0.2 or item.expiry_days <= 3: level = "WASPADA"
    else: level = "AMAN"
    days_of_stock = item.qty / demand if demand else 999
    return dict(sellable=round(sellable,1), leftover=round(leftover,1),
                waste_value=round(waste_value), waste_ratio=round(ratio,3),
                level=level, days_of_stock=round(days_of_stock,1))

# ---------- Tool 4: action planner ----------
def tool_plan(item, risk):
    actions = []
    if risk["level"] == "KEDALUWARSA":
        actions.append(dict(action="Jangan jual — pisahkan & buang/kompos aman",
                            why="Sudah kedaluwarsa; keselamatan > sisa nilai.",
                            urgency="sekarang"))
    elif risk["level"] == "KRITIS":
        disc = 50 if risk["waste_ratio"] >= 0.5 else 30
        actions.append(dict(action=f"Promo kilat hari ini: diskon {disc}%",
                            why=f"±{risk['leftover']} {item.unit} diprediksi tak terjual sebelum basi.",
                            urgency="hari ini"))
        actions.append(dict(action="Bundel dengan produk laris / olah jadi menu matang",
                            why="Nilai olahan > nilai bahan mentah yang terbuang.",
                            urgency="hari ini"))
        actions.append(dict(action="Tawarkan donasi ke dapur komunitas/masjid terdekat bila masih layak",
                            why="Makanan layak tidak boleh berakhir di sampah.",
                            urgency="hari ini"))
    elif risk["level"] == "WASPADA":
        actions.append(dict(action="Diskon ringan 15% + taruh di etalase depan (FIFO)",
                            why="Percepat rotasi sebelum masuk zona kritis.",
                            urgency="besok"))
    else:
        actions.append(dict(action="Tidak perlu promo — jaga FIFO",
                            why="Stok diprediksi habis sebelum kedaluwarsa.",
                            urgency="rutin"))
    # reorder guard
    if risk["days_of_stock"] > 14:
        actions.append(dict(action="STOP reorder item ini sampai stok < 7 hari",
                            why=f"Stok cukup ±{risk['days_of_stock']} hari; reorder = modal mati.",
                            urgency="rutin"))
    elif risk["days_of_stock"] < 2 and risk["level"] == "AMAN":
        actions.append(dict(action=f"Reorder secukupnya ±{max(1,round(item.qty))} {item.unit}",
                            why="Stok menipis dan rotasinya sehat.",
                            urgency="besok"))
    return actions

# ---------- Tool 5: promo writer (deterministic; optional LLM polish) ----------
def tool_promo(critical):
    if not critical:
        return "Stok aman hari ini — tidak perlu promo kilat. Tetap jaga FIFO ya! 🙏"
    lines = ["⚡ PROMO KILAT HARI INI — stok segar, harga hemat! ⚡"]
    for c in critical[:5]:
        disc = 50 if c["risk"]["waste_ratio"] >= 0.5 else 30
        new = round(c["item"]["price"] * (1 - disc/100))
        lines.append(f"• {c['item']['name']}: Rp{int(c['item']['price']):,} → Rp{new:,} (-{disc}%)")
    lines.append("Stok terbatas, siapa cepat dia dapat. Terima kasih sudah bantu kurangi makanan terbuang! 🌱")
    text = "\n".join(lines)
    return maybe_llm_polish(text)

def maybe_llm_polish(text):
    key, url = os.environ.get("LLM_API_KEY"), os.environ.get("LLM_API_URL")
    if not (key and url):
        return text  # fully offline deterministic path
    try:
        body = json.dumps({"model": os.environ.get("LLM_MODEL","gpt-4o-mini"),
            "messages":[{"role":"user","content":
              "Rapikan teks promo WhatsApp ini, pertahankan semua angka:\n"+text}]}).encode()
        req = urllib.request.Request(url, data=body, headers={
            "Content-Type":"application/json","Authorization":f"Bearer {key}"})
        with urllib.request.urlopen(req, timeout=15) as r:
            return json.loads(r.read())["choices"][0]["message"]["content"]
    except Exception:
        return text  # never fail the agent because of optional LLM

# ---------- Orchestrator: plan -> tools -> verify -> report ----------
def run_agent(inventory_text, budget=0):
    trace = []
    def step(tool, detail): trace.append({"step": len(trace)+1, "tool": tool, "detail": detail})

    step("planner", "Tujuan: selamatkan nilai stok yang akan basi, tanpa promo membabi-buta. "
                    "Rencana: parse → forecast permintaan → risiko basi → rencana aksi → promo → guard reorder.")
    items, errors = tool_parse_inventory(inventory_text)
    step("parse_inventory", f"{len(items)} item terbaca" + (f", {len(errors)} baris bermasalah" if errors else ""))
    if not items:
        return {"ok": False, "errors": errors or ["Tidak ada item valid."], "trace": trace}

    results = []
    for it in items:
        demand, src = tool_forecast(it)
        risk = tool_risk(it, demand)
        actions = tool_plan(it, risk)
        results.append({"item": asdict(it), "demand_per_day": demand,
                        "demand_source": src, "risk": risk, "actions": actions})
    step("forecast_demand", "Permintaan/hari dari data penjualan pengguna, fallback baseline kategori.")
    step("expiry_risk", "Hitung sisa tak-terjual sebelum kedaluwarsa + nilai rupiah yang terancam.")
    results.sort(key=lambda r: -r["risk"]["waste_value"])
    step("action_planner", "Prioritas urut nilai terancam terbesar; tiap item dapat aksi + alasan + urgensi.")

    critical = [r for r in results if r["risk"]["level"] in ("KRITIS","WASPADA")]
    promo = tool_promo(critical)
    step("promo_writer", f"Teks promo WhatsApp dibuat dari {len(critical)} item berisiko (angka dihitung, bukan dikarang).")

    total_value = sum(r["item"]["qty"]*r["item"]["price"] for r in results)
    at_risk = sum(r["risk"]["waste_value"] for r in results)
    # verification pass: sanity-check its own numbers before reporting
    assert all(r["risk"]["leftover"] <= r["item"]["qty"] + 1e-9 for r in results)
    assert at_risk <= total_value + 1e-9
    step("verifier", "Cek konsistensi: sisa ≤ stok, nilai terancam ≤ nilai total. Lolos.")
    if budget:
        step("budget_guard", f"Budget reorder Rp{int(budget):,} dicatat; saran reorder dibatasi stok sehat <2 hari saja.")

    return {"ok": True, "trace": trace, "errors": errors, "results": results,
            "summary": {"items": len(results), "total_value": round(total_value),
                        "value_at_risk": round(at_risk),
                        "critical": sum(1 for r in results if r["risk"]["level"]=="KRITIS"),
                        "watch": sum(1 for r in results if r["risk"]["level"]=="WASPADA"),
                        "safe": sum(1 for r in results if r["risk"]["level"]=="AMAN")},
            "promo_text": promo}

SAMPLE = """Susu UHT 1L, 24, pcs, 2, 18000, 3
Roti tawar, 18, pcs, 1, 15000, 4
Telur ayam, 60, butir, 6, 2500, 8
Tempe, 20, papan, 2, 6000, 4
Sayur bayam, 15, ikat, 1, 5000, 3
Beras 5kg, 10, karung, 60, 68000, 1
Kopi sachet, 100, pcs, 90, 2000, 6
Ayam potong, 8, kg, 1, 38000, 2"""

if __name__ == "__main__":
    import sys
    text = open(sys.argv[1]).read() if len(sys.argv) > 1 else SAMPLE
    print(json.dumps(run_agent(text), indent=2, ensure_ascii=False))
