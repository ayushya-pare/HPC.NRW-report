import xml.dom.minidom as xml
import sys
import io
import os
import pandas as pd
import datetime as dt
import matplotlib.pyplot as plt
import numpy as np

def split_partition(partstr):
    proportions = {}
    parts = partstr.split(';')
    for part in parts:
        p = part.split(':')
        if p[0].find('g') != -1:
            p[0] = 'gpu'
        if p[0].find('m') != -1:
            p[0] = 'mpi'
        proportions[p[0]] = float(p[1])/100

    return proportions

def read_rzdb(dbfile):
    collection = xml.parse(dbfile).documentElement

    projects = []
    gpuprojects = []
    mpiprojects = []
    for entry in collection.getElementsByTagName("project2"):
        cat_element = entry.getElementsByTagName('category')
        if len(cat_element) > 0:
            category = cat_element[0].childNodes[0].data
        else:
            category = "unknown"

        for period in entry.getElementsByTagName("period"):
            cat_element = period.getElementsByTagName('category')
            if len(cat_element) > 0:
                category = cat_element[0].childNodes[0].data

            start = period.getElementsByTagName('bol')[0].childNodes[0].data
            end = period.getElementsByTagName('eol')[0].childNodes[0].data

            part_element = period.getElementsByTagName('partdiv')
            if len(part_element) > 0:
                partstr = part_element[0].childNodes[0].data
                part = split_partition(partstr)

            ch_element = period.getElementsByTagName('corehours')
            if len(ch_element) > 0:
                ch = int(ch_element[0].childNodes[0].data)
            else:
                ch = 0

            if len(period.getElementsByTagName('periodtype')) > 0:
                bcond = len(period.getElementsByTagName('conditional')) > 0
                bfinal = len(period.getElementsByTagName('final')) > 0

                if bfinal and bcond:
                    ch_element = period.getElementsByTagName('final')
                    bol_element = period.getElementsByTagName('conditional')
                    ch = int(ch_element[0].getElementsByTagName(
                        'tquota')[0].childNodes[0].data)
                    
                    start = bol_element[0].getElementsByTagName('active')[0].childNodes[0].data

                elif bcond and not bfinal:
                    ch_element = period.getElementsByTagName('conditional')
                    ch = int(ch_element[0].getElementsByTagName(
                        'tquota')[0].childNodes[0].data)
                    
                    start = ch_element[0].getElementsByTagName('active')[0].childNodes[0].data

                elif bfinal and not bcond:
                    ch_element = period.getElementsByTagName('final')
                    ch = int(ch_element[0].getElementsByTagName(
                        'tquota')[0].childNodes[0].data)
                    
                    start = ch_element[0].getElementsByTagName('active')[0].childNodes[0].data

            num_dates = len(pd.date_range(start=start, end=end))
            for date in pd.date_range(start=start, end=end):
                date = dt.datetime.strptime(
                    str(date).split(" ")[0], "%Y-%m-%d")
                projects.append({"category": category, "assigned": float(
                    ch)/float(num_dates), "date": date})
                if 'part' in locals():
                    if 'gpu' in part.keys():
                        gpuprojects.append({"category": category, "assigned": (float(
                        ch) * float(part['gpu']))/float(num_dates), "elapsed": 0.0, "partition": part.keys(), "date": date})
                    if 'mpi' in part.keys():
                        mpiprojects.append({"category": category, "assigned": (float(
                        ch) * float(part['mpi']))/float(num_dates), "elapsed": 0.0, "partition": part.keys(), "date": date})


    rzdbdata = pd.DataFrame(projects)
    rzdbdata['category'] = rzdbdata['category'].replace('sonstiges', 'default')
    rzdbdata = rzdbdata.groupby(['date', 'category']).sum(numeric_only=True).reset_index()

    gpudata = pd.DataFrame(gpuprojects)
    gpudata['category'] = gpudata['category'].replace('sonstiges', 'default')
    gpudata = gpudata.groupby(['date', 'category']).sum(numeric_only=True).reset_index()

    mpidata = pd.DataFrame(mpiprojects)
    mpidata['category'] = mpidata['category'].replace('sonstiges', 'default')
    mpidata =mpidata.groupby(['date', 'category']).sum(numeric_only=True).reset_index()

    return rzdbdata, gpudata, mpidata

def read_hamster(hamsterfile):
    hamsterdata = pd.read_csv(hamsterfile, sep=';')

    hamsterdata.drop(["ID", "MESSGROESSE_ID", "INSTITUT_ID", "ENDE", "ABGABEZEITPUNKT", "ZUSATZINFO", "GUELTIG", "USER_NAME", "IP", "ZUSATZINFO2", "ZUSATZINFO3", "ZUSATZINFO4", "ZUSATZINFO5",
                     "ZUSATZINFO6", "ZUSATZINFO9", "ZUSATZINFO10", "ZUSATZINFO11", "ZUSATZINFO12", "ZUSATZINFO13", "ZUSATZINFO14", "ZUSATZINFO15"], axis=1, inplace=True)
    hamsterdata.rename({"WERT": "elapsed", "ANFANG": "date",
                       "ZUSATZINFO1": "category", "ZUSATZINFO7": "tier", "ZUSATZINFO8": "partition"}, axis=1, inplace=True)
    hamsterdata.drop(
        hamsterdata[hamsterdata["category"] == "ih"].index, inplace=True)
    # partition = hamsterdata["partition"]
    # hamsterdata.drop("partition", axis=1, inplace=True)
    hamsterdata["date"] = hamsterdata["date"].apply(
        lambda x: dt.datetime.strptime(x.split(" ")[0], "%Y-%m-%d"))
    hamsterdata["elapsed"] = hamsterdata["elapsed"] * 3600
    hamsterdata = hamsterdata.groupby(['date', 'category', 'partition', 'tier']).sum(numeric_only=True).reset_index()

    return hamsterdata

def read_hamster_nhr(hamsterfile):
    hamsterdata = pd.read_csv(hamsterfile, sep=';')

    hamsterdata.drop(["ID", "MESSGROESSE_ID", "INSTITUT_ID", "ENDE", "ABGABEZEITPUNKT", "GUELTIG", "USER_NAME", "IP", "ZUSATZINFO2", "ZUSATZINFO4", "ZUSATZINFO5",
                     "ZUSATZINFO6", "ZUSATZINFO9", "ZUSATZINFO10", "ZUSATZINFO11", "ZUSATZINFO12", "ZUSATZINFO13", "ZUSATZINFO14", "ZUSATZINFO15"], axis=1, inplace=True)
    hamsterdata.rename({"WERT": "elapsed", "ANFANG": "date", "ZUSATZINFO": "pid", "ZUSATZINFO3": "dfg", 
                       "ZUSATZINFO1": "category", "ZUSATZINFO7": "tier", "ZUSATZINFO8": "partition"}, axis=1, inplace=True)
    hamsterdata.drop(
        hamsterdata[hamsterdata["category"] == "ih"].index, inplace=True)
    # hamsterdata.drop(hamsterdata[hamsterdata['partition'].str.contains('g')].index, inplace=True)
    hamsterdata = hamsterdata[hamsterdata['category'].str.contains('nhr|prep|jara|bund|rwth-m')]
    hamsterdata["partition"] = hamsterdata["tier"] + '-' + hamsterdata["partition"]
    hamsterdata.drop('tier', axis=1, inplace=True)
    hamsterdata["date"] = hamsterdata["date"].apply(
        lambda x: dt.datetime.strptime(x.split(" ")[0], "%Y-%m-%d"))
    hamsterdata["elapsed"] = hamsterdata["elapsed"] * 3600

    return hamsterdata

def read_corehamster(corehamsterfile):
    coredata = pd.read_csv(corehamsterfile, sep=';')

    coredata.drop(["ID", "MESSGROESSE_ID", "INSTITUT_ID", "ENDE", "ABGABEZEITPUNKT", "GUELTIG", "USER_NAME", "IP", "ZUSATZINFO4", "ZUSATZINFO5", "ZUSATZINFO6",
                 "ZUSATZINFO7", "ZUSATZINFO8", "ZUSATZINFO9", "ZUSATZINFO10", "ZUSATZINFO11", "ZUSATZINFO12", "ZUSATZINFO13", "ZUSATZINFO14", "ZUSATZINFO15"], axis=1, inplace=True)
    coredata.rename({"WERT": "cores", "ANFANG": "date", "ZUSATZINFO3": 'category', "ZUSATZINFO": 'partition', "ZUSATZINFO2" : "type", "ZUSATZINFO1":'tier'}, axis=1, inplace=True)
    coredata.drop(coredata[coredata["partition"] == "ih"].index, inplace=True)
    #coredata.drop(coredata[coredata["tier"] != "tier2"].index, inplace=True)
    #coredata.drop(coredata[coredata["category"] == "total"].index, inplace=True)
    #coredata.drop('part', axis=1, inplace=True)
    coredata["partition"] = coredata["tier"] + '-' + coredata["partition"] + '-' + coredata["type"]
    coredata.drop('tier', axis=1, inplace=True)
    coredata.drop('type', axis=1, inplace=True)
    coredata["date"] = coredata["date"].apply(
        lambda x: dt.datetime.strptime(x.split(" ")[0], "%Y-%m-%d"))
    coredata = coredata.groupby(['date', 'category', 'partition']).sum(numeric_only=True).fillna(0).reset_index()
    #coredata = coredata.resample('W-Mon').mean(numeric_only=True).stack().reset_index()
    
    return coredata

def read_appllist(appllist):
    appldata = pd.read_csv(appllist, sep=',')
    appldata.drop(["ANTRAGSNR","NAME_PI","LAND_PI","INSTITUTION_PI","ORGA","UNIVERSITY_PI","DIST"], axis=1, inplace=True)
    appldata.rename({"PROJEKT_ID":"ApplID", "FEDSTATE_FURTHER":"BL","ORGANISATION":"UNI","BLAND_PI":"BL_PI"}, axis=1, inplace=True)
    appldata.fillna({'BL_PI':'NW', 'BL':''}, inplace=True)
    appldata['BL_PI'].replace({'NW':'Nordrhein-Westfalen', 'SN':'Sachsen', 'ST':'Sachsen-Anhalt', 'HE':'Hessen'},inplace=True)
    bl = appldata['BL'].to_list()
    for i, states in enumerate(bl):
        appldata.at[i,'BL'] = states.split(';')

    return appldata

def merge_data(rzdbdata, hamsterdata):
    hamsterdata.drop('partition', axis=1, inplace=True)
    hamsterdata.drop('tier', axis=1, inplace=True)
    hamsterdata = hamsterdata.groupby(['date', 'category']).sum(numeric_only=True).reset_index()
    data = rzdbdata.merge(hamsterdata, how='outer').sort_values(by='date').fillna(
        {'category': 'none', 'assigned': 0, 'elapsed': 0}).reset_index()

    return data

def merge_coredata(coredata, hamsterdata):
    partition = []
    for (t,p) in zip(hamsterdata['tier'],hamsterdata['partition']):
        partition.append(t  + "-claix" + p.split('-')[0][1:3] + ("-gpu" if p.find('g') != -1 else "-mpi"))
    hamsterdata.drop("tier",axis=1,inplace=True)
    hamsterdata['partition'] = partition
    hamsterdata['category'] = "used"
    hamsterdata["elapsed"] = hamsterdata["elapsed"] / (3600)
    hamsterdata.rename({"elapsed": "cores"}, axis=1, inplace=True)
    hamsterdata = hamsterdata.groupby(['date', 'partition', 'category']).sum(numeric_only=True).reset_index()
    data = coredata.merge(hamsterdata, how='outer').sort_values(by='date').fillna(
        {'category': 'none', 'cores': 0, 'partition':'none'}).reset_index()
    data.drop("index",axis=1,inplace=True)

    return data

def merge_NHR(data, appllist):
    data = data.merge(appllist, left_on='pid', right_on='ApplID', how='left')
    data.drop('ApplID', axis=1, inplace=True)

    data.loc[data['category'].str.contains('jara|bund|rwth-m'),'BL_PI'] = 'jara|bund|rwth-m'
    # data.loc[data['category'].str.contains('jara|bund|rwth-m'),'BL'] = '['']'
    data.loc[data['category'].str.contains('jara|bund|rwth-m'),'UNI'] = 'jara|bund|rwth-m'

    data.to_csv('temp.csv')

    return data

# def print_table(data):
#     data = data.groupby(['date', 'pid', 'category', 'dfg', 'tier', 'partition', 'BL_PI', 'BL', 'UNI']).apply(list).reset_index()
#     data['date'] = pd.to_datetime(data['date'])
#     # data = data.resample('Q', on='date').apply(list).fillna(0).reset_index()
#     data.to_csv('temp.csv')
#     print(data)

if __name__ == '__main__':
  if len(sys.argv) != 6:
    print("Usage: python3", sys.argv[0], "<rzdb.xml> <messdaten_2667.csv> <messdaten_3135.csv> <applicationlist.csv> <output path>")
    sys.exit(0)
  if not os.path.isfile(sys.argv[1]):
    print("ERROR: Invalid input file:", sys.argv[1])
    sys.exit(0)
  if not os.path.isfile(sys.argv[2]):
    print("ERROR: Invalid input file:", sys.argv[2])
    sys.exit(0)
  if not os.path.isfile(sys.argv[3]):
    print("ERROR: Invalid input file:", sys.argv[3])
    sys.exit(0)
  if not os.path.isfile(sys.argv[4]):
    print("ERROR: Invalid input file:", sys.argv[4])
    sys.exit(0)
  if not os.path.isdir(sys.argv[5]):
    print("WARNING: Output folder:", sys.argv[5], "does not exist. Creating ...")
    os.makedirs(sys.argv[5], exist_ok=True)

  print("Processing", end="... ")
  print("RZDB", end="... ", flush=True)
  rzdb, gpu, mpi = read_rzdb(sys.argv[1])
  print("Messdaten 2667", end="... ", flush=True)
  cores = read_corehamster(sys.argv[2])
  print("Messdaten 3135", end="... ", flush=True)
  hamster = read_hamster(sys.argv[3])
  nhrhamster = read_hamster_nhr(sys.argv[3])
  hamster2 = hamster.copy()
  merge = merge_data(rzdb, hamster)
  cores_merge = merge_coredata(cores, hamster2)
  print("Applicationlist...")
  appllist = read_appllist(sys.argv[4])
  nhrmerge = merge_NHR(nhrhamster, appllist)

  print("Writing files...")
  merge.to_feather(os.path.join(sys.argv[5], "projects.feather"))
  print(os.path.join(sys.argv[5], "projects.feather"))
  cores_merge.to_feather(os.path.join(sys.argv[5], "cores.feather"))
  print(os.path.join(sys.argv[5], "cores.feather"))
  gpu.to_feather(os.path.join(sys.argv[5], "gpu.feather"))
  print(os.path.join(sys.argv[5], "gpu.feather"))
  mpi.to_feather(os.path.join(sys.argv[5], "mpi.feather"))
  print(os.path.join(sys.argv[5], "mpi.feather"))
  nhrmerge.to_feather(os.path.join(sys.argv[5], "nhr.feather"))
  print(os.path.join(sys.argv[5], "nhr.feather"))

  print("Done!")
