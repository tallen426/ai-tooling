"""The showcase pages: home, the research stack, the coverage universe and the three featured theses.

These pages present tooling and views, not the scored record, so the strict number-tracing gate does not apply to them
(it applies to the appendix pages; see check.py). Their numbers come from published/ (twin snapshots, workbooks and
published/theses.json, which records sources and draft assumptions).
"""
from __future__ import annotations

import html
import json

from .prov import ROOT

PUB = ROOT / "published"
OWNER = "Thomas Allen"
EMAIL = "tmallen426@gmail.com"

SECTORS = [
    ("Advertising and social", ["META", "GOOGL", "PINS", "RDDT", "TTD", "APP", "U", "ADMKT"]),
    ("Marketplaces and commerce", ["DASH", "UBER", "CART", "AMZN", "SHOP", "MELI", "BABA", "WMT", "COST", "TOST"]),
    ("Travel", ["ABNB", "BKNG", "EXPE"]),
    ("Platforms, media and AI", ["AAPL", "MSFT", "NFLX", "RBLX", "ANT"]),
]
NAMES = {"META": "Meta Platforms", "GOOGL": "Alphabet", "PINS": "Pinterest", "RDDT": "Reddit", "TTD": "The Trade Desk", "APP": "AppLovin",
         "U": "Unity Software", "ADMKT": "US advertising market", "DASH": "DoorDash", "UBER": "Uber Technologies", "CART": "Maplebear (Instacart)",
         "AMZN": "Amazon", "SHOP": "Shopify", "MELI": "MercadoLibre", "BABA": "Alibaba", "WMT": "Walmart", "COST": "Costco", "TOST": "Toast",
         "ABNB": "Airbnb", "BKNG": "Booking Holdings", "EXPE": "Expedia Group", "AAPL": "Apple", "MSFT": "Microsoft", "NFLX": "Netflix",
         "RBLX": "Roblox", "ANT": "Anthropic (private)"}
# Twins that exist (published on claude.ai) but have no hosted snapshot yet.
TWIN_ELSEWHERE: set[str] = set()  # built but not hosted here; empty since the sync15 bundle (all 26 hosted)
FLAGS = ("META", "GOOGL", "DASH")
FLAG_TITLE = {"META": "The ad engine is compounding", "GOOGL": "Deceleration, not impairment",
              "DASH": "A defensible marketplace, under-monetised"}
BASIS = {"D": "Disclosed", "T": "Twin", "M": "Model", "A": "Draft assumption", "C": "Calculated"}


def esc(s) -> str:
    return html.escape(str(s))


def fm(title: str, toc: bool = False, h1: bool = True) -> str:
    return f"---\ntitle: {json.dumps(title)}\ntoc: {str(toc).lower()}\n---\n\n" + (f"# {title}\n\n" if h1 else "")


def tabs_of(t: str) -> list[tuple[str, str]]:
    import re
    p = PUB / "twins" / t.lower() / "page.html"
    if not p.exists():
        return []
    seen, out = set(), []
    for k, v in re.findall(r'class="tw-tab[^"]*"[^>]*data-page="([^"]+)"[^>]*>([^<]+)', p.read_text()):
        if k not in seen:
            seen.add(k)
            out.append((k, html.unescape(v)))
    return out


def basis_chip(b: str) -> str:
    parts = b.split("/")
    return " ".join(f'<span class="chip b{p}" title="{esc(BASIS.get(p, p))}">{esc(BASIS.get(p, p))}</span>' for p in parts)


class Showcase:
    def __init__(self):
        self.man = json.loads((PUB / "manifest.json").read_text())
        self.th = json.loads((PUB / "theses.json").read_text())

    def twin_url(self, t: str, tab: str | None = None) -> str | None:
        if t not in self.man["dashboards"]:
            return None
        return f"./twins/{t.lower()}/" + (f"#{tab}" if tab else "")

    def model_url(self, t: str) -> str | None:
        return f"./models/{t}_model.xlsx" if t in self.man["workbooks"] else None

    # ---------------------------------------------------------------------------------------------------------------
    def home(self) -> str:
        n_names = sum(len(v) for _, v in SECTORS)
        n_twins = len(set(self.man["dashboards"]) | TWIN_ELSEWHERE)
        n_models = len(self.man["workbooks"])
        out = fm(f"{OWNER} · TMT equity research", h1=False)
        out += f"""<div class="hero2">
<p class="kicker">TMT equity research · long/short</p>
<h1>From filings to a defensible view: faster, deeper, and with the uncertainty stated.</h1>
<p class="lede">I built a research stack that turns SEC filings into a sourced model, surveys the evidence for every driver, and runs each
company as a simulated <b>digital twin</b>: KPIs decomposed into the parts that move them, forecast as distributions, refreshed after every print.
The time saved goes into the judgment calls, and the views below show where those calls land.</p>
<p class="contact"><b>{OWNER}</b> · <a href="mailto:{EMAIL}">{EMAIL}</a></p>
</div>

<div class="flow">
<div class="step"><span class="n">1</span><h4>Filings</h4><p>10-K, 10-Q, 8-K releases and IR decks, point-in-time.</p></div>
<div class="step"><span class="n">2</span><h4>Model factory</h4><p>House-format workbook built from XBRL, tied out to the filings, every cell sourced.</p></div>
<div class="step"><span class="n">3</span><h4>Evidence survey</h4><p>Every forecast driver checked against filings, peers and alternative data, with ranges.</p></div>
<div class="step"><span class="n">4</span><h4>Digital twin</h4><p>KPIs decomposed into drivers and simulated: distributions, not plugs.</p></div>
<div class="step"><span class="n">5</span><h4>Dashboard</h4><p>Scenarios, sensitivities and signposts, refreshed after each print.</p></div>
<div class="step"><span class="n">6</span><h4>Recommendation</h4><p>A view stated in numbers, with the tell that would prove it wrong.</p></div>
</div>

<div class="grid grid-cols-3 stats">
<div class="card"><p class="big">{n_names}</p><p>names and markets under coverage, across advertising, marketplaces, travel, platforms and AI.</p></div>
<div class="card"><p class="big">{n_models}</p><p>forecast workbooks, downloadable, built from SEC and company disclosures only.</p></div>
<div class="card"><p class="big">{n_twins}</p><p>digital twins, including a private company (Anthropic) and the US advertising market.</p></div>
</div>

## What the stack changes

- **Time to understanding.** A new name goes from filings to a tied-out historical model and a first driver tree without hand-keying a statement, so the time goes to the business rather than the spreadsheet.
- **Depth.** Revenue is not a growth rate typed into a cell. Meta's ad revenue is users × time × ad load × click-through × conversion × value per conversion; Alphabet's Search is split by AI surface; DoorDash's GOV per order is built from basket, fees and mix. Each part has its own evidence and its own uncertainty.
- **Rigor.** Forecasts are simulated, so every view comes with a range and with the specific reported number that would separate it from the base case. Nowcasts are frozen and scored after each print, including the misses.

## Featured views

<div class="grid grid-cols-3">
"""
        for t in FLAGS:
            h = self.th[t]["headline"]
            nums = "".join(f'<div class="kv"><span>{esc(x["label"])}</span><b>{esc(x["value"])}</b></div>' for x in h)
            out += (f'<a class="card link feat" href="./{t.lower()}"><p class="tick">{t} <span class="u">{esc(NAMES[t])}</span></p>'
                    f'<h3>{esc(FLAG_TITLE[t])}</h3>{nums}<p class="more">Thesis, numbers and signposts →</p></a>\n')
        out += "</div>\n\n"
        out += ('<p class="note2">Views are personal research and first drafts; assumptions marked <i>draft</i> are being refined. '
                'The <a href="./record">forecast record</a> (scored, pre-registered and timestamped) is kept as an appendix.</p>\n')
        return out

    # ---------------------------------------------------------------------------------------------------------------
    def stack(self) -> str:
        meta, googl, dash = (self.twin_url(t) for t in FLAGS)
        out = fm("How the stack works", toc=True)
        out += ('<p class="lede">Five tools, each replacing a slow manual step. Every section links to a live example from the featured names: '
                'open the dashboards, download the workbooks.</p>\n\n')
        out += f"""## 1. Model factory: filings to a sourced workbook

The historical model is built from SEC XBRL and the company's own releases, in one house format for every name: income statement,
cash flow, balance sheet, segments and approved KPIs, quarterly and annual, back to fiscal 2016 or the first year reported. Each line is
tied out against the filed totals, and every cell carries its source (filing, concept, page) in a SOURCES tab.

On top of the history sits a **DRIVERS** tab: the forecast method chosen per line (unit × price, cohort, guidance-anchored, ratio to a
parent), with base, bull and bear inputs and a note on the evidence behind each. Before each print the drivers are refreshed against the
new guidance.

<div class="btns"><a class="btn" href="{self.model_url('META')}" download>META workbook (.xlsx)</a><a class="btn" href="{self.model_url('GOOGL')}" download>GOOGL workbook</a><a class="btn" href="{self.model_url('DASH')}" download>DASH workbook</a><a class="btn ghost" href="./coverage">All {len(self.man['workbooks'])} workbooks →</a></div>

## 2. Evidence survey: every driver, every source

For each forecast driver, a survey pulls what is public: filings and calls, peers' disclosures, alternative data (card panels, ad-price
panels), industry sources. Each datapoint is graded, dated and linked, and the result is a range per driver set against
guidance. On Alphabet's Search alone the last survey graded 196 key datapoints across nine lanes; on Meta it built a ledger of every
disclosed AI ranking gain.

## 3. KPI decomposition: what actually moves the number

The twin breaks each reported KPI into the parts that move it, and estimates each part with its own evidence:

- **Meta ad revenue** = daily users × time spent × ad load × click-through × conversion × value per conversion, net of advertiser
  return thresholds. The <a href="{self.twin_url('META', 'ads')}">ads engine</a> shows each part's contribution to growth to 2030.
- **Alphabet Search** = commercial queries × paid clicks per query by surface (classic, AI Overviews, AI Mode, Gemini) × CPC, less
  traffic-acquisition cost. The <a href="{self.twin_url('GOOGL', 'tree')}">driver tree</a> holds the surface shares and ad loads.
- **DoorDash GOV** = orders × GOV per order, with the order built from basket size, fees, mix and new verticals. The
  <a href="{self.twin_url('DASH', 'unit')}">unit economics</a> tab shows what one order earns and where the take comes from.

## 4. Simulation: distributions, scenarios and deals

The twins are Bayesian (NumPyro on JAX): each driver has a prior from the evidence survey, the history updates it, and the forecast is
a set of simulated paths rather than a point. That makes the useful questions answerable directly:

- **Scenario worlds.** Meta's ads engine runs eight worlds (AI compounding, scaling plateau, agentic shift, downturn and others) and
  states when each would show up in reported data. <a href="{self.twin_url('META', 'ads')}">Open →</a>
- **Deal simulation.** DoorDash–Instacart is simulated across 200,000 paths: regulatory outcome and timing, synergies by source, financing
  and per-share accretion. <a href="{self.twin_url('DASH', 'deal')}">Open →</a>
- **Market-level twins.** The <a href="{self.twin_url('ADMKT')}">US advertising market twin</a> splits ad dollars by channel and owner
  and ranks the companies that capture them; the <a href="{self.twin_url('ANT')}">Anthropic twin</a> models a private company from capacity, pricing
  and disclosed financials.

## 5. Rigor: frozen forecasts and an honest record

Every quarter the twin's nowcast is frozen before the print, then scored against the first-reported figures, with what moved and why.
Forecasts for the next prints are hashed and timestamped in Bitcoin so their dates cannot be changed. The scored record, the backtests and
the pre-registered files are in the <a href="./record">appendix</a>: it shows intervals that were too narrow and no established edge over
consensus, alongside beating simple statistical baselines more often than not. It is there because the process matters more than any one call.

## The refresh loop

After each print: ingest the filing → score the frozen nowcast → re-estimate the twin → publish what moved → freeze the next nowcast →
refresh the workbook drivers.
"""
        return out

    # ---------------------------------------------------------------------------------------------------------------
    def coverage(self) -> str:
        out = fm("Coverage universe", toc=False)
        out += ('<p class="lede">Every covered name has a sourced forecast workbook and, for most, a digital twin. Workbooks are built from SEC '
                'and company disclosures only; twin dashboards are read-only copies of the live twins, including their comparisons with Street estimates.</p>\n\n')
        for sector, ticks in SECTORS:
            out += f"## {sector}\n\n"
            rows = []
            for t in ticks:
                d = self.man["dashboards"].get(t)
                w = self.man["workbooks"].get(t)
                name = f'<b>{t}</b> <span class="u">{esc(NAMES[t])}</span>' + (f' <a class="chip feat" href="./{t.lower()}">Featured view</a>' if t in FLAGS else "")
                model = f'<a href="./models/{t}_model.xlsx" download>.xlsx</a> <span class="u">{w["as_of"]}</span>' if w else '<span class="u">–</span>'
                if d:
                    twin = f'<a href="./twins/{t.lower()}/{"#nowcast" if d.get("missing_scripts") else ""}">Open twin →</a> <span class="u">{d["as_of"]}</span>'
                    inside = ", ".join(v for k, v in tabs_of(t) if k not in ("nowcast", "backtest", "evidence", "street"))
                elif t in TWIN_ELSEWHERE:
                    twin, inside = '<span class="u">Built; hosted copy in preparation</span>', ""
                else:
                    twin, inside = '<span class="u">–</span>', ""
                rows.append([name, model, twin, f'<span class="inside">{esc(inside)}</span>'])
            out += table(["Name", "Workbook", "Twin dashboard", "Inside the twin (beyond nowcast, backtest and evidence)"], rows, "cov") + "\n\n"
        out += ('<p class="note2">Workbook tabs: MODEL (history, tied to filings), DRIVERS (forecast methods and base / bull / bear inputs), '
                'SCENARIOS where built, FORECAST PLAN, GUIDANCE and SOURCES. Evidence and review tabs, which can quote third-party research, are not published.</p>\n')
        return out

    # ---------------------------------------------------------------------------------------------------------------
    def thesis(self, t: str) -> str:
        th = self.th[t]
        out = fm(f"{t} · {FLAG_TITLE[t]}", toc=True, h1=False)
        out += (f'<div class="thead"><p class="kicker">{t} · {esc(NAMES[t])} · featured view</p><h1>{esc(FLAG_TITLE[t])}</h1>'
                f'<div class="kvs">' + "".join(f'<div class="kv"><span>{esc(x["label"])}</span><b>{esc(x["value"])}</b></div>' for x in th["headline"]) +
                '</div><div class="btns">' + (f'<a class="btn" href="{self.twin_url(t)}">Open the {t} twin</a>' if self.twin_url(t) else "") +
                (f'<a class="btn ghost" href="{self.model_url(t)}" download>Download the workbook</a>' if self.model_url(t) else "") + "</div></div>\n\n")
        out += f'## The view\n\n<blockquote class="view">{esc(th["view"])}<footer>{OWNER}</footer></blockquote>\n\n'
        out += ('<p class="note2">How to read the numbers: each figure is tagged '
                + " ".join(basis_chip(k) for k in BASIS) +
                '. Draft assumptions are first-pass values chosen to fit the view and the evidence; they are listed under each pillar.</p>\n\n')
        for i, p in enumerate(th["pillars"], 1):
            out += f"## {i}. {p['title']}\n\n<p class='claim'>{esc(p['claim'])}</p>\n\n"
            rows = [[esc(f["label"]), f"<b>{esc(f['value'])}</b>", basis_chip(f["basis"]), f'<span class="u">{esc(f["src"])}</span>'] for f in p["figures"]]
            out += table(["", "Value", "Basis", "Source or method"], rows, "figs") + "\n\n"
            if p.get("comp_table"):
                rows = [[r["q"], pct(r["lap"]), f'{r["stack26"]:.2f}x', pct(r["engine"]), f"<b>{pct(r['thesis'])}</b>"] for r in p["comp_table"]]
                out += ("<p class='cap'>Search &amp; other growth by quarter of 2027: what each quarter laps, and the two paths</p>\n"
                        + table(["Quarter", "Growth lapped (2026)", "Two-year stack in 2026", "Twin engine", "Thesis"], rows, "figs num") + "\n\n")
            if p.get("margin_path"):
                rows = [[r["q"], pct(r["base"], 2), f"<b>{pct(r['thesis'], 2)}</b>"] for r in p["margin_path"]]
                out += ("<p class='cap'>Adjusted EBITDA as a share of GOV</p>\n"
                        + table(["Quarter", "Model base", "Thesis"], rows, "figs num") + "\n\n")
            if p.get("assumption"):
                out += f"<p class='assume'><b>Draft assumption.</b> {esc(p['assumption'])}</p>\n\n"
            out += f"<p class='sign'><b>Signpost.</b> {esc(p['signpost'])}</p>\n\n"
            tab, label = p["link"]
            if self.twin_url(t):
                out += f"<p class='go'><a href='{self.twin_url(t, tab)}'>{esc(label)} →</a></p>\n\n"
        if th.get("bridge"):
            out += ("## Where the growth comes from\n\nContribution of each driver to ad-revenue growth, Q4 26 to Q4 30 (log points), base case against "
                    "the thesis world. From the twin's ads engine.\n\n```js\nconst bridge = " + json.dumps(th["bridge"]) + ";\n"
                    "display(Plot.plot({marginLeft: 150, marginRight: 120, width, height: 380, fy: {label: null, domain: ['Base', 'AI compounding']}, x: {label: 'log points', grid: true}, "
                    "y: {label: null, domain: bridge.filter(d => d.world === 'Base').map(d => d.part)}, color: {domain: ['Base', 'AI compounding'], range: ['#9aa7b8', '#1f4e79']}, "
                    "marks: [Plot.barX(bridge, {x: 'value', y: 'part', fy: 'world', fill: 'world', tip: true}), Plot.ruleX([0])]}));\n```\n\n")
        out += "## Caveats\n\n" + "".join(f"- {esc(c)}\n" for c in th["caveats"]) + "\n"
        out += ('<p class="note2">Personal research, not investment advice. Company figures are from SEC filings and company releases; '
                'twin figures are model outputs with stated sources; no Street consensus is used on this page.</p>\n')
        return out

    def pages(self) -> dict[str, str]:
        p = {"index.md": self.home(), "stack.md": self.stack(), "coverage.md": self.coverage()}
        for t in FLAGS:
            p[f"{t.lower()}.md"] = self.thesis(t)
        return p


def pct(x, d=1):
    return f"{x * 100:.{d}f}%"


def table(head, rows, cls=""):
    th = "".join(f"<th>{h}</th>" for h in head)
    body = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows)
    return f'<div class="tw"><table class="{cls}"><thead><tr>{th}</tr></thead><tbody>{body}</tbody></table></div>'
