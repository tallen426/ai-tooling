# Vendor consensus slot (BBG / FactSet)

Drop `consensus.csv` here with columns:

`ticker,quarter_end,metric,value,basis,as_of_utc,source,n_estimates`

- `metric`: revenue | eps_diluted | orders | marketplace_gov | adj_ebitda | ad_revenue | dap | search_revenue | cloud_revenue | capex
- `value`: $mm for amounts, $ for EPS, millions for DAP and orders. Same units as data/warehouse/actuals.parquet.
- `basis`: GAAP | adjusted. GAAP EPS is compared only with GAAP-basis consensus (R7).
- `as_of_utc`: the consensus date, e.g. BBG BEst or FactSet history as of the day before the print. Only values strictly before the forecast's freeze time are used.

This file is git-ignored. Vendor values are used for scoring but never displayed on the site.
