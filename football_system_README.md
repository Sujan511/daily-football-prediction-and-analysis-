# Daily football data system

## Open the dashboard

Download `football_daily_dashboard.html` and open it in a browser. Use the
country and league filters to explore the snapshot. To display another
compatible snapshot, choose its `football_daily_data.json` in the file picker
inside the dashboard. The page works offline and does not update itself.

The CSVs contain standings, fixtures, match analysis, league statistics and
quality details. The JSON contains the same datasets. The separate match
analysis report explains the calculations and coverage.

## Read the data carefully

- All kickoff times use Bangladesh time (UTC+06:00).
- Sources cover only part of world football. Source snapshots can be stale,
  incomplete or disagree; status can change. Tables from different sources
  are not merged and may overlap.
- Season labels and some positions, fixtures or historical samples may be
  unavailable. See `football_data_quality.csv`. Earlier snapshots are
  explicitly labelled; a last-result date is not the time data were fetched.
- Over 0.5, 1.5, 2.5 and BTTS values are **competition-wide historical
  frequencies**, not calibrated or team-specific forecasts. The same base
  rate applies to matches sharing a sample, and some samples combine groups.
  A rate is blank when the required count is unavailable. No estimate is
  supplied for fixtures already started or whose status is uncertain.

## Request a fresh snapshot

`football_daily_refresh.py` starts a **new AI-assisted** Node Mantis Cloud
task, then downloads the returned files into a new timestamped folder. The
task cannot see the previous local data; verify its output and quality report.
It is not a deterministic data feed and has not been tested with a live API
key. This terminal does not schedule or repeat tasks.

On a computer with Python 3.9+ and timezone data:

1. Set `NODEMANTIS_API_KEY` in your environment. Keep the key private.
2. Run `python football_daily_refresh.py --dry-run` to inspect the task without
   calling the API.
3. Run `python football_daily_refresh.py` to request a fresh snapshot.

The task uses account credit. See the
[Cloud API documentation](https://nodemantis.com/docs/cloud) and
[pricing](https://nodemantis.com/pricing). If a returned file is missing, the
script reports it instead of inventing it.
