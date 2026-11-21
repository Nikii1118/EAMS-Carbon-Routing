#!/usr/bin/env python3
"""Fetch the LAST 24 HOURS of carbon intensity for the configured zones from the
Electricity Maps API (free personal tier).

The free tier only returns recent data, so this is NOT how the paper's
multi-month traces are obtained (use the free CSV datasets for that - see
data/README.md). It is useful to show the controller working on live signals
and to check zone keys.

    export ELECTRICITYMAPS_TOKEN=...      # from your Electricity Maps account
    python scripts/fetch_electricitymaps_api.py --config configs/real.yaml

Writes data/live/carbon_last24h_<timestamp>.csv.  Endpoint and field names
follow the public v3 API; if they change, adjust BASE_URL / parsing below.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parent.parent
BASE_URL = "https://api.electricitymap.org/v3/carbon-intensity/history?zone={zone}"


def fetch(zone: str, token: str) -> pd.Series:
    req = urllib.request.Request(BASE_URL.format(zone=zone), headers={"auth-token": token})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    rows = data.get("history", [])
    s = pd.Series({pd.Timestamp(x["datetime"]): x.get("carbonIntensity") for x in rows}, dtype=float)
    return s.sort_index()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="configs/real.yaml")
    a = ap.parse_args()
    token = os.environ.get("ELECTRICITYMAPS_TOKEN")
    if not token:
        sys.exit("Set ELECTRICITYMAPS_TOKEN first.")
    cfg = yaml.safe_load((ROOT / a.config).read_text())
    cols = {}
    for r in cfg["regions"]:
        try:
            cols[r["id"]] = fetch(r["zone"], token)
            print(f"  {r['id']:<14} {r['zone']:<12} {len(cols[r['id']])} points")
        except Exception as e:  # noqa: BLE001
            print(f"  {r['id']:<14} {r['zone']:<12} FAILED: {e}")
    if not cols:
        sys.exit("nothing fetched")
    df = pd.DataFrame(cols)
    df.index.name = "datetime_utc"
    out = ROOT / "data" / "live" / f"carbon_last24h_{datetime.now(timezone.utc):%Y%m%dT%H%MZ}.csv"
    out.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out)
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
