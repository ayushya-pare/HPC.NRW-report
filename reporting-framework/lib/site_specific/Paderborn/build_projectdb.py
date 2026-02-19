#converts project list from csv to json
#csv format
#name,start,end,cpu,dfg

import sys
import os
import json
import hashlib

P=[]
s=sys.argv[1]
f = open("projects.csv", "r")
for p in f.readlines():
    name=hashlib.sha512( s.encode() + p.split(",")[0].encode() ).hexdigest()
    start=p.split(",")[1]
    if not ( start.startswith("2020") or start.startswith("2021") or start.startswith("2022")):
        continue
    end=p.split(",")[2]
    cpu=p.split(",")[3]
    dfg=p.split(",")[4].strip()
    period={"start":start,"end":end,"corehours":cpu,"dfg":dfg}

    #find name in P
    found=False
    foundi=0
    for iP in range(len(P)):
        if P[iP]["name"]==name:
            found=True
            foundi=iP
            break

    if not found:
        t={}
        t["name"]=name
        t["periods"]=[period]
        P.append(t)
    else:
        P[foundi]["periods"].append(period)


json_object = json.dumps(P, indent = 4) 
print(json_object)

