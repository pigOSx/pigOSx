#!/usr/bin/env python3
"""Generate one complete, reproducible content edition from the approved canon."""
import argparse
import datetime as dt
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"pigzone32/src"))
import core
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--date",type=dt.date.fromisoformat,default=dt.datetime.now(dt.timezone.utc).date())
    args=p.parse_args()
    folder=ROOT/"pigzone32/content"
    feed=core.build_feed(core.read_json(folder/"canon.json"),args.date)
    core.write_json(folder/"live.json",feed)
    print("Édition",feed["edition"],"— registre",feed["canon"]["revision"],"—",len(feed["daily"]),"rapports")
if __name__=="__main__":main()
