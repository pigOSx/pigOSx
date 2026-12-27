#!/usr/bin/env python3
"""Register a reviewed Caussens fictional post, with optional new characters."""
import argparse
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"pigzone32/src"))
import core
def register(canon, post):
    core.validate_canon(canon)
    if not isinstance(post,dict) or set(post)!={"event","new_characters"} or not isinstance(post["new_characters"],list):
        raise ValueError("Format attendu : event et new_characters")
    # Never silently overwrite existing canonical material.
    candidate=dict(canon,revision=canon["revision"]+1,characters=canon["characters"]+post["new_characters"],events=canon["events"]+[post["event"]])
    return core.validate_canon(candidate)
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("reviewed_post",type=Path)
    a=p.parse_args()
    path=ROOT/"pigzone32/content/canon.json"
    new=register(core.read_json(path),core.read_json(a.reviewed_post))
    core.write_json(path,new)
    print("Révision",new["revision"],"— à publier dans GitHub après contrôle éditorial.")
if __name__=="__main__":main()
