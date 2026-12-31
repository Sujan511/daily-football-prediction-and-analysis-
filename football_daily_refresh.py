#!/usr/bin/env python3
"""Request a fresh daily football dataset from the Node Mantis Cloud API.

Requires NODEMANTIS_API_KEY. The cloud task uses account credit. It runs in a
fresh workspace; it cannot see this computer's earlier files. See --dry-run.
"""
import argparse
import datetime as dt
import json
import os
from pathlib import Path
import sys
import time
import urllib.error
import urllib.request
import uuid
from zoneinfo import ZoneInfo

API = "https://api.nodemantis.com/v1/run"
EXPECTED = (
    "football_daily_standings.csv", "football_daily_fixtures.csv",
    "football_daily_analysis.csv", "football_league_statistics.csv",
    "football_data_quality.csv", "football_daily_data.json",
    "football_daily_dashboard.html", "football_match_analysis_report.md",
)
PROMPT = """Build a fresh daily football dataset for the current date in Asia/Dhaka.
Use public sources and disclose their URLs, timestamps, omissions and limits.
Collect available league tables, every displayed team and position, and daily
fixtures including status. Link each fixture only to its correct competition.
For future scheduled matches, calculate Over 0.5, Over 1.5, Over 2.5 and BTTS
using source-reported historical match counts divided by the sample size.
Label these competition-wide historical frequencies, not team-specific,
calibrated forecasts or guarantees. Record sample counts and sample dates;
do not calculate where the source counts cannot be verified. Do not use later
information as a pre-match estimate. Never invent a season, rank, status,
time, result or historical figure. Identify possible duplicate fixtures.

Save exactly these separate files, with UTF-8 CSV and JSON and no archive:
football_daily_standings.csv, football_daily_fixtures.csv,
football_daily_analysis.csv, football_league_statistics.csv,
football_data_quality.csv, football_daily_data.json,
football_daily_dashboard.html, football_match_analysis_report.md.
The JSON object must have metadata, standings, fixtures, analysis,
league_statistics and quality keys, with the last five as arrays.
Use these object keys so the supplied dashboard can also read the JSON:
metadata: date_bangladesh, generated_at_bangladesh, timezone, warning.
standings: competition_id, country, league, season, group, position, team,
played, points, points_note, goals_for, goals_against, source_date, source_url,
snapshot_kind, season_status.
fixtures: fixture_id, country, league, competition_id, season, league_group,
kickoff_bangladesh, status, home_team, away_team, home_position, home_points,
away_position, away_points, standings_link_status, fixture_url,
additional_fixture_urls, standings_source_url, source_index_label, notes.
analysis: fixture_id, country, league, kickoff_bangladesh, home_team, away_team,
status, over_05_pct, over_15_pct, over_25_pct, btts_pct, sample_matches,
sample_start, sample_as_of, method, stats_source_url, analysis_status.
quality: metric, value, detail, source_url. Use null for unknown numeric values.
Create a self-contained, offline HTML dashboard with country and league
dropdowns and a way to load that JSON. Include source URLs, missing values,
as-of dates and validation warnings in the files. The separate report must
describe the method, limits and match-by-match analysis. Do not claim worldwide
completeness. Report any failed source or missing required data honestly.
"""


def post(payload, key, request_id=None):
    headers = {"Authorization": "Bearer " + key, "Content-Type": "application/json"}
    if request_id:
        headers["Idempotency-Key"] = request_id
    request = urllib.request.Request(
        API, json.dumps(payload).encode("utf-8"), headers, method="POST"
    )
    try:
        with urllib.request.urlopen(request, timeout=70) as response:
            return response.status, dict(response.headers), json.load(response)
    except urllib.error.HTTPError as exc:
        if exc.code in (429, 503):
            return exc.code, dict(exc.headers), {}
        # Avoid printing any request headers or secrets.
        raise RuntimeError(f"Cloud API returned HTTP {exc.code}") from exc


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true", help="Print the task; make no API call.")
    args = parser.parse_args()
    if args.dry_run:
        print(PROMPT)
        return
    key = os.environ.get("NODEMANTIS_API_KEY")
    if not key:
        raise RuntimeError("Set NODEMANTIS_API_KEY in your environment first.")
    request_id = str(uuid.uuid4())
    payload = {"prompt": PROMPT}
    deadline = time.monotonic() + 7200
    run_id = None
    while time.monotonic() < deadline:
        status, headers, response = post(payload, key, request_id if not run_id else None)
        if status in (429, 503):
            time.sleep(max(1, int(headers.get("Retry-After", "10"))))
            continue
        if status == 200:
            break
        if status != 202 or not response.get("run_id"):
            raise RuntimeError("Cloud API did not return a completed result or a run ID.")
        run_id = response["run_id"]
        print("Task running:", run_id, flush=True)
        payload = {"run_id": run_id}
        time.sleep(max(1, int(headers.get("Retry-After", "10"))))
    else:
        raise RuntimeError("Timed out waiting for the task. Keep the run ID to recover it.")

    stamp = dt.datetime.now(ZoneInfo("Asia/Dhaka")).strftime("%Y%m%d_%H%M%S")
    out = Path("football_daily_" + stamp)
    out.mkdir(exist_ok=False)
    downloaded = []
    for item in response.get("files", []):
        name, url = item.get("name", ""), item.get("url", "")
        if name not in EXPECTED or not url.startswith("https://"):
            continue
        with urllib.request.urlopen(url, timeout=120) as remote, (out / name).open("wb") as target:
            while True:
                chunk = remote.read(1024 * 1024)
                if not chunk:
                    break
                target.write(chunk)
        downloaded.append(name)
    print("Downloaded", len(downloaded), "files to", out)
    missing = [name for name in EXPECTED if name not in downloaded]
    if missing:
        print("Missing expected files:", ", ".join(missing), file=sys.stderr)
        print("Review the cloud run's result and quality report.", file=sys.stderr)
        sys.exit(2)
    print("Open football_daily_dashboard.html in your browser.")


if __name__ == "__main__":
    try:
        main()
    except (RuntimeError, urllib.error.URLError, OSError, ValueError) as error:
        print("Refresh failed:", error, file=sys.stderr)
        sys.exit(1)
