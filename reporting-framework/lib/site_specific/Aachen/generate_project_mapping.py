#!/usr/bin/env python3

import xml.dom.minidom as xml
import sys
import json

def format_dfg(input: str) -> str:
    dfgs = input.split(sep=',')
    res = []
    for dfg in dfgs:
        if not ':' in dfg:
            res.append("2016:"+dfg)
        else:
            res.append(dfg)

    return ','.join(res)

def parse_partdiv(partdiv: str) -> tuple[float, float]:
    cpu = 0
    gpu = 0

    partitions = partdiv.split(sep=';')
    for part in partitions:
        splits = part.split(sep=':')
        if len(splits) != 2:
            print("ERROR: {} is of invalid partition format".format(partdiv))
            quit()
        
        if splits[0][-1] == 'g':
            gpu += float(splits[1])
        else:
            cpu += float(splits[1])
    
    return cpu/100.0, gpu/100.0

def parse_entry(entry) -> dict:
    #Dates
    start_el = entry.getElementsByTagName('bol')
    if len(start_el) > 0:
        start = start_el[0].childNodes[0].data
    else:
        start = "none"

    end_el = entry.getElementsByTagName('eol')
    if len(end_el) > 0:
        end = end_el[0].childNodes[0].data
    else:
        end = "none"

    #DFG Category
    fknr_el = entry.getElementsByTagName('fknr')
    if len(fknr_el) > 0:
        dfg = fknr_el[0].childNodes[0].data
    else:
        dfg = "none"

    #Project Class
    category_el = entry.getElementsByTagName('category')
    if len(category_el) > 0:
        project_class = category_el[0].childNodes[0].data
    else:
        project_class = "none"

    #Corehours
    corehours_el = entry.getElementsByTagName('corehours')
    count_el = entry.getElementsByTagName('count')
    tquota_el = entry.getElementsByTagName('tquota')
    final_el = entry.getElementsByTagName('final')

    if len(corehours_el) > 0:
        corehours = int(corehours_el[0].childNodes[0].data)
    elif len(count_el) > 0:
        corehours = int(count_el[0].childNodes[0].data)
    elif len(tquota_el) > 0:
        corehours = int(tquota_el[0].childNodes[0].data)
    elif len(final_el) > 0:
        corehours = int(final_el[0].getElementsByTagName('tquota')[0].childNodes[0].data)
    else:
        corehours = -1 

    partdiv_el = entry.getElementsByTagName('partdiv')
    if len(partdiv_el) > 0:
        ratio_cpu, ratio_gpu = parse_partdiv(partdiv_el[0].childNodes[0].data)
        approved_cpu = round(corehours*ratio_cpu)
        approved_gpu = round(corehours*ratio_gpu)
    else:
        approved_cpu = corehours
        approved_gpu = 0

    if approved_gpu >= 0:
        approved_gpu_factored = round(approved_gpu/24)
    else:
        approved_gpu_factored = -1

    return {'start':start, 'end': end, 'dfg': format_dfg(dfg), 'class': project_class, 'approved_corehours_cpu': approved_cpu, 'approved_corehours_gpu': approved_gpu, 'approved_gpuhours': approved_gpu_factored}

def read_projectdb(xmlfile: str) -> dict:
    default_values = {
        "start": "1000-01-01",
        "end": "3000-12-31",
        "dfg": "2016:000-00",
        "class": "default",
        "approved_corehours_cpu": 0,
        "approved_corehours_gpu": 0,
        "approved_gpuhours": 0
    }

    error_values = {
        "start": "none",
        "end": "none",
        "dfg": "2016:none",
        "class": "none",
        "approved_corehours_cpu": -1,
        "approved_corehours_gpu": -1,
        "approved_gpuhours": -1 
    }

    collection = xml.parse(xmlfile).documentElement

    projects = {}
    entries = collection.getElementsByTagName("project") + collection.getElementsByTagName("project2")

    for entry in entries:
        name_el = entry.getElementsByTagName('name')
        if len(name_el) > 0:
            name = name_el[0].childNodes[0].data
        else:
            name = entry.getAttribute('id')

        project_data = parse_entry(entry)

        #periods
        periods = entry.getElementsByTagName('period') + entry.getElementsByTagName('cpuhours')
        period_entries = []

        if len(periods) == 0:
            print("WARNING: No periods found for {}".format(name))
            for datapoint in ["start", "end", "dfg", "class", "approved_corehours_cpu", "approved_corehours_gpu", "approved_gpuhours"]:
                if project_data[datapoint] == error_values[datapoint]:
                    project_data[datapoint] = default_values[datapoint]
                    print("WARNING: Setting default values for {} in {}".format(datapoint, name))
            period_entries.append(project_data)

        for period in periods:
            period_data = parse_entry(period)

            for datapoint in ["start", "end", "dfg", "class", "approved_corehours_cpu", "approved_corehours_gpu", "approved_gpuhours"]:
                if period_data[datapoint] == error_values[datapoint]:
                    if project_data[datapoint] != error_values[datapoint]:
                        period_data[datapoint] = project_data[datapoint]
                    else:
                        period_data[datapoint] = default_values[datapoint]
                        print("WARNING: Setting default values for {} in {}".format(datapoint, name))
            
            period_entries.append(period_data)
        
        if name in projects:
            projects[name] = projects[name] + period_entries
        else:
            projects[name] = period_entries

    return projects
        
if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Need exactly one argument (the rzdb.xml file)!")
        quit()

    xmlfile = sys.argv[1]
    outfile = "projectdb.json"
    with open(outfile,'w') as f:
        json.dump(read_projectdb(xmlfile),f)