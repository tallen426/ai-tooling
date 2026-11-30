"""sec-model-builder DRIVERS workbooks that forecast an already-reported quarter.
No git in sec-model-builder, so the only evidence is filesystem birth/mtime (class: file-time only).
Workbooks hold no cached values; numbers must be recalculated before scoring (Phase 2)."""
import csv, hashlib, json, os
from datetime import datetime, timezone
from pathlib import Path
SMB = Path.home()/"Claude/sec-model-builder"
SUBS = Path(__file__).parent/"edgar_submissions"
# (ticker, path, forecast quarter end) — list from the inventory, re-statted here.
FILES = [
 ("ABNB","output/ABNB/ABNB_model_forecast.xlsx","2026-09-30"),
 ("AMZN","output/AMZN/AMZN_model_forecast.xlsx","2026-09-30"),
 ("APP","output/APP/APP_model_forecast.xlsx","2026-09-30"),
 ("CART","output/CART/CART_model_forecast.xlsx","2026-09-30"),
 ("CART","output/CART/CART_model_forecast (rebuilt 2026-10-22 1206).xlsx","2026-09-30"),
 ("DASH","output/DASH/DASH_model_forecast.xlsx","2026-09-30"),
 ("EXPE","output/EXPE/EXPE_model_forecast.xlsx","2026-09-30"),
 ("GOOGL","output/GOOGL/GOOGL_model_forecast.xlsx","2026-09-30"),
 ("GOOGL","backups/2026-10-29-googl-q3/GOOGL_model_forecast_2026-10-15.xlsx","2026-09-30"),
 ("META","output/META/META_model_forecast.xlsx","2026-09-30"),
 ("MSFT","output/MSFT/MSFT_model_forecast.xlsx","2026-09-30"),
 ("PINS","output/PINS/PINS_model_forecast.xlsx","2026-09-30"),
 ("RBLX","output/RBLX/RBLX_model_forecast.xlsx","2026-09-30"),
 ("RDDT","output/RDDT/RDDT_model_forecast.xlsx","2026-09-30"),
 ("SHOP","output/SHOP/work/SHOP_model_forecast_pre_2026-11-03.xlsx","2026-09-30"),
 ("AAPL","output/AAPL/AAPL_model_forecast.xlsx","2026-09-30"),
 ("BABA","output/BABA/work/BABA_model_forecast_pre_q2fy27.xlsx","2026-09-30"),
 ("MELI","output/MELI/MELI_model_forecast.xlsx","2026-09-30"),
]
prints = {r["entity"]: r for r in csv.DictReader(open(Path(__file__).parent/"ledger_all_freezes.csv")) if r["quarter"]=="2026-09-30" and r["print_accepted_utc"]}
def pfor(t):
    if t in prints: return prints[t]["print_accepted_utc"], prints[t]["print_url"]
    f=SUBS/f"sub_{t}.json"
    if not f.exists(): return "",""
    j=json.load(open(f)); r=j["filings"]["recent"]
    c=sorted([x for x in zip(r["form"],r["filingDate"],r["acceptanceDateTime"],r["accessionNumber"],r["items"],r["primaryDocument"]) if x[0]=="8-K" and "2.02" in x[4] and x[1]>"2026-09-30"],key=lambda x:x[2])
    if not c: return "",""
    x=c[0]; return x[2].replace(".000Z","Z"), f"https://www.sec.gov/Archives/edgar/data/{int(j['cik'])}/{x[3].replace('-','')}/{x[5]}"
iso=lambda s: datetime.fromtimestamp(s,timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
out=[]
for t,rel,q in FILES:
    p=SMB/rel
    if not p.exists(): out.append({"entity":t,"file":rel,"class":"MISSING"}); continue
    st=p.stat(); b,m=iso(st.st_birthtime),iso(st.st_mtime); pt,url=pfor(t)
    ev=min(b,m)
    cls = "NO PRINT FOUND" if not pt else ("PRE-PRINT (file-time only)" if m<pt else "POST-PRINT (file-time)")
    # mtime, not birth, decides: a file modified after the print may not hold the pre-print content.
    lead = round((datetime.fromisoformat(pt.replace("Z","+00:00"))-datetime.fromisoformat(m.replace("Z","+00:00"))).total_seconds()/3600,1) if pt else ""
    out.append({"entity":t,"file":"sec-model-builder/"+rel,"quarter":q,"fs_birth_utc":b,"fs_mtime_utc":m,
      "sha256":hashlib.sha256(p.read_bytes()).hexdigest(),"print_accepted_utc":pt,"print_url":url,"class":cls,"lead_hours":lead})
with open(Path(__file__).parent/"ledger_smb_drivers.csv","w",newline="") as fh:
    w=csv.DictWriter(fh,fieldnames=list(dict.fromkeys(k for r in out for k in r))); w.writeheader(); w.writerows(out)
for r in out: print(f"{r['entity']:6} {r['class']:28} mtime={r.get('fs_mtime_utc')} print={r.get('print_accepted_utc')} lead={r.get('lead_hours')}  {r['file'][-60:]}")
