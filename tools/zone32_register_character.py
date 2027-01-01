#!/usr/bin/env python3
"""Append verified fictional characters without requiring a new historical event."""
import argparse
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'pigzone32/src'))
import core

def register(canon,entries):
    core.validate_canon(canon)
    if not isinstance(entries,list) or not entries: raise ValueError('Liste de fiches attendue')
    result=list(canon['characters'])
    names={x['name'].casefold().strip() for x in result}
    for e in entries:
        if not isinstance(e,dict) or set(e)!={'id','name','age','section','role','note'}:
            raise ValueError('Champs attendus : id,name,age,section,role,note')
        for k,m in [('age',80),('section',120),('role',200),('note',1000),('name',160)]:
            if not core.string(e[k],m) or '\n' in e[k]:raise ValueError('Champ invalide : '+k)
        if e['name'].casefold().strip() in names:raise ValueError('Nom déjà présent : '+e['name'])
        names.add(e['name'].casefold().strip())
        result.append({'id':e['id'],'name':e['name'],'role':e['role'],
                       'note':'Âge : '+e['age']+'\nRubrique : '+e['section']+'\nNotice : '+e['note']})
    return core.validate_canon(dict(canon,revision=canon['revision']+1,characters=result))

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('entries',type=Path)
    args=parser.parse_args()
    p=ROOT/'pigzone32/content/canon.json'
    new=register(core.read_json(p),core.read_json(args.entries))
    core.write_json(p,new)
    print(f"Révision {new['revision']} : {len(new['characters'])} personnages. Publier canon.json pour actualiser le registre.")
if __name__=='__main__':main()
