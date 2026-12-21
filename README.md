# GB Capacity Market Intelligence

Independent, reproducible analysis by Ahsan Bin Ahmed. A weekly snapshot tracker of the Great Britain Capacity Market, based on the NESO CMU register. Not affiliated with or endorsed by NESO.

## Baseline findings (2 December 2026)

- 18,207 register records, 17,041 non-secondary-trading records and 8,226 primary awards.
- T-4 original awards fell from 43.055 GW (2028/29) to 40.109 GW (2029/30), down 6.84%.
- T-1 original awards reached 7.102 GW in 2026/27.
- Existing original scheduled commitments for 2030/31 were 23.611 GW; 19.052 GW after excluding flagged agreements. Gas accounted for 9.671 GW and batteries 6.434 GW of the original scheduled total.
- Confirmed-entrant success across primary auctions was 76.731%; requiring positive awarded MW changed it to 76.487%. This is a sensitivity check, not a correction to the source.

## Methodology

The pipeline preserves legitimate repeated CMU and application IDs; excludes secondary trading from primary procurement; groups records by auction, delivery year and fuel; and retains unknown fuel labels. Success is successful confirmed entrants / confirmed entrants with known outcomes. Capacity recognition uses the ratio of summed de-rated MW to summed declared MW on valid paired confirmed entrant records. Zero denominators are undefined. Awards marked entry No remain in procurement totals, not confirmed-entry success rates.

Contractual schedules expand explicitly listed agreement years and repeat the original awarded MW per listed year. A second scenario excludes agreements marked terminated or with a non-empty suspension field, matching the original notebook. This is an unflagged scenario, not verified current net obligations. Future procurement can change technology shares. Sample size and missing classifications matter. Original cumulative awards across years are not current installed capacity; this analysis is descriptive, not forecast or evidence of causation.

## Source notebook

The original interview analysis notebook is included as a historical methodological reference, with execution outputs removed. It expects the 2 December 2026 CSV as `cmu_20261202.csv` in its working directory and retains original delivery-year cutoffs. Use the live update script for future snapshots.

## Run locally

Python 3.12 recommended.

```sh
pip install -r requirements.txt
python analysis/update.py
# Or reproduce the original baseline using the independently downloaded register:
python analysis/update.py --csv /path/to/cmu_20261202.csv --snapshot 2026-12-02
```

The refresh resolves NESO's current CMU CSV via its resource metadata and derives the date from the official filename. It validates the schema, award identifiers, T-4 application uniqueness, capacity totals and agreement-year uniqueness before publishing. Snapshots are archived by source date. An older snapshot cannot replace a newer one, and differing data for an already archived date requires review. Raw records (including contact fields) are never published.

## Latest validated refresh (16 December 2026)

18,209 records (+2 from 2 December), 1,168 secondary-trading records (+2), 17,041 primary records (unchanged), 8,227 primary awards (+1). The added successful confirmed entrant had zero recorded MW; the positive-MW success sensitivity remains 76.487%. Original primary awarded capacity changed by -0.005 MW net. Changes in aggregate counts do not establish individual record transitions. This comparison spans two weeks, not a single weekly interval.

## Dashboard

Open `docs/index.html` for an interactive browser dashboard with separate T-4 / primary-auction filters, delivery year, technology, procurement trends, technology mix, participation and success, weighted recognition ratios, forward commitments and quality checks. It has an embedded, clearly dated validated snapshot and reads the latest public aggregate from GitHub when available.

Enable GitHub Pages from the main branch's `/docs` folder. Embed the resulting dashboard on WordPress using a Custom HTML block:

```html
<iframe src="https://ahsanbinahmed.github.io/gb-capacity-market-tracker/" title="GB Capacity Market Intelligence dashboard" style="width:100%;height:2200px;border:0;" loading="lazy"></iframe>
```

The included workflow is configured for Thursdays at 09:23 UTC and manual runs. Live NESO retrieval was tested successfully for 16 December; the first successful GitHub Actions run is required to verify scheduled publication. If validation fails, the workflow stops and the last validated dashboard remains available.

## Source

NESO Capacity Market Unit (CMU) Register, https://www.neso.energy/data-portal/capacity-market-register/capacity_market_unit_cmu (weekly). Data used under the NESO Open Licence: https://www.neso.energy/data-portal/neso-open-licence. Source attribution and licence are retained on the dashboard.
