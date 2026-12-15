"""Generate the Observable Framework source pages and chart data from committed files.

    uv run python -m fsite.site            # generate + build + check  (see __main__.py)

Pages are written to site/src/ (generated; git-ignored). Thomas's own text lives in site/content/ and is
included verbatim; this generator never writes a stance or a thesis.
"""
from __future__ import annotations

import csv
import html
import json
import re
import shutil
from pathlib import Path

import pandas as pd

from ..universe import FLAGSHIP, canonical
from .prov import ROOT, Reg, chart_file, value

SITE = ROOT / "site"
SRC = SITE / "src"
CONTENT = SITE / "content"

LIVE = "data/scores/forecast_scores.parquet"
BT = "data/scores/forecast_scores_backtest.parquet"
BT2 = "data/scores/_superseded_v2/forecast_scores_backtest.parquet"
SUM = "data/scores/summary.json"
SUMBT = "data/scores/summary_backtest.json"
SUMBT2 = "data/scores/_superseded_v2/summary_backtest.json"
ATT = "data/scores/attribution.parquet"
ATTBT = "data/scores/attribution_backtest.parquet"
LEDGER = "phase0/ledger_all_freezes.csv"
MANIFEST = "prereg/manifests/2026-11-30_q4-2026.json"
OTS = "prereg/ots_status.json"
SPN = "prereg/spn_log.csv"
HR = "data/scores/hindsight_register.csv"
CONS = "data/warehouse/consensus.parquet"
DEC = "DECISIONS.md"

FLAGS = ("META", "GOOGL", "DASH")
NAMES = {"META": "Meta Platforms", "GOOGL": "Alphabet", "DASH": "DoorDash", "ABNB": "Airbnb", "APP": "AppLovin",
         "CART": "Maplebear (Instacart)", "EXPE": "Expedia Group", "MSFT": "Microsoft", "PINS": "Pinterest",
         "RBLX": "Roblox", "RDDT": "Reddit", "UBER": "Uber Technologies", "AAPL": "Apple", "AMZN": "Amazon",
         "NFLX": "Netflix", "SHOP": "Shopify", "TOST": "Toast", "TTD": "The Trade Desk", "U": "Unity Software",
         "ANT": "Anthropic (private)", "ADMKT": "US advertising market"}
METRIC = {  # label, unit, format
    "revenue": ("Revenue", "$mm", "mm"), "eps_diluted": ("GAAP diluted EPS", "$", "eps"),
    "ad_revenue": ("Advertising revenue", "$mm", "mm"), "dap": ("Daily active people", "m", "mm"),
    "search_revenue": ("Search & other revenue", "$mm", "mm"), "cloud_revenue": ("Google Cloud revenue", "$mm", "mm"),
    "capex": ("Capital expenditure", "$mm", "mm"), "orders": ("Total orders", "m", "mm"),
    "marketplace_gov": ("Marketplace GOV", "$mm", "mm"), "adj_ebitda": ("Adjusted EBITDA", "$mm", "mm"),
}
FAMILY = {"revenue": "Revenue", "kpi": "Flagship KPIs", "eps": "GAAP EPS"}
BASELINES = {"consensus": "Consensus", "guidance_mid": "Guidance midpoint", "seasonal_naive": "Seasonal naive", "ets": "ETS"}
DRIVER = {"orders": "Orders", "gov_per_order": "GOV per order", "net_revenue_margin": "Net revenue margin",
          "dap": "DAP", "ad_rev_per_dap": "Ad revenue per DAP", "other_revenue": "Other revenue",
          "search_revenue": "Search", "youtube_revenue": "YouTube", "cloud_revenue": "Cloud", "rest": "Rest"}
SCORED_FLAG = {e: ["revenue"] + list(m.values()) for e, m in FLAGSHIP.items()}


# --- small HTML helpers ------------------------------------------------------------------------------
def esc(s) -> str:
    return html.escape(str(s))


def table(head: list[str], rows: list[list[str]], cls: str = "") -> str:
    th = "".join(f"<th>{h}</th>" for h in head)
    body = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows)
    return f'<div class="tw"><table class="{cls}"><thead><tr>{th}</tr></thead><tbody>{body}</tbody></table></div>'


def content(name: str, fallback: str) -> str:
    p = CONTENT / name
    return p.read_text().strip() if p.exists() else fallback


def frontmatter(title: str, toc: bool = True) -> str:
    return f"---\ntitle: {json.dumps(title)}\ntoc: {str(toc).lower()}\n---\n\n# {title}\n\n"


class Site:
    def __init__(self):
        self.R = Reg()
        self.live = pd.read_parquet(ROOT / LIVE)
        self.bt = pd.read_parquet(ROOT / BT)
        self.bt2 = pd.read_parquet(ROOT / BT2)
        self.ledger = pd.read_csv(ROOT / LEDGER)
        self.cons = pd.read_parquet(ROOT / CONS)
        self.manifest = json.loads((ROOT / MANIFEST).read_text())
        ev = pd.read_parquet(ROOT / "data/warehouse/earnings_events.parquet")
        self.printed = set(zip(ev["ticker"], ev["quarter_end"]))
        self.prereg = []  # (manifest path, index, entry) across the whole manifest chain
        for mp in sorted((ROOT / "prereg/manifests").glob("*.json")):
            for i, f in enumerate(json.loads(mp.read_text())["files"]):
                self.prereg.append((str(mp.relative_to(ROOT)), i, f))

    def pending(self, e):
        """Pre-registered twin freezes for this company's next unprinted quarter, oldest first."""
        c = [x for x in self.prereg if x[2]["track"] == "twin" and x[2]["entity"] == e and (e, x[2]["quarter"]) not in self.printed]
        if not c:
            return []
        q = min(x[2]["quarter"] for x in c)
        return sorted([x for x in c if x[2]["quarter"] == q], key=lambda x: x[2]["frozen_at_self"])

    # --- value shortcuts ---------------------------------------------------------------------------
    def lv(self, r, col, f=None, **kw):  # live row cell
        return self.R.cell(LIVE, {"file": r["file"], "metric": r["metric"]}, col, f or METRIC[r["metric"]][2], **kw)

    def bv(self, r, col, f=None, src=BT, **kw):  # backtest row cell
        return self.R.cell(src, {"entity": r["entity"], "quarter": r["quarter"], "metric": r["metric"]}, col,
                           f or METRIC[r["metric"]][2], **kw)

    def yn(self, src, where, col):
        v = value({"kind": "cell", "file": src, "where": where, "col": col})
        return '<span class="na">–</span>' if v is None else ('<span class="ok">in</span>' if v else '<span class="miss">out</span>')

    def wayback(self, entity, quarter, source):
        if not isinstance(source, str) or not source.startswith("wayback:"):
            return None
        page, date = source.split(":", 1)[1].split("@")
        c = self.cons
        m = c[(c.ticker == entity) & (c.quarter_end.astype(str).str[:10] == quarter) & (c.metric == "revenue") &
              (c.page == page) & (c.snapshot_ts.astype(str).str[:10] == date)]
        return m["snapshot_url"].iloc[0] if len(m) else None

    def sj(self, file, *path, f="x2"):
        return self.R.json(file, path, f)

    # --- shared blocks -----------------------------------------------------------------------------
    def family_table(self, file, key, fam):
        """Head-to-head vs each baseline for one summary set and family."""
        rows = []
        point = json.loads((ROOT / file).read_text())[key][fam]["point"]
        for b, lab in BASELINES.items():
            p = point.get(b)
            if not p or not p["n"]:
                rows.append([lab, '<span class="na">–</span>', "", "", "", "", ""])
                continue
            base = (key, fam, "point", b)
            rows.append([lab, self.sj(file, *base, "n", f="int"), self.sj(file, *base, "mape_mine", f="pct1"),
                         self.sj(file, *base, "mape_baseline", f="pct1"), self.sj(file, *base, "beats", f="int"),
                         self.sj(file, *base, "loses", f="int"),
                         self.sj(file, *base, "skill_pooled", f="skill") if p["skill_pooled"] is not None else "–"])
        return table(["Baseline", "n", "My MAPE", "Baseline MAPE", "Wins", "Losses", "Pooled skill"], rows, "num")

    def dist_line(self, file, key, fam):
        d = json.loads((ROOT / file).read_text())[key][fam]
        base = (key, fam, "distribution")
        dist = d["distribution"]
        n = dist["n"]
        s = (f"{self.R.const('80%')} band caught {self.sj(file, *base, 'coverage80', f='pct0')} of "
             f"{self.sj(file, *base, 'n', f='int')}")
        if dist.get("coverage80_binom_ci"):
            s += (f" (Wilson interval {self.sj(file, *base, 'coverage80_binom_ci', 0, f='x2')}–"
                  f"{self.sj(file, *base, 'coverage80_binom_ci', 1, f='x2')})")
        s += f"; {self.R.const('50%')} band {self.sj(file, *base, 'coverage50', f='pct0')}"
        if dist.get("pit_ks_p") is not None and n:
            s += f"; PIT uniformity KS p = {self.sj(file, *base, 'pit_ks_p', f='x2')}"
        dr = d["direction"]
        dbase = (key, fam, "direction")
        if dr["n"]:
            s += (f". Direction vs consensus: {self.sj(file, *dbase, 'hits', f='int')} of {self.sj(file, *dbase, 'n', f='int')}"
                  f" (one-sided binomial p = {self.sj(file, *dbase, 'binom_p_one_sided', f='x2')})")
            dm = dr["diebold_mariano"]
            if isinstance(dm, dict):
                s += f"; Diebold–Mariano p = {self.sj(file, *dbase, 'diebold_mariano', 'p_two_sided', f='x2')}"
            else:
                s += "; Diebold–Mariano not run (too few observations)"
        return s + "."

    def live_rows(self, df, extra_evidence=True):
        rows = []
        for _, r in df.iterrows():
            unit = METRIC[r["metric"]][1]
            w = {"file": r["file"], "metric": r["metric"]}
            led = {"file": r["file"]}
            cons = self.lv(r, "ape_consensus", "pct1") if not str(r["consensus_source"]).startswith("vendor") else "vendor"
            link = self.wayback(r["entity"], r["quarter"], r["consensus_source"])
            if link and cons != "vendor":
                cons += f' <a class="src" href="{esc(link)}" rel="noopener">arch.</a>'
            row = [f"<b>{esc(r['entity'])}</b>", f"{METRIC[r['metric']][0]} <span class='u'>{unit}</span>",
                   self.R.cell(LIVE, w, "frozen_at", "date"),
                   self.lv(r, "p10"), f"<b>{self.lv(r, 'p50')}</b>", self.lv(r, "p90"),
                   self.lv(r, "actual", link=r["actual_source"]), f"<b>{self.lv(r, 'ape', 'pct1')}</b>", cons,
                   self.lv(r, "ape_guidance_mid", "pct1"), self.lv(r, "ape_seasonal_naive", "pct1"),
                   self.lv(r, "ape_ets", "pct1"), self.yn(LIVE, w, "in_80"), self.lv(r, "pit", "x2")]
            if extra_evidence:
                g = self.ledger.set_index("file").loc[r["file"]]
                row.append(self.R.cell(LEDGER, led, "lead_hours", "hours") if pd.notna(g["lead_hours"]) else "–")
                row.append(self.R.cell(LEDGER, led, "git_commit", "hex8") if isinstance(g["git_commit"], str) else "–")
            rows.append(row)
        head = ["Co.", "Metric", "Frozen", "p10", "p50", "p90", "Actual", "My error", "Consensus error", "Guidance",
                "Seas. naive", "ETS", f"{self.R.const('80%')} band", "PIT"]
        if extra_evidence:
            head += ["Lead (h)", "Git commit"]
        return table(head, rows, "num dense")

    # --- pages -------------------------------------------------------------------------------------
    def page_index(self):
        R, s = self.R, SUM
        hl = ("headline", "all")
        out = frontmatter("Appendix: forecast record", toc=False)
        out += ('<div class="hero">\n\nThe twins freeze a nowcast before every print, and the frozen files are scored against the first-reported figures. '
                'This appendix is that record: live scores, walk-forward backtests, pre-registered forecasts with Bitcoin timestamps, and the method. '
                'Unlike the rest of the site, every number on these pages is re-derived from a committed file at each build, and the build fails '
                'if any number cannot be traced.\n\n</div>\n\n')
        btr = ("backtest_all", "revenue")
        out += '<div class="grid grid-cols-3">\n'
        out += (f'<div class="card"><h3>Live record, headline</h3><p class="big">{self.sj(s, *hl, "n_forecasts", f="int")}'
                f' <span class="u">forecasts</span></p><p>{self.sj(s, *hl, "n_company_quarters", f="int")} company-quarters, '
                f'each committed to git before the print. Revenue: my error {self.sj(s, "headline", "revenue", "point", "ets", "mape_mine", f="pct1")}'
                f', ETS {self.sj(s, "headline", "revenue", "point", "ets", "mape_baseline", f="pct1")}. '
                f'{R.const("80%")} band caught {self.sj(s, *hl, "distribution", "coverage80", f="pct0")}.</p>'
                f'<p><a href="./track-record">Track record →</a></p></div>\n')
        out += (f'<div class="card"><h3>Walk-forward backtest, flagships</h3><p class="big">{self.sj(SUMBT, *btr, "n_forecasts", f="int")}'
                f' <span class="u">revenue forecasts</span></p><p>Against consensus: {self.sj(SUMBT, *btr, "point", "consensus", "beats", f="int")}'
                f' wins, {self.sj(SUMBT, *btr, "point", "consensus", "loses", f="int")} losses, pooled skill '
                f'{self.sj(SUMBT, *btr, "point", "consensus", "skill_pooled", f="skill")}. Diebold–Mariano p = '
                f'{self.sj(SUMBT, *btr, "direction", "diebold_mariano", "p_two_sided", f="x2")}: no significant edge.</p>'
                f'<p><a href="./backtests">Backtests →</a></p></div>\n')
        out += (f'<div class="card"><h3>Pre-registered, next prints</h3><p class="big">{R.jcount(MANIFEST, ["files"], {"track": "twin"}, exclude={"entity": "BABA"})}'
                f' <span class="u">frozen files</span></p><p>Hashed into a manifest on {R.json(MANIFEST, ["created_utc"], "date")}'
                + (f', timestamped in Bitcoin block {R.json(OTS, [Path(MANIFEST).name, "height"], "int")}'
                   if json.loads((ROOT / OTS).read_text()).get(Path(MANIFEST).name, {}).get("status") == "VERIFIED" else "")
                + '. They will be scored against the first-reported actuals, whatever the result.</p>'
                f'<p><a href="./preregistered">Files and proofs →</a></p></div>\n')
        out += "</div>\n\n"
        out += "## What the record does and does not show\n\n"
        out += (f"- **Edge over consensus is not established.** In the backtest, direction vs consensus was right "
                f"{self.sj(SUMBT, *btr, 'direction', 'hits', f='int')} of {self.sj(SUMBT, *btr, 'direction', 'n', f='int')} times "
                f"(one-sided p = {self.sj(SUMBT, *btr, 'direction', 'binom_p_one_sided', f='x2')}). The live record has "
                f"{self.sj(s, 'headline', 'revenue', 'point', 'consensus', 'n', f='int')} headline quarter with a public consensus capture, and lost it.\n")
        out += (f"- **It beats ETS and the guidance midpoint more often than not.** Backtest revenue: {self.sj(SUMBT, *btr, 'point', 'ets', 'beats', f='int')} wins and "
                f"{self.sj(SUMBT, *btr, 'point', 'ets', 'loses', f='int')} losses against ETS, "
                f"{self.sj(SUMBT, *btr, 'point', 'guidance_mid', 'beats', f='int')} and {self.sj(SUMBT, *btr, 'point', 'guidance_mid', 'loses', f='int')} against the guidance midpoint.\n")
        out += (f"- **Intervals are too narrow.** Backtest revenue landed inside the {R.const('80%')} band "
                f"{self.sj(SUMBT, *btr, 'distribution', 'coverage80', f='pct0')} of the time.\n")
        out += ("- **The backtest has hindsight.** The model structure was designed after the backtest quarters; only the data "
                "it sees is point-in-time. See [methodology](./methodology#hindsight).\n")
        out += "- **Every loss is shown.** Nothing is dropped or reclassified; superseded runs stay published with the reason.\n\n"
        out += "## Flagships\n\n<div class=\"grid grid-cols-3\">\n"
        for e in FLAGS:
            k = f"backtest_{e}"
            out += (f'<a class="card link" href="./record-{e.lower()}"><h3>{e} <span class="u">{esc(NAMES[e])}</span></h3>'
                    f'<p>Backtest revenue error {self.sj(SUMBT, k, "revenue", "point", "ets", "mape_mine", f="pct1")}; KPI '
                    f'{R.const("80%")} coverage {self.sj(SUMBT, k, "kpi", "distribution", "coverage80", f="pct0")}.</p>'
                    f'<p class="stance"><b>Stance:</b> {self.stance(e)}</p></a>\n')
        out += "</div>\n\n"
        out += self.provenance_note()
        return out

    def stance(self, e):
        p = CONTENT / "stances.csv"
        if p.exists():
            for row in csv.DictReader(p.open()):
                if row["ticker"] == e and row["stance"].strip():
                    return esc(row["stance"].strip())
        return "<i>Not yet written.</i>"

    def provenance_note(self):
        return ('\n<p class="prov">Every number on this page is generated from a committed file. Hover a number to see its '
                'source file; the full index with file hashes is <a href="./data/provenance.json" download>provenance.json</a>. '
                'The build fails if any number cannot be traced.</p>\n')

    def page_track(self):
        R = self.R
        out = frontmatter("Live track record")
        out += ("Forecasts frozen by the digital twin before each print, scored against first-reported actuals from SEC filings. "
                "Evidence class decides what counts (see [methodology](./methodology#evidence-classes)). "
                "Backtests are on a [separate page](./backtests) and never mixed in.\n\n")
        live = self.live[self.live["role"] == "scored"] if "role" in self.live else self.live
        hl = live[live["headline"]]
        out += "## Headline: committed to git before the print\n\n"
        out += self.live_rows(hl)
        out += ("\n<p class='fn'>Error = |p50 − actual| / actual. Consensus error is shown only where a public capture "
                "predates the forecast; the consensus level itself is not reproduced, follow the archived link. "
                "Consensus is not compared with GAAP EPS (R7).</p>\n\n")
        for fam in ("revenue", "kpi", "eps"):
            d = json.loads((ROOT / SUM).read_text())["headline"].get(fam)
            if not d or not d["n_forecasts"]:
                continue
            out += f"### {FAMILY[fam]}\n\n" + self.family_table(SUM, "headline", fam) + "\n\n" + self.dist_line(SUM, "headline", fam) + "\n\n"
        out += "## Appendix A: official forecasts with file-time evidence only\n\n"
        out += ("Not in the headline statistics: the only proof these predate the print is the file's own timestamp (R1). "
                "Shown in full, including the misses.\n\n")
        a = live[live["official"] & ~live["headline"]]
        out += self.live_rows(a) + "\n\n"
        for fam in ("revenue", "eps"):
            out += f"### {FAMILY[fam]}\n\n" + self.family_table(SUM, "appendix_file_time_official", fam) + "\n\n" + \
                self.dist_line(SUM, "appendix_file_time_official", fam) + "\n\n"
        out += "## Appendix B: every pre-print freeze, superseded ones included\n\n"
        out += (f"{R.agg(LIVE, 'nunique', 'int', col='file')} frozen files. When a company-quarter has several freezes, "
                "the last one in the strongest evidence class is official (R2); the others are listed here, not dropped.\n\n")
        out += "<details><summary>Show all freezes</summary>\n\n" + self.live_rows(live) + "\n\n</details>\n\n"
        out += "## Calibration: where actuals fell in my distributions\n\n"
        out += ("PIT = the forecast distribution's probability below the actual. Well-calibrated forecasts give PIT values "
                "spread evenly; clustering near the ends means intervals that are too narrow. Live forecasts carry only "
                "p10/p50/p90, so CRPS and PIT use a two-piece normal fitted to those quantiles.\n\n")
        out += '```js\nconst live = FileAttachment("./data/live_pit.json").json();\n```\n\n'
        out += '```js\ndisplay(pitStrip(live.rows, {width}));\n```\n\n'
        out += "## Error attribution: which driver caused the revenue miss\n\n"
        out += self.attrib_table(ATT, self.live_attr_rows()) + "\n\n"
        out += self.provenance_note()
        return out

    def live_attr_rows(self):
        a = pd.read_parquet(ROOT / ATT)
        return a

    def attrib_table(self, file, a):
        rows = []
        for (f, ent, q), g in a.groupby(["file", "entity", "quarter"], sort=False):
            parts = []
            for _, r in g.iterrows():
                w = {"file": f, "driver": r["driver"]}
                parts.append(f"{DRIVER.get(r['driver'], esc(r['driver']))} {self.R.cell(file, w, 'contribution_to_error', 'mm')}")
            first = g.iloc[0]
            label = f"{esc(ent)} {self.R.cell(file, {'file': f, 'driver': first['driver']}, 'quarter', 'q')}"
            if file == ATT:
                label += f" <span class='u'>frozen {self.R.cell(LEDGER, {'file': f}, 'frozen_at_self', 'date')}</span>"
            rows.append([label, self.R.cell(file, {"file": f, "driver": first["driver"]}, "revenue_error", "mm"), "; ".join(parts)])
        return table(["Forecast", "Revenue error ($mm, fcst − actual)", "Shapley contribution by driver ($mm)"], rows, "num")

    def page_backtests(self):
        R = self.R
        any_pt = "data/backtests/GOOGL_2026-09-30.json"
        out = frontmatter("Walk-forward backtests")
        out += (f"Each flagship model re-run as of each of the last eight reported quarters, seeing only data that was public at the "
                f"as-of date. Labelled BACKTEST and scored separately from the live record.\n\n")
        out += "## Protocol\n\n"
        out += (f"- **As-of date:** {R.const('the print date (US/Eastern) − 7 days')}. Every input is clamped to what was knowable then; "
                f"reported company data counts only after its EDGAR acceptance.\n"
                f"- **Macro data:** rebuilt from ALFRED vintages as of that date (R8a), so later revisions are invisible.\n"
                f"- **Model:** the current approved twin graph {R.json(any_pt, ['graph'], 'str')}, the twin's own estimator: SVI, "
                f"{R.json(any_pt, ['steps'], 'int')} steps, {R.json(any_pt, ['restarts'], 'int')} restarts, seed {R.json(any_pt, ['seed'], 'int')}, "
                f"{R.jcount(any_pt, ['targets', 'revenue', 'samples'])} posterior samples. CRPS and PIT are exact from the samples.\n"
                f"- **Leakage tests** fail the build if any consumed input post-dates its as-of date (see [methodology](./methodology#leakage)).\n\n")
        out += "## Results (current version: v3)\n\n"
        for fam in ("revenue", "kpi"):
            out += f"### {FAMILY[fam]}, all flagships\n\n" + self.family_table(SUMBT, "backtest_all", fam) + "\n\n" + \
                self.dist_line(SUMBT, "backtest_all", fam) + "\n\n"
        out += "### By company\n\n"
        rows = []
        for e in FLAGS:
            for fam in ("revenue", "kpi"):
                k = (f"backtest_{e}", fam)
                d = json.loads((ROOT / SUMBT).read_text())[k[0]][fam]
                ets = d["point"]["ets"]
                rows.append([f'<a href="./record-{e.lower()}">{e}</a>', FAMILY[fam], self.sj(SUMBT, *k, "n_forecasts", f="int"),
                             self.sj(SUMBT, *k, "point", "ets", "mape_mine", f="pct1"),
                             self.sj(SUMBT, *k, "point", "ets", "mape_baseline", f="pct1"),
                             f'{self.sj(SUMBT, *k, "point", "ets", "beats", f="int")}–{self.sj(SUMBT, *k, "point", "ets", "loses", f="int")}',
                             self.sj(SUMBT, *k, "distribution", "coverage80", f="pct0"),
                             self.sj(SUMBT, *k, "distribution", "coverage50", f="pct0")])
        out += table(["Co.", "Family", "n", "My MAPE", "ETS MAPE", "W–L vs ETS", f"{R.const('80%')} cov.", f"{R.const('50%')} cov."], rows, "num") + "\n\n"
        out += "### Calibration\n\n"
        out += '```js\nconst bt = FileAttachment("./data/bt_pit.json").json();\n```\n\n'
        out += '```js\ndisplay(pitHist(bt.rows, {width}));\n```\n\n'
        out += "## Every quarter with a public consensus capture\n\n"
        out += ("Consensus comes from archived public pages captured before the as-of date. The consensus level is not reproduced here; "
                "each row links to the archived page.\n\n")
        rows = []
        c = self.bt[self.bt["ape_consensus"].notna()]
        for _, r in c.iterrows():
            w = {"entity": r["entity"], "quarter": r["quarter"], "metric": r["metric"]}
            win = r["ape"] < r["ape_consensus"]
            link = self.wayback(r["entity"], r["quarter"], r["consensus_source"])
            rows.append([f"<b>{esc(r['entity'])}</b>", self.bv(r, "quarter", "q"), METRIC[r["metric"]][0],
                         self.bv(r, "ape", "pct1"), self.bv(r, "ape_consensus", "pct1"),
                         '<span class="ok">mine</span>' if win else '<span class="miss">consensus</span>',
                         ("hit" if r["direction_hit"] else "miss") if r["direction_hit"] is not None else "–",
                         self.bv(r, "excess_return", "spct1"),
                         f'<a class="src" href="{esc(link)}" rel="noopener">archived page</a>' if link else "–"])
        out += table(["Co.", "Quarter", "Metric", "My error", "Consensus error", "Closer", "Direction", "First-session excess return", "Source"], rows, "num") + "\n\n"
        out += "## Points that could not be run\n\n"
        rows = []
        for p in sorted((ROOT / "data/backtests").glob("*_????-??-??.json")):
            rec = json.loads(p.read_text())
            if rec.get("not_runnable"):
                rel = str(p.relative_to(ROOT))
                rows.append([esc(rec["entity"]), R.json(rel, ["quarter"], "q"), R.json(rel, ["as_of"], "date"),
                             "A required macro series (real disposable income) had not been published at the as-of date, so the "
                             "model has no data for the latest quarters. Recorded as not runnable rather than filled with later data."])
        out += table(["Co.", "Quarter", "As-of", "Reason"], rows) + "\n\n"
        out += "## Version history\n\n"
        out += self.versions() + "\n\n"
        out += '<h2 id="hindsight">Hindsight register</h2>\n\n'
        out += (f"The model structure and priors were designed in {R.const('Oct–Nov 2026')}, after the backtest quarters. "
                "The register lists every ontology object whose text cites a dated fact later than the earliest as-of date, so a reader can judge "
                f"how much the structure knew. Objects listed: META {R.agg(HR, 'count', 'int', where={'entity': 'META'})}, "
                f"GOOGL {R.agg(HR, 'count', 'int', where={'entity': 'GOOGL'})}, DASH {R.agg(HR, 'count', 'int', where={'entity': 'DASH'})} "
                "(<a href='./data/hindsight_register.csv' download>download the register</a>).\n\n")
        out += self.provenance_note()
        return out

    def versions(self):
        R = self.R
        out = table(["Version", "What changed", "Status"], [
            ["v1", "First run.", "Superseded: a leakage test failed (partial-month macro data, R8a). Every point re-run; v1 never scored."],
            ["v2", "Macro inputs rebuilt from ALFRED vintages (R8a).",
             "Superseded: the harness omitted the twin's observation-noise floor, so it was not running the live model (R9). Scores kept and shown below."],
            ["v3", "Noise floor applied, as the twin's own estimate does. No model change.", "<b>Current.</b>"]])
        out += ("\n\n<p class='fn'><b>Selection effect, disclosed.</b> The R9 bug was found because the v2 GOOGL results were bad. "
                "A bug that flattered the results might not have been looked for. All three flagships were re-run, whichever way it moved them.</p>\n\n")
        rows = []
        for fam in ("revenue", "kpi"):
            for lab, path, f in [("My MAPE", ("point", "ets", "mape_mine"), "pct1"),
                                 ("Wins vs ETS", ("point", "ets", "beats"), "int"),
                                 ("Losses vs ETS", ("point", "ets", "loses"), "int"),
                                 (f"{R.const('80%')} coverage", ("distribution", "coverage80"), "pct0")]:
                rows.append([FAMILY[fam], lab, self.sj(SUMBT2, "backtest_all", fam, *path, f=f),
                             self.sj(SUMBT, "backtest_all", fam, *path, f=f)])
        out += table(["Family", "Statistic", "v2 (superseded)", "v3 (current)"], rows, "num")
        return out

    def tearsheet(self, e):
        R = self.R
        out = frontmatter(f"{e}: forecast record")
        out += f'<div class="stancebox"><p>The scored record of the {e} twin\'s frozen forecasts. The current view is on the <a href="./{e.lower()}">{e} featured page</a>.</p></div>\n\n'
        # next print
        out += '<h2 id="next">Pre-registered forecast for the next print</h2>\n\n'
        q4 = self.pending(e)
        if not q4:
            out += "No pre-registered forecast for an unreported quarter yet.\n\n"
        if q4:
            mrel, idx, latest = q4[-1]
            rel = "prereg/frozen/" + Path(latest["path"]).name
            d = json.loads((ROOT / rel).read_text())
            rows = []
            for key, t in d["targets"].items():
                m, role = canonical(e, key)
                if role != "scored":
                    continue
                f = METRIC[m][2]
                rows.append([f"{METRIC[m][0]} <span class='u'>{METRIC[m][1]}</span>",
                             R.json(rel, ["targets", key, "p10"], f), f"<b>{R.json(rel, ['targets', key, 'p50'], f)}</b>",
                             R.json(rel, ["targets", key, "p90"], f)])
            out += (f"Quarter {R.json(rel, ['quarter'], 'q')}, frozen {R.json(mrel, ['files', idx, 'frozen_at_self'], 'date')}. "
                    f"File hash {R.json(mrel, ['files', idx, 'sha256'], 'hex12')}… is in the manifest timestamped with OpenTimestamps on "
                    f"{R.json(mrel, ['created_utc'], 'date')}"
                    + ("; there are several freezes for this quarter, and the last one before the print will be official (R2)"
                       if len(q4) > 1 else "") + ".\n\n")
            out += table(["Metric", "p10", "p50", "p90"], rows, "num") + "\n\n"
        # live
        out += "## Live record\n\n"
        lv = self.live[(self.live["entity"] == e) & self.live["metric"].isin(SCORED_FLAG[e])]
        for q in sorted(set(lv["quarter"]), reverse=True):
            lq = lv[lv["quarter"] == q]
            off = lq[lq["official"]]
            if not len(off):
                continue
            r0 = off.iloc[0]
            out += (f"### {self.R.cell(LIVE, {'file': r0['file'], 'metric': r0['metric']}, 'quarter', 'q')}\n\n"
                    f"Official forecast, evidence class **{esc(r0['evidence_class'])}**"
                    + (" (counts toward the headline record)." if r0["headline"] else " (appendix only: file-time evidence).") + "\n\n")
            out += self.live_rows(off) + "\n\n"
            if len(lq) > len(off):
                out += "<details><summary>Earlier freezes for the same quarter</summary>\n\n" + self.live_rows(lq[~lq["official"]]) + "\n\n</details>\n\n"
        # backtest
        out += "## Backtest: eight quarters, point-in-time\n\n"
        out += (f"Bands are p10–p90 of the posterior; the dot inside is the p50; the black mark is the first-reported actual. "
                f"The last column is the pre-registered forecast, not yet reported.\n\n")
        out += f'```js\nconst bt = FileAttachment("./data/bt_{e}.json").json();\n```\n\n'
        out += '```js\ndisplay(fanCharts(bt.rows, {width}));\n```\n\n'
        out += self.metric_summary(e) + "\n\n"
        out += "### Every backtest quarter\n\n"
        out += self.bt_quarter_table(e) + "\n\n"
        out += "### Misses: actual outside the p10–p90 band\n\n" + self.misses(e) + "\n\n"
        out += "### What drove the revenue error\n\n"
        out += ("Shapley decomposition of each revenue error over the model's revenue identity. "
                "Positive = the driver pushed my forecast above the actual.\n\n")
        out += f'```js\nconst at = FileAttachment("./data/attr_{e}.json").json();\n```\n\n'
        out += '```js\ndisplay(attribBars(at.rows, {width}));\n```\n\n'
        out += "### Model change history\n\n"
        rows = []
        for m in SCORED_FLAG[e]:
            if m == "eps_diluted":
                continue
            w = {"entity": e, "metric": m}
            if not len(self.bt[(self.bt.entity == e) & (self.bt.metric == m)]):
                continue
            rows.append([METRIC[m][0], R.agg(BT2, "mean", "pct1", where=w, col="ape"), R.agg(BT, "mean", "pct1", where=w, col="ape"),
                         f"{R.agg(BT2, 'count_true', 'int', where=w, col='in_80')} of {R.agg(BT2, 'count', 'int', where=w)}",
                         f"{R.agg(BT, 'count_true', 'int', where=w, col='in_80')} of {R.agg(BT, 'count', 'int', where=w)}"])
        out += ("v2 was superseded because the backtest harness skipped the twin's observation-noise floor (R9); "
                "v3 applies it, with no other change. See [backtests](./backtests#version-history).\n\n")
        out += table(["Metric", "MAPE v2", "MAPE v3", f"In {R.const('80%')} band v2", f"In {R.const('80%')} band v3"], rows, "num") + "\n\n"
        out += (f"Hindsight register: {R.agg(HR, 'count', 'int', where={'entity': e})} {e} ontology objects cite facts dated after the earliest "
                "as-of date (<a href='./data/hindsight_register.csv' download>register</a>).\n\n")
        out += self.provenance_note()
        return out

    def metric_summary(self, e):
        R = self.R
        rows = []
        for m in SCORED_FLAG[e]:
            w = {"entity": e, "metric": m}
            if not len(self.bt[(self.bt.entity == e) & (self.bt.metric == m)]):
                continue
            cells = [f"{METRIC[m][0]} <span class='u'>{METRIC[m][1]}</span>", R.agg(BT, "count", "int", where=w),
                     f"<b>{R.agg(BT, 'mean', 'pct1', where=w, col='ape')}</b>"]
            for b in ("consensus", "guidance_mid", "ets"):
                n = len(self.bt[(self.bt.entity == e) & (self.bt.metric == m) & self.bt[f"ape_{b}"].notna()])
                if not n:
                    cells.append('<span class="na">–</span>')
                    continue
                cells.append(f"{R.agg(BT, 'count_cmp', 'int', where=w, a='ape', b=f'ape_{b}')}–"
                             f"{R.agg(BT, 'count_cmp', 'int', where=w, a=f'ape_{b}', b='ape')}")
            cells.append(f"{R.agg(BT, 'count_true', 'int', where=w, col='in_80')} of {R.agg(BT, 'count', 'int', where=w)}")
            rows.append(cells)
        return table(["Metric", "n", "My MAPE", "W–L vs consensus", "W–L vs guidance", "W–L vs ETS", f"In {R.const('80%')} band"], rows, "num")

    def bt_quarter_table(self, e):
        rows = []
        d = self.bt[(self.bt["entity"] == e)].sort_values(["metric", "quarter"])
        for _, r in d.iterrows():
            w = {"entity": e, "quarter": r["quarter"], "metric": r["metric"]}
            rows.append([METRIC[r["metric"]][0], self.bv(r, "quarter", "q"), self.bv(r, "p10"), f"<b>{self.bv(r, 'p50')}</b>",
                         self.bv(r, "p90"), self.bv(r, "actual", link=r["actual_source"]),
                         self.R.expr(BT, w, "signed_err", "spct1"), self.bv(r, "ape_ets", "pct1"),
                         self.bv(r, "ape_guidance_mid", "pct1"), self.bv(r, "ape_consensus", "pct1"),
                         self.yn(BT, w, "in_80"), self.bv(r, "pit", "x2")])
        return "<details><summary>Show the table</summary>\n\n" + table(
            ["Metric", "Quarter", "p10", "p50", "p90", "Actual", "My error (signed)", "ETS error", "Guidance error", "Consensus error",
             "Band", "PIT"], rows, "num dense") + "\n\n</details>"

    def misses(self, e):
        d = self.bt[(self.bt["entity"] == e) & (self.bt["in_80"] == False)].sort_values(["metric", "quarter"])  # noqa: E712
        if not len(d):
            return "None."
        rows = []
        for _, r in d.iterrows():
            w = {"entity": e, "quarter": r["quarter"], "metric": r["metric"]}
            side = "below" if r["p50"] < r["actual"] else "above"
            rows.append([METRIC[r["metric"]][0], self.bv(r, "quarter", "q"), f"forecast {side} actual",
                         self.R.expr(BT, w, "signed_err", "spct1"), self.bv(r, "pit", "x2")])
        return table(["Metric", "Quarter", "Direction", "Signed error", "PIT"], rows, "num")

    def page_coverage(self):
        R = self.R
        out = frontmatter("Scored coverage")
        out += ("Every other company the twin covers, in lighter form: the official scored forecast for the last reported quarter "
                "(if any) and the pre-registered revenue forecast for the next one. Flagships have full tearsheets.\n\n")
        ents = sorted({x[2]["entity"] for x in self.prereg if x[2]["track"] == "twin"} | set(self.live["entity"]))
        ents = [x for x in ents if x not in FLAGS and x != "BABA"]
        out += '<div class="grid grid-cols-3 cards">\n'
        for e in ents:
            out += f'<div class="card"><h3>{esc(e)} <span class="u">{esc(NAMES.get(e, ""))}</span></h3>\n'
            out += f'<p class="stance"><b>Stance:</b> {self.stance(e)}</p>\n'
            off = self.live[(self.live["entity"] == e) & self.live["official"]]
            off = off[off["quarter"] == off["quarter"].max()] if len(off) else off
            if len(off):
                rows = []
                for _, r in off.iterrows():
                    w = {"file": r["file"], "metric": r["metric"]}
                    rows.append([METRIC[r["metric"]][0], self.lv(r, "p50"), self.lv(r, "actual", link=r["actual_source"]),
                                 self.lv(r, "ape", "pct1"), self.yn(LIVE, w, "in_80")])
                out += (f'<p class="k">Last reported: {self.R.cell(LIVE, {"file": off.iloc[0]["file"], "metric": off.iloc[0]["metric"]}, "quarter", "q")}'
                        f' · {esc(off.iloc[0]["evidence_class"])}</p>')
                out += table(["", "p50", "Actual", "Error", "Band"], rows, "num dense")
            q4 = self.pending(e)
            if q4:
                rel = "prereg/frozen/" + Path(q4[-1][2]["path"]).name
                d = json.loads((ROOT / rel).read_text())
                key = next((k for k in d["targets"] if canonical(e, k)[0] == "revenue"), None)
                no_sec = e in ("ANT", "ADMKT")
                if key and not no_sec:
                    out += (f'<p class="k">Pre-registered {R.json(rel, ["quarter"], "q")} revenue ($mm): '
                            f'{R.json(rel, ["targets", key, "p10"], "mm")} – <b>{R.json(rel, ["targets", key, "p50"], "mm")}</b> – '
                            f'{R.json(rel, ["targets", key, "p90"], "mm")} <span class="u">p10–p50–p90</span></p>')
                elif no_sec:
                    out += '<p class="k">Forecasts are frozen and hashed, but there is no SEC filing to score them against.</p>'
                else:
                    out += '<p class="k">Pre-registered, but revenue is not one of its frozen targets.</p>'
            out += "</div>\n"
        out += "</div>\n\n"
        out += self.provenance_note()
        return out

    def page_prereg(self):
        R = self.R
        st = json.loads((ROOT / OTS).read_text()) if (ROOT / OTS).exists() else {}
        out = frontmatter("Pre-registered forecasts")
        out += ("Forecasts for quarters that have not been reported yet. Each frozen file is committed, its SHA-256 hash goes into a "
                "manifest, and the manifest's hash is timestamped in the Bitcoin blockchain with OpenTimestamps. After the print, the "
                "forecast is scored against the first-reported actual, whatever the result. Anyone can check the timestamps with the "
                "files below; nothing here depends on trusting this site.\n\n")
        out += "## Manifests and their timestamps\n\n"
        rows = []
        for mp in sorted((ROOT / "prereg/manifests").glob("*.json")):
            rel, name = str(mp.relative_to(ROOT)), mp.name
            s_ = st.get(name, {})
            if s_.get("status") == "VERIFIED":
                proof = (f'<span class="ok">verified</span>: Bitcoin block {R.json(OTS, [name, "height"], "int")}, '
                         f'block time {R.json(OTS, [name, "block_time_utc"], "str")}')
                ev = R.json(OTS, [name, "evidence_utc"], "str")
            else:
                proof, ev = esc(s_.get("status", "not yet checked")).lower().replace("_", " "), "–"
            rows.append([f"<a href='./data/manifests/{name}' download>{R.json(rel, ['created_utc'], 'date')} manifest</a>",
                         R.json(rel, ["created_utc"], "str"), R.json(rel, ["n"], "int"), f"<span class='mono'>{R.filehash(rel)}</span>", proof, ev,
                         f"<a href='./data/manifests/{name}.ots' download>.ots proof</a>"])
        out += table(["Manifest", "Created (UTC)", "Files", "Manifest SHA-256 (prefix)", "OpenTimestamps", "Evidence time", "Proof"], rows) + "\n\n"
        out += ("<p class='fn'>Evidence time is the block's header time plus two hours, because header times can lag the true time; "
                "the buffer can only make a forecast look later. Pending calendar attestations are not counted. "
                "Verification compares the proof with the block's merkle root from two independent block explorers.</p>\n\n")
        out += "## Forecasts awaiting their print\n\n"
        rows = []
        for e in sorted({x[2]["entity"] for x in self.prereg if x[2]["track"] == "twin"}):
            for mrel, idx, f in self.pending(e):
                name = Path(f["path"]).name
                local = ROOT / "prereg/frozen" / name
                if not local.exists():
                    continue
                rel = str(local.relative_to(ROOT))
                d = json.loads(local.read_text())
                key = next((k for k in d["targets"] if canonical(e, k)[0] == "revenue"), None)
                sec = e not in ("ANT", "ADMKT")
                band = (f"{R.json(rel, ['targets', key, 'p10'], 'mm')} – <b>{R.json(rel, ['targets', key, 'p50'], 'mm')}</b> – "
                        f"{R.json(rel, ['targets', key, 'p90'], 'mm')}") if key and sec else '<span class="na">not scorable</span>' if not sec else "–"
                cap = self.capture(e)
                rows.append([f"<b>{esc(e)}</b>" + (f' <a href="./record-{e.lower()}">tearsheet</a>' if e in FLAGS else ""),
                             R.json(rel, ["quarter"], "q"), R.json(mrel, ["files", idx, "frozen_at_self"], "date"),
                             f"<span class='mono'>{R.json(mrel, ['files', idx, 'sha256'], 'hex12')}</span>", band, cap,
                             f"<a href='./data/frozen/{name}' download>file</a>"])
        out += table(["Co.", "Quarter", "Frozen", "File SHA-256 (prefix)", "Revenue p10 – p50 – p90 ($mm)", "Consensus capture", "Download"], rows, "num dense") + "\n\n"
        out += ("<p class='fn'>Where a company has several freezes for one quarter, all are listed; the last one before the print is "
                "official (R2). Consensus captures are Wayback Machine copies of the public estimates page, requested at registration so a "
                "pre-print baseline exists; the figure itself is not reproduced here.</p>\n\n")
        out += "## Check it yourself\n\n"
        out += ("<ol><li>Download a forecast file and its manifest. Compute the file's hash with <code>shasum -a 256 FILE</code> and "
                "find it in the manifest.</li><li>Download the manifest's proof and run <code>ots verify -f MANIFEST.json PROOF.ots</code> (downloaded names carry a short hash suffix, hence <code>-f</code>) with the "
                "<a href='https://opentimestamps.org' rel='noopener'>OpenTimestamps client</a>. It reports the Bitcoin block that commits "
                "to the manifest.</li><li>Compare that block's time with the company's results filing time on EDGAR.</li></ol>\n\n")
        out += self.provenance_note()
        return out

    def capture(self, e):
        p = ROOT / SPN
        if not p.exists():
            return "–"
        log = pd.read_csv(p, dtype=str, keep_default_na=False)
        c = log[(log["entity"] == e) & (log["page"] == "yahoo_analysis") & (log["capture"] != "")]
        if not len(c):
            return "–"
        url = c.iloc[-1]["capture"]
        return f'<a class="src" href="{esc(url)}" rel="noopener">archived {self.R.cell(SPN, {"capture": url}, "requested_utc", "date")}</a>'

    def page_method(self):
        R = self.R
        out = frontmatter("Methodology")
        out += ("How forecasts are frozen, timestamped, scored and backtested. The binding rules, in the order they were adopted, "
                "are in the <a href='./data/DECISIONS.txt' download>decision log</a>; each is dated, and none is edited after the fact.\n\n")
        out += '<h2 id="evidence-classes">Evidence classes</h2>\n\n'
        out += table(["Class", "What proves the forecast predates the print", "In headline scores?"], [
            ["Pre-print, verified", "Third-party timestamp: OpenTimestamps proof, public push, Wayback capture", "Yes"],
            ["Pre-print, git only", "A local git commit of the byte-identical file before the print", "Yes, labelled"],
            ["Pre-print, file time only", "Only the file's own timestamp", "No: appendix only"],
            ["Post-print", "Earliest evidence at or after the print", "Never scored"]]) + "\n\n"
        out += ("The print time is the earlier of the EDGAR acceptance of the results 8-K and the release's dateline. A forecast never moves to a "
                "stronger class after it enters the ledger. When a company-quarter has several freezes, the **last** in the strongest class is "
                "official; the rest are scored in an appendix (R2).\n\n")
        out += "## What is scored\n\n"
        out += ("- Revenue for every company, and GAAP diluted EPS where the frozen forecast has a GAAP EPS target.\n"
                "- Flagship KPIs: META advertising revenue and daily active people; GOOGL Search & other, Google Cloud and capex; "
                "DASH total orders, Marketplace GOV and adjusted EBITDA.\n"
                "- **Actuals as first reported, from primary sources only:** 10-Q/10-K XBRL and the earnings-release exhibit. Never from my own models.\n"
                "- **Baselines:** consensus (archived public page captured before the freeze), the company's guidance midpoint, seasonal naive "
                "(same quarter a year earlier) and ETS fitted only on actuals filed before the freeze.\n"
                f"- **Distribution scores:** coverage of the {R.const('80%')} and {R.const('50%')} central bands, CRPS, pinball loss and PIT.\n"
                "- **Direction:** did my forecast sit on the same side of consensus as the actual? Ties count as misses; the binomial test is one-sided; "
                "Diebold–Mariano runs only with at least ten observations.\n"
                "- **Market linkage:** sign of my variant vs consensus against the sign of the first-session excess return over SPY.\n"
                "- **Error attribution:** a Shapley decomposition of every flagship revenue error over the model's revenue identity, "
                "for every forecast, not only the misses.\n\n")
        out += "## Exclusions and rule changes, with dates\n\n"
        out += ("- **BABA is excluded** from all scoring, by decision before any actual was computed (R6).\n"
                "- **GAAP EPS is not compared with public EPS consensus** (R7): public consensus is mostly adjusted EPS. "
                "Adopted after a first scoring run; it removed one headline direction *hit*, so it does not flatter the record.\n"
                "- **Non-GAAP EPS is not scored** for any company until an extractor exists for all of them (R5).\n\n")
        out += '<h2 id="pre-registration">Pre-registration</h2>\n\n'
        out += (f"Every frozen forecast for a quarter not yet reported is committed, hashed into a manifest, and the manifest's hash is "
                f"timestamped with OpenTimestamps (only the hash leaves the machine). The current manifest was created "
                f"{R.json(MANIFEST, ['created_utc'], 'date')} and lists {R.json(MANIFEST, ['n'], 'int')} files; the twin-track files are "
                f"copied byte-for-byte into this site's repository and their hashes re-checked at every build. "
                "Each new manifest records the previous one's hash, so they form a chain. After a print, the forecast takes the strongest evidence class "
                "whose evidence predates it (R10), and the class is never changed afterwards. "
                "Files, proofs and verification status are on the [pre-registration page](./preregistered).\n\n")
        out += '<h2 id="leakage">Backtests and leakage controls</h2>\n\n'
        out += ("- The as-of date is a week before each print. Reported company data counts as known only after EDGAR shows the quarter printed; "
                "the store's own timestamps are not trusted (some rows were found stamped early, and they are removed and counted).\n"
                "- Macro data are rebuilt from ALFRED vintages as of the as-of date; months not yet published are dropped.\n"
                "- Automated tests fail the build if any consumed input post-dates the as-of date, if the target quarter's own figures were visible, "
                "if any reported row predates its EDGAR print, or if any macro value differs from its ALFRED vintage.\n"
                "- One test caught a leak on the first run (partial-month oil prices); the ALFRED rebuild exposed a second (income data not yet published). "
                "Both are fixed and the runs that contained them are superseded, not scored.\n\n")
        out += '<h2 id="hindsight">Hindsight</h2>\n\n'
        out += ("The backtest tests the estimator plus point-in-time data, **not** whether the model could have been designed in the past: "
                "its structure and priors were written after the backtest quarters. The [hindsight register](./backtests#hindsight) lists every "
                "model object that cites a later fact.\n\n")
        out += "## Data policy\n\n"
        out += ("- No raw transcripts, sell-side text or vendor data appear on this site. Where consensus is used, the score is shown and the archived "
                "public page is linked; the consensus figure itself is not reproduced.\n"
                "- Licensed vendor consensus, if added, is used only for scoring and never displayed. The build checks this.\n\n")
        out += "## Number provenance\n\n"
        out += ("Every number on every page is generated from a committed file: score tables, backtest outputs, the frozen forecasts and the "
                "manifest. Each displayed number records its source file, the file's SHA-256 and how to find the value in it. The build re-reads "
                "every number from its file and fails if any differs, if a file changed, or if any digit on a page is not traced. "
                "Chart data files carry the hashes of their inputs and are regenerated and compared at every build. "
                "The full index is <a href='./data/provenance.json' download>provenance.json</a>.\n\n")
        return out

    # --- chart data --------------------------------------------------------------------------------
    def charts(self) -> dict[str, dict]:
        out = {}
        for e in FLAGS:
            d = self.bt[self.bt["entity"] == e]
            rows = [{"metric": METRIC[r.metric][0], "unit": METRIC[r.metric][1], "quarter": r.quarter, "p10": r.p10, "p50": r.p50,
                     "p90": r.p90, "actual": r.actual, "in_80": bool(r.in_80), "kind": "backtest"} for r in d.itertuples()]
            q4 = self.pending(e)
            inputs = [BT]
            if q4:
                rel = "prereg/frozen/" + Path(q4[-1][2]["path"]).name
                inputs.append(rel)
                fz = json.loads((ROOT / rel).read_text())
                for key, t in fz["targets"].items():
                    m, role = canonical(e, key)
                    if role == "scored" and m in set(d["metric"]):
                        rows.append({"metric": METRIC[m][0], "unit": METRIC[m][1], "quarter": fz["quarter"], "p10": t["p10"],
                                     "p50": t["p50"], "p90": t["p90"], "actual": None, "in_80": None, "kind": "pre-registered"})
            out[f"bt_{e}.json"] = chart_file(f"bt_{e}", rows, inputs, "fsite.site.gen:Site.charts")
            a = pd.read_parquet(ROOT / ATTBT)
            a = a[a["entity"] == e]
            out[f"attr_{e}.json"] = chart_file(f"attr_{e}", [{"quarter": r.quarter, "driver": DRIVER.get(r.driver, r.driver),
                                                              "contribution": r.contribution_to_error, "revenue_error": r.revenue_error}
                                                             for r in a.itertuples()], [ATTBT], "fsite.site.gen:Site.charts")
        out["bt_pit.json"] = chart_file("bt_pit", [{"entity": r.entity, "metric": METRIC[r.metric][0], "quarter": r.quarter, "pit": r.pit}
                                                   for r in self.bt.itertuples()], [BT], "fsite.site.gen:Site.charts")
        lv = self.live[self.live["official"]]
        out["live_pit.json"] = chart_file("live_pit", [{"entity": r.entity, "metric": METRIC[r.metric][0], "pit": r.pit,
                                                        "set": "headline" if r.headline else "appendix (file time)"}
                                                       for r in lv.itertuples()], [LIVE], "fsite.site.gen:Site.charts")
        return out

    # --- write everything --------------------------------------------------------------------------
    def write(self):
        pages = {"record.md": self.page_index(), "track-record.md": self.page_track(), "backtests.md": self.page_backtests(),
                 "record-coverage.md": self.page_coverage(), "methodology.md": self.page_method(), "preregistered.md": self.page_prereg()}
        for e in FLAGS:
            pages[f"record-{e.lower()}.md"] = self.tearsheet(e)
        from .showcase import Showcase
        pages.update(Showcase().pages())
        for old in SRC.glob("*.md"):
            if old.name not in pages:
                old.unlink()
        data = SRC / "data"
        if data.exists():
            shutil.rmtree(data)
        data.mkdir(parents=True)
        for name, text in pages.items():
            imports = ('```js\nimport {fanCharts, pitHist, pitStrip, attribBars} from "./components/charts.js";\n```\n\n'
                       if "```js" in text else "")
            if imports:
                text = re.sub(r"(---\n\n)", r"\1" + imports.replace("\\", "\\\\"), text, count=1)
            (SRC / name).write_text(text)
        for name, obj in self.charts().items():
            (data / name).write_text(json.dumps(obj, default=str))
        shutil.copy(ROOT / HR, data / "hindsight_register.csv")
        shutil.copy(ROOT / DEC, data / "DECISIONS.txt")
        (data / "manifests").mkdir()
        for mp in (ROOT / "prereg/manifests").glob("*.json*"):
            shutil.copy(mp, data / "manifests" / mp.name)
        (data / "frozen").mkdir()
        for fp in (ROOT / "prereg/frozen").glob("*.json"):
            shutil.copy(fp, data / "frozen" / fp.name)
        models = SRC / "models"
        if models.exists():
            shutil.rmtree(models)
        shutil.copytree(ROOT / "published" / "models", models)
        self.R.dump(data / "provenance.json")
        return pages


def generate():
    s = Site()
    pages = s.write()
    return s, pages


if __name__ == "__main__":
    s, pages = generate()
    print(len(pages), "pages,", len(s.R.items), "traced numbers")
