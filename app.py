#!/usr/bin/env python3
"""JagaStok Agent web server — Python stdlib only, no dependencies."""
import json, os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from agent import run_agent, SAMPLE

HTML = r"""<!doctype html><html lang="id"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>JagaStok Agent — Penyelamat Stok Warung</title>
<style>
:root{--bg:#0f1f1a;--card:#183128;--ink:#eafff3;--mut:#9fd8bb;--acc:#2ee59d;--warn:#ffc24b;--bad:#ff6b6b}
*{box-sizing:border-box}body{margin:0;font-family:system-ui,Segoe UI,Roboto,sans-serif;background:linear-gradient(160deg,#0f1f1a,#123528);color:var(--ink)}
.wrap{max-width:1080px;margin:auto;padding:28px 18px 60px}
h1{font-size:clamp(28px,5vw,44px);margin:0}.sub{color:var(--mut);max-width:720px;line-height:1.55}
.badge{display:inline-block;background:#1d4a38;color:var(--acc);padding:4px 12px;border-radius:999px;font-size:13px;font-weight:700}
.grid{display:grid;grid-template-columns:1fr 1fr;gap:18px}@media(max-width:820px){.grid{grid-template-columns:1fr}}
.card{background:var(--card);border:1px solid #26503f;border-radius:18px;padding:20px;box-shadow:0 12px 32px rgba(0,0,0,.35)}
textarea{width:100%;min-height:210px;background:#0c1a15;color:var(--ink);border:1px solid #2c5c48;border-radius:12px;padding:12px;font:14px ui-monospace,monospace}
button{background:var(--acc);color:#06251a;border:0;border-radius:12px;padding:14px 22px;font-size:16px;font-weight:800;cursor:pointer;width:100%}
button:hover{filter:brightness(1.08)}small{color:var(--mut)}
.stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(130px,1fr));gap:12px;margin:16px 0}
.stat{background:#0c1a15;border-radius:14px;padding:14px}.stat b{font-size:22px;display:block}
.row{border-top:1px solid #26503f;padding:14px 0}.bar{height:10px;background:#0c1a15;border-radius:99px;overflow:hidden}
.bar i{display:block;height:100%}.KRITIS{color:var(--bad)}.WASPADA{color:var(--warn)}.AMAN{color:var(--acc)}.KEDALUWARSA{color:#c792ea}
.pill{font-size:12px;font-weight:800;border:1px solid currentColor;border-radius:999px;padding:2px 9px}
.trace li{margin:8px 0;color:var(--mut)}.trace b{color:var(--ink)}
pre{white-space:pre-wrap;background:#0c1a15;border-radius:12px;padding:14px;line-height:1.55}
</style></head><body><div class="wrap">
<span class="badge">AI AGENT • MULTI-TOOL • OFFLINE-CAPABLE</span>
<h1>🌱 JagaStok Agent</h1>
<p class="sub">Agent penyelamat stok warung &amp; dapur komunitas: ia <b>merencanakan, memanggil tools</b>
(parse → forecast → risiko basi → aksi → promo → verifikasi), lalu memberi rencana hari ini —
supaya makanan layak tidak berakhir jadi sampah dan modal kecil tidak mati di stok basi.</p>
<div class="grid">
<section class="card"><h2>1 · Stok hari ini</h2>
<small>Format per baris: nama, jumlah, satuan, sisa hari kedaluwarsa, harga, penjualan/hari</small>
<textarea id="inv"></textarea><p><button id="run">▶ Jalankan Agent</button></p>
<small>Tanpa API key berbayar. Angka dihitung deterministik — agent tidak mengarang harga.</small></section>
<section class="card"><h2>2 · Jejak berpikir agent (tool trace)</h2><ol class="trace" id="trace"><li>Tekan “Jalankan Agent”…</li></ol>
<h3>📣 Teks promo WhatsApp siap kirim</h3><pre id="promo">—</pre>
<button id="copy" style="background:#1d4a38;color:var(--acc)">Salin teks promo</button></section>
</div>
<section class="card" style="margin-top:18px"><h2>3 · Rencana aksi per item (urut nilai terancam)</h2>
<div class="stats" id="stats"></div><div id="rows"></div></section>
</div><script>
const rp=n=>'Rp'+Math.round(n).toLocaleString('id-ID');
fetch('/api/sample').then(r=>r.text()).then(t=>inv.value=t);
run.onclick=async()=>{run.textContent='Agent bekerja…';
 const d=await(await fetch('/api/run',{method:'POST',headers:{'Content-Type':'application/json'},
 body:JSON.stringify({inventory:inv.value})})).json(); run.textContent='▶ Jalankan Agent';
 if(!d.ok){rows.innerHTML='<p>'+d.errors.join('<br>')+'</p>';return}
 trace.innerHTML=d.trace.map(s=>`<li><b>${s.tool}</b> — ${s.detail}</li>`).join('');
 promo.textContent=d.promo_text;
 const s=d.summary;
 stats.innerHTML=[[s.items,'item dianalisis'],[rp(s.total_value),'nilai stok'],[rp(s.value_at_risk),'nilai terancam basi'],[s.critical+' kritis · '+s.watch+' waspada · '+s.safe+' aman','kondisi stok']]
  .map(x=>`<div class="stat"><b>${x[0]}</b><small>${x[1]}</small></div>`).join('');
 rows.innerHTML=d.results.map(r=>{const pct=Math.round(r.risk.waste_ratio*100);
  const col=r.risk.level=='KRITIS'?'#ff6b6b':r.risk.level=='WASPADA'?'#ffc24b':'#2ee59d';
  return `<div class="row"><b>${r.item.name}</b> <span class="pill ${r.risk.level}">${r.risk.level}</span>
  <small> stok ${r.item.qty} ${r.item.unit} · kedaluwarsa ${r.item.expiry_days} hari · laku ±${r.demand_per_day}/hari (${r.demand_source})</small>
  <div class="bar"><i style="width:${pct}%;background:${col}"></i></div>
  <small>±${r.risk.leftover} ${r.item.unit} terancam tak terjual (${pct}%) = <b>${rp(r.risk.waste_value)}</b></small>
  <ul>${r.actions.map(a=>`<li><b>${a.action}</b> <small>(${a.urgency}) — ${a.why}</small></li>`).join('')}</ul></div>`}).join('');};
copy.onclick=()=>navigator.clipboard.writeText(promo.textContent);
</script></body></html>"""

class H(BaseHTTPRequestHandler):
    def _send(self, code, body, ctype):
        b = body.encode() if isinstance(body, str) else body
        self.send_response(code); self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_GET(self):
        if self.path == "/": self._send(200, HTML, "text/html; charset=utf-8")
        elif self.path == "/api/sample": self._send(200, SAMPLE, "text/plain; charset=utf-8")
        elif self.path == "/health": self._send(200, json.dumps({"ok": True}), "application/json")
        else: self._send(404, "not found", "text/plain")
    def do_POST(self):
        if self.path != "/api/run": return self._send(404, "not found", "text/plain")
        try:
            n = int(self.headers.get("Content-Length", 0))
            data = json.loads(self.rfile.read(n) or b"{}")
            out = run_agent(str(data.get("inventory", "")), float(data.get("budget", 0) or 0))
            self._send(200, json.dumps(out, ensure_ascii=False), "application/json")
        except Exception as e:
            self._send(400, json.dumps({"ok": False, "errors": [str(e)]}), "application/json")
    def log_message(self, *a): pass

if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8765"))
    print(f"JagaStok Agent → http://localhost:{port}")
    ThreadingHTTPServer(("0.0.0.0", port), H).serve_forever()
