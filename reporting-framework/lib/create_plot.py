#!/usr/bin/env python3
import argparse
import calendar
import datetime as dt
import json
import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
import os
import pandas as pd

pd.options.mode.copy_on_write = True

#define some colors so they are consistent across the reporting
dfg_areas = [
    {"number":"00", "name":"Miscellaneous",                                         "firstmajor":   0, "lastmajor":   0, "color": "#c0c0c0"},
    {"number":"11", "name":"Humanities",                                            "firstmajor": 101, "lastmajor": 108, "color": "#faba00"},
    {"number":"12", "name":"Social and Behavioural Sciences",                       "firstmajor": 109, "lastmajor": 113, "color": "#b38b05"},
    {"number":"21", "name":"Biology",                                               "firstmajor": 201, "lastmajor": 203, "color": "#fd846c"},
    {"number":"22", "name":"Medicine",                                              "firstmajor": 204, "lastmajor": 206, "color": "#e53517"},
    {"number":"23", "name":"Agriculture, Forestry and Veterinary Medicine",         "firstmajor": 207, "lastmajor": 207, "color": "#a5240a"},
    {"number":"31", "name":"Chemistry",                                             "firstmajor": 301, "lastmajor": 306, "color": "#feaf77"},
    {"number":"32", "name":"Physics",                                               "firstmajor": 307, "lastmajor": 311, "color": "#b6d683"},
    {"number":"33", "name":"Mathematics",                                           "firstmajor": 312, "lastmajor": 312, "color": "#b6b6b3"},
    {"number":"34", "name":"Geosciences",                                           "firstmajor": 313, "lastmajor": 318, "color": "#fedebe"},
    {"number":"41", "name":"Mechanical and Industrial Engineering",                 "firstmajor": 401, "lastmajor": 402, "color": "#b3e2f6"},
    {"number":"42", "name":"Thermal Engineering/Process Engineering",               "firstmajor": 403, "lastmajor": 404, "color": "#e5e5f1"},
    {"number":"43", "name":"Materials Science Engineering",                         "firstmajor": 405, "lastmajor": 406, "color": "#9f98c9"},
    {"number":"44", "name":"Computer Science, Systems and Electrical Engineering",  "firstmajor": 407, "lastmajor": 409, "color": "#007bb0"},
    {"number":"45", "name":"Construction Engineering and Architecture",             "firstmajor": 410, "lastmajor": 410, "color": "#024968"},
]
project_classes = [
    {"name":"bund",         "color": ""},
    {"name":"nhr-l",        "color": ""},
    {"name":"nhr-n",        "color": ""},
    {"name":"nhr-starter",  "color": ""},
    {"name":"rwth-m",       "color": ""},
    {"name":"prep",         "color": ""},
    {"name":"jara",         "color": ""},
    {"name":"nova",         "color": ""},
    {"name":"thes",         "color": ""},
    {"name":"rwth-s",       "color": ""},
    {"name":"default",      "color": ""},
    {"name":"lect",         "color": ""},
]
size_classes = []

def match_dfg_areas(dfg: str) -> dict:
    if dfg == '':
        major = 0
    else:
        major = int(dfg[5:8])

    for area in dfg_areas:
        if major >= area['firstmajor'] and major <= area['lastmajor']:
            return area

    return dfg_areas[0]

def make_table(data: pd.DataFrame, metric: str, groupby: str, plot: dict, plotfile: str, event_data: pd.DataFrame = None, project_data: pd.DataFrame = None) -> bool:
    if 'timestep' in plot and plot['timestep'] == 'daily':
        freq='1D'
    elif 'timestep' in plot and plot['timestep'] == 'quarterly':
        freq='1QE'
    else:
        freq='1ME'

    if 'divisor' in plot:
        if plot['divisor'].lower() in ['mio','million','m']:
            divisor = 1000000
        else:
            divisor =  int(plot['divisor'])

        if metric != "Approved":
            data[metric] = data[metric]/divisor

        if event_data is not None:
            event_data['CPUUnavailable'] = event_data['CPUUnavailable']/divisor
            event_data['GPUUnavailable'] = event_data['GPUUnavailable']/divisor
            event_data['CPUCapacity'] = event_data['CPUCapacity']/divisor
            event_data['GPUCapacity'] = event_data['GPUCapacity']/divisor

        if project_data is not None:
            project_data['ApprovedCoreHoursCPU'] = project_data['ApprovedCoreHoursCPU']/divisor
            project_data['ApprovedGPUHours'] = project_data['ApprovedGPUHours']/divisor


    if 'extras' in plot:
        if 'dfg-major' in plot['extras']:
            data[groupby] = data[groupby].str.slice(start=5,stop=8)
        if 'dfg-area' in plot['extras']:
            data[groupby] = data[groupby].map(lambda x: match_dfg_areas(x)['number'])

            if project_data is not None:
                project_data[groupby] = project_data[groupby].map(lambda x: match_dfg_areas(x)['number'])

    #filter out invalid waiting times if needed
    if metric == 'WaitingSeconds':
        data = data[data['WaitingSeconds'] >= 0]

    def format_table_date(date):
        if 'timestep' in plot and plot['timestep'] == 'quarterly':
            return "{}-Q{}".format(date.strftime('%Y'),date.quarter)
        else:
            return date.strftime('%b %y')

    def bolden(input):
        return r'\textbf{' + str(input) + r'}'


    if groupby == 'Availability':
        data = data.groupby(pd.Grouper(key='Date', freq=freq)).aggregate({metric:'sum'})
        event_data = event_data.groupby(pd.Grouper(key='Date', freq=freq)).aggregate({ 'CPUCapacity':'sum', 'CPUUnavailable':'sum', 'GPUCapacity':'sum', 'GPUUnavailable':'sum' })

        data = data.merge(event_data, how='inner', on='Date')
        data.rename(columns={'CoreHours':'Used Capacity'}, inplace=True)

        if 'queue' in plot and plot['queue'].upper() == "GPU":
            data['System Availability'] = data['GPUCapacity'] - data['GPUUnavailable']
            data['Theoretical Capacity'] = data['GPUCapacity']
        else:
            data['System Availability'] = data['CPUCapacity'] - data['CPUUnavailable']
            data['Theoretical Capacity'] = data['CPUCapacity']

        data.drop(['CPUCapacity','CPUUnavailable','GPUCapacity','GPUUnavailable'], axis=1, inplace=True)

        data.index = data.index.map(format_table_date)
    elif project_data is not None and metric != 'Approved':
        data['Type'] = 'Used'
        data = data[['Date', groupby, 'Type', metric]]

        project_data['Type'] = 'Approved'
        if 'queue' in plot and plot['queue'].upper() == 'GPU':
            project_data = project_data[['Date', groupby, 'Type', 'ApprovedGPUHours']]
            project_data.rename(columns={'ApprovedGPUHours':metric}, inplace=True)
        else:
            project_data = project_data[['Date', groupby, 'Type', 'ApprovedCoreHoursCPU']]
            project_data.rename(columns={'ApprovedCoreHoursCPU':metric}, inplace=True)

        #drop rows in project data without any approved hours
        project_data = project_data[project_data[metric] > 0]

        #merge the dataframes
        if not project_data.empty:
            data = pd.concat([data, project_data])
        data = data.groupby([groupby,'Type',pd.Grouper(key='Date', freq=freq)])[metric].sum().unstack().fillna(0)
        data.columns = data.columns.map(format_table_date)
        data['Total'] = data.sum(axis=1, numeric_only=True)

        #adding totals based on approved/used split
        if project_data.empty:
            data.loc[(bolden('Total'), 'Approved'),:] = [0 for _ in range(0,len(data.columns))]
        else:
            data.loc[(bolden('Total'), 'Approved'),:] = data.loc[pd.IndexSlice[:, 'Approved'], :].sum(axis=0, numeric_only=True, skipna=True)
        data.loc[(bolden('Total'), 'Used'),:] = data.loc[pd.IndexSlice[:, 'Used'], :].sum(axis=0, numeric_only=True, skipna=True)

        #index housekeeping
        data.reset_index(inplace=True)

        #add additional rows where either approved or used is missing for a specific project
        projects = data['Class']
        zeroes = [0 for _ in range(0,len(data.columns)-2)]
        for p in projects:
            if data[(data['Class'] == p) & (data['Type'] == 'Approved')].empty:
                data.loc[len(data)] = [p, 'Approved'] + zeroes
            if data[(data['Class'] == p) & (data['Type'] == 'Used')].empty:
                data.loc[len(data)] = [p, 'Used'] + zeroes
        data.sort_values(by=['Class', 'Type'], inplace=True)

        #move totals rows back to the end
        idx = data.index.tolist()
        idx_total_approved = idx.pop(0)
        idx_total_used = idx.pop(0)
        data = data.reindex(idx + [idx_total_approved, idx_total_used])

        #remove every second class name
        data.iloc[1::2, data.columns.get_loc('Class')] = '~'

        data.set_index(groupby, inplace=True)
        data.rename(columns={'Type':'~'}, inplace=True)
    elif 'rows' in plot and plot['rows'] == 'Date':
        if metric == 'Approved':
            if 'queue' in plot and plot['queue'].upper() == 'GPU':
                data = project_data.groupby([groupby,pd.Grouper(key='Date',freq=freq)])['ApprovedGPUHours'].sum().unstack().fillna(0)
            else:
                data = project_data.groupby([groupby,pd.Grouper(key='Date',freq=freq)])['ApprovedCoreHoursCPU'].sum().unstack().fillna(0)
            data = data.loc[(data != 0).any(axis=1)]
        else:
            data = data.groupby([groupby,pd.Grouper(key='Date',freq=freq)])[metric].sum().unstack().fillna(0)
        data.columns = data.columns.map(format_table_date)
        data['Total'] = data.sum(axis=1)
    elif 'columns' in plot and plot['columns'] == 'percentiles':
        perc_data = pd.DataFrame()
        for perc in plot['percentiles']:
            perc_str = ""
            if perc == 0:
                perc_str = "Minimum"
            elif perc == 50:
                perc_str = "Median"
            elif perc == 100:
                perc_str = "Maximum"
            else:
                perc_str = "{}\\textsuperscript{{th}} Percentile".format(perc)
            perc_data[perc_str] = data.groupby(pd.Grouper(key=groupby,freq=freq))[metric].quantile(q=perc/100)

        #percentiles built over the whole dataset
        overall = data[metric].quantile(q=[x/100 for x in plot['percentiles']]).to_frame().T

        data = perc_data
        data.index = data.index.map(format_table_date)

        #add a total row from the whole data
        overall.columns = data.columns
        overall.index = [bolden('Total')]
        data = pd.concat([data,overall])
    else:
        data = data.groupby([groupby,plot['rows']])[metric].sum().unstack().fillna(0)

    if data.empty:
        return False

    #add a total row
    if (project_data is None or metric == 'Approved') and (not 'columns' in plot):
        data.loc[bolden('Total'),:] = data.sum(axis=0, numeric_only=True)

    def format_corehours(ch: float):
        if type(ch) is not float:
            return ch
        return "{:,}".format(round(ch)).replace(',',r'\,')

    def format_waitingseconds(ws: float):
        if ws < 60:
            return "{:.1f}\\,s".format(ws)
        elif ws < 60*60:
            return "{:.1f}\\,m".format(ws/60)
        elif ws < 60*60*24:
            return "{:.1f}\\,h".format(ws/(60*60))
        elif ws < 60*60*24*7:
            return "{:.1f}\\,d".format(ws/(60*60*24))
        else:
            return "{:.1f}\\,w".format(ws/(60*60*24*7))

    #format the data
    if metric == 'CoreHours' or metric == 'Approved':
        data = data.map(format_corehours)
    elif metric == 'WaitingSeconds':
        data = data.map(format_waitingseconds)

    #format the headers
    data.index.name = None
    if groupby == 'Availability':
        data.columns.name = bolden('Date')
    elif groupby == 'SizeClass':
        data.columns.name = bolden('Size Class')
    else:
        data.columns.name = bolden(groupby)

    #bolden the headers and totals row(s)
    if project_data is not None and metric != 'Approved':
        data.iloc[-1] = data.iloc[-1].map(bolden)
        data.iloc[-2] = data.iloc[-2].map(bolden)
    else:
        data.loc[bolden('Total'),:] = data.loc[bolden('Total'),:].map(bolden)
    data.columns = data.columns.map(bolden)

    tablebuf = data.style.to_latex(hrules=True, column_format = "l"+"r"*(len(data.columns)),environment='table*')
    #wrap the table in a scaling box
    tablebuf = tablebuf.replace(r'\begin{table*}',r'\adjustbox{max width=\textwidth, max totalheight=\textheight}{')
    tablebuf = tablebuf.replace(r'\end{table*}','}')
    #add a midrule before the totals
    tablebuf = tablebuf.replace('\n'+bolden('Total'),'\n\\midrule\n'+bolden('Total'))

    with open(plotfile,'w') as f:
        f.write(tablebuf)

    return True

def make_graph(data: pd.DataFrame, metric: str, groupby: str, plot: dict, format: str, plotfile: str, event_data: pd.DataFrame = None, project_data: pd.DataFrame = None) -> bool:
    """Function to make matplotlib graphs.

    """

    #make sure the graph is a pgf vector plot if requested
    if format == 'pgf':
        mpl.use("pgf")
        mpl.rcParams.update({
            "pgf.texsystem": "pdflatex",
            'font.family': 'serif',
            'text.usetex': True,
            'pgf.rcfonts': False
        })

    #process optional plot options
    if 'timestep' in plot and plot['timestep'] == 'daily':
        formatter = '%d'
        freq='1D'
    elif 'timestep' in plot and plot['timestep'] == 'quarterly':
        formatter = '%Y-Q'
        freq='QE'
    else:
        formatter = '%b \'%y'
        freq='1ME'

    if 'divisor' in plot:
        if plot['divisor'].lower() in ['mio','million','m']:
            divisor = 1000000
        else:
            divisor =  int(plot['divisor'])

        if metric != "Approved":
            data[metric] = data[metric]/divisor

        if event_data is not None:
            event_data['CPUUnavailable'] = event_data['CPUUnavailable']/divisor
            event_data['GPUUnavailable'] = event_data['GPUUnavailable']/divisor
            event_data['CPUCapacity'] = event_data['CPUCapacity']/divisor
            event_data['GPUCapacity'] = event_data['GPUCapacity']/divisor

        if project_data is not None:
            project_data['ApprovedCoreHoursCPU'] = project_data['ApprovedCoreHoursCPU']/divisor
            project_data['ApprovedGPUHours'] = project_data['ApprovedGPUHours']/divisor

    #filter out invalid waiting times if needed
    if metric == 'WaitingSeconds':
        data = data[data['WaitingSeconds'] >= 0]

    if 'extras' in plot:
        if 'dfg-major' in plot['extras']:
            data[groupby] = data[groupby].str.slice(start=5,stop=8)
            if metric == 'Approved':
                project_data[groupby] = project_data[groupby].str.slice(start=5,stop=8)
        if 'ylog' in plot['extras']:
            data[metric] = np.log2(data[metric].mask(data[metric] <= 0)).fillna(0)
        if 'dfg-area' in plot['extras']:
            def format_dfg(dfg):
                area = match_dfg_areas(dfg)
                return "{}: {}".format(area['number'], area['name'])

            data[groupby] = data[groupby].map(format_dfg)
            if metric == 'Approved':
                project_data[groupby] = project_data[groupby].map(format_dfg)

    if plot['type'] == 'stacked' and event_data is not None:
        data = data.groupby(pd.Grouper(key='Date', freq=freq)).aggregate({metric:'sum'})
        event_data = event_data.groupby(pd.Grouper(key='Date', freq=freq)).aggregate({ 'CPUCapacity':'sum', 'CPUUnavailable':'sum', 'GPUCapacity':'sum', 'GPUUnavailable':'sum' })

        data = data.merge(event_data, how='inner', on='Date')
        data.rename(columns={'CoreHours':'Used Capacity'}, inplace=True)

        #making sure to use the right values, CPU vs GPU
        if 'queue' in plot and plot['queue'].upper() == "GPU":
            data.rename(columns={"GPUCapacity":"Capacity", "GPUUnavailable":"Unavailable"}, inplace=True)
        else:
            data.rename(columns={"CPUCapacity":"Capacity", "CPUUnavailable":"Unavailable"}, inplace=True)

        #for stacked plotting, we need to determine the sizes of each bar without the lower sitting bar(s)
        data['System Availability'] = (data['Capacity'] - data['Unavailable'] - data['Used Capacity']).clip(lower=0)
        data['Theoretical Capacity'] = data.apply(lambda x: 0 if x['System Availability'] == 0 else x['Unavailable'], axis=1)

        ax = data[['Used Capacity', 'System Availability', 'Theoretical Capacity']].plot(kind='bar', stacked=True, figsize=(10,6), color=["#ff3399","#bfbfbf","#595959"])

        data['UsedRatio'] = data['Used Capacity'] / (data['Capacity'] - data['Unavailable'])
        data['AvailableRatio'] = (data['Capacity'] - data['Unavailable']) / data['Capacity']

        def format_ratio(ratio: float) -> str:
            return "{{\\Large\\textbf{{{:.1f}\\,%}}}}".format(ratio*100)

        #add in column labels with percentages
        #add dashed lines where there is more used than the availability
        offset = ax.get_ylim()[1]*0.05
        for pos, (_,row) in enumerate(data.iterrows()):
            if row['System Availability'] == 0:
                available = row['Capacity'] - row['Unavailable']
                ax.plot([pos-0.25, pos+0.25], [available, available], ls='--', c="#bfbfbf")
                ax.plot([pos-0.25, pos+0.25], [row['Capacity'], row['Capacity']], ls='--', c="#595959")

                plt.text(pos, available - offset, format_ratio(row['AvailableRatio']), ha='center')
            else:
                plt.text(pos, row['Used Capacity'] + row['System Availability'] - offset, format_ratio(row['AvailableRatio']), ha='center')

            plt.text(pos, row['Used Capacity'] - offset, format_ratio(row['UsedRatio']), ha='center')


        #formatting the axes
        if 'timestep' in plot and plot['timestep'] == 'quarterly':
            ax.set_xticklabels(["{}-Q{}".format(idx.strftime('%Y'),idx.quarter) for idx in data.index])
        else:
            ax.set_xticklabels([idx.strftime(formatter) for idx in data.index])
        ax.get_figure().autofmt_xdate()

        #plt.legend(bbox_to_anchor=(1.1,0.5), loc='center left', borderaxespad=0.)
        plt.legend(bbox_to_anchor=(0.5,-0.25), loc='upper center', ncols=3, borderaxespad=0.)
    elif plot['type'] == 'stacked':
        if metric == 'Approved':
            if 'queue' in plot and plot['queue'].upper() == 'GPU':
                data = project_data.groupby([pd.Grouper(key=plot['stackgroup'],freq=freq),groupby])['ApprovedGPUHours'].sum().unstack().fillna(0)
            else:
                data = project_data.groupby([pd.Grouper(key=plot['stackgroup'],freq=freq),groupby])['ApprovedCoreHoursCPU'].sum().unstack().fillna(0)
            data = data.loc[(data != 0).any(axis=1)]
        else:
            data = data.groupby([pd.Grouper(key=plot['stackgroup'],freq=freq),groupby])[metric].sum().unstack().fillna(0)

        if data.empty:
            return False

        if 'extras' in plot and 'dfg-area' in plot['extras']:
            def get_color(dfg):
                for area in dfg_areas:
                    if dfg == "{}: {}".format(area['number'], area['name']):
                        return area['color']
                return "#000000"

            ax = data.plot(kind='bar', stacked=True, color=[get_color(x) for x in data.columns.values], figsize=(10,6))
        elif groupby == 'SizeClass':
            def get_color(sizeclass):
                for sc in size_classes:
                    if int(sizeclass) == int(sc['size']):
                        return sc['color']
                return "#000000"

            ax = data.plot(kind='bar', stacked=True, color=[get_color(x) for x in data.columns.values], figsize=(10,6))
        else:
            ax = data.plot(kind='bar', stacked=True, cmap=plt.cm.tab20c, figsize=(10,6))

        #formatting
        if 'timestep' in plot and plot['timestep'] == 'quarterly':
            ax.set_xticklabels(["{}-Q{}".format(idx.strftime('%Y'),idx.quarter) for idx in data.index])
        else:
            ax.set_xticklabels([idx.strftime(formatter) for idx in data.index])
        ax.get_figure().autofmt_xdate()

        if groupby == 'DFG':
            plt.legend(bbox_to_anchor=(0.5,-0.3), loc='upper center', ncols=2, borderaxespad=0.)
        else:
            plt.legend(bbox_to_anchor=(1.1,0.5), loc='center left', borderaxespad=0.)
    elif plot['type'] == 'doublestacked' and project_data is not None:
        data = data.groupby([pd.Grouper(key=plot['stackgroup'],freq=freq),groupby])[metric].sum().unstack().fillna(0)

        if 'queue' in plot and plot['queue'].upper() == 'GPU':
            project_data = project_data.groupby([pd.Grouper(key=plot['stackgroup'],freq=freq),groupby])['ApprovedGPUHours'].sum().unstack().fillna(0)
        else:
            project_data = project_data.groupby([pd.Grouper(key=plot['stackgroup'],freq=freq),groupby])['ApprovedCoreHoursCPU'].sum().unstack().fillna(0)
        project_data = project_data.loc[:, (project_data != 0).any(axis=0)]

        color_counter = len(project_classes)
        def get_color(pclass):
            for project_class in project_classes:
                if pclass == project_class['name']:
                    return project_class['color']

            #continue through the colormap if not defined
            color_counter = color_counter + 1
            return mpl.colormaps['tab20c'].colors[color_counter]

        ax = data.plot(kind='bar', stacked=True, color=[get_color(x) for x in data.columns.values], figsize=(10,6), position=0, width=0.3)
        #the alpha has to be set to 0.99 because of a pandas bug when using hatching in pdfs
        if not project_data.empty:
            project_data.plot(kind='bar', stacked=True, ax=ax, sharey=True, hatch='///', alpha=0.99, color=[get_color(x) for x in project_data.columns.values], figsize=(10,6), position=1, width=0.3)

        #need to adjust the xlimit so that two bars fit
        ax.set_xlim(right=len(data)-0.5)

        #add extra legend values to denote approved vs used numbers (distinguished by the hatching)
        used_patch = mpl.patches.Patch(facecolor='white', edgecolor='black')
        approved_patch = mpl.patches.Patch(facecolor='white', edgecolor='black', hatch='///')
        handles = [approved_patch, used_patch]
        labels = ['approved', 'used']

        #only add unique labels back to the legend
        h,l = ax.get_legend_handles_labels()
        zipped = sorted(zip(h,l), key=lambda x: x[1])
        for artist in zipped:
            if artist[1] not in labels:
                artist[0].patches[0].set_hatch('')
                handles.append(artist[0])
                labels.append(artist[1])

        #formatting
        if 'timestep' in plot and plot['timestep'] == 'quarterly':
            ax.set_xticklabels(["{}-Q{}".format(idx.strftime('%Y'),idx.quarter) for idx in data.index])
        else:
            ax.set_xticklabels([idx.strftime(formatter) for idx in data.index])
        ax.get_figure().autofmt_xdate()

        plt.legend(handles, labels, bbox_to_anchor=(1.1,0.5), loc='center left', borderaxespad=0.)
    elif plot['type'] == 'percentiles':
        _,ax = plt.subplots()
        for perc in plot['percentiles']:
            if groupby == 'Date':
                perc_data = data.groupby(pd.Grouper(key=groupby,freq=freq))[metric].quantile(q=perc/100)
            else:
                perc_data = data.groupby(groupby)[metric].quantile(q=perc/100)
            if format == "png":
                label = '{}th Percentile'.format(perc)
            else:
                label = '{}\\textsuperscript{{th}} Percentile'.format(perc)
            if perc == 0:
                label = "Minimum"
            elif perc == 50:
                label = "Median"
            elif perc == 100:
                label = "Maximum"
            perc_data.plot(ax=ax,label=label,linestyle=None,marker='x',xticks=perc_data.index, figsize=(10,6))

        if 'timestep' in plot and plot['timestep'] == 'quarterly':
            ax.set_xticklabels(["{}-Q{}".format(idx.strftime('%Y'),idx.quarter) for idx in perc_data.index])
        else:
            ax.set_xticklabels([idx.strftime(formatter) for idx in perc_data.index])
        ax.get_figure().autofmt_xdate()

        plt.legend(bbox_to_anchor=(0.5,-0.4), loc='upper center', ncols=3, borderaxespad=0.)
    elif plot['type'] == 'boxplot':
        grouped = data.groupby(pd.Grouper(key=groupby, freq=freq))
        ax = grouped.boxplot(column=metric,whis=(10,90),figsize=(10,6),subplots=False,showmeans=True,showfliers=False)

        if 'timestep' in plot and plot['timestep'] == 'quarterly':
            ax.set_xticklabels(["{}-Q{}".format(idx.strftime('%Y'),idx.quarter) for idx in grouped.groups.keys()])
        else:
            ax.set_xticklabels([idx.strftime(formatter) for idx in grouped.groups.keys()])
        ax.get_figure().autofmt_xdate()

        #if we don't rasterize the lines, boxplots exceed LaTeX memory limits
        if format == 'pgf':
            for line in ax.get_lines():
                line.set_rasterized(True)

    if 'extras' in plot:
        if 'ytimes' in plot['extras']:
            ax.set_yticks([0,2.32,4.91,7.49,9.81,12.4,15.14,17.98,20.98,24.01])
            ax.set_yticklabels(["1 s", "5 s", "30 s", "1 m", "15 m", "1.5 h", "10 h", "3 d", "24 d", "28 w"])
        if 'xlog' in plot['extras']:
            plt.xscale('log',base=2)

    #manage plot titles
    if 'title' in plot:
        title = plot['title']
    else:
       title = None

    #manage plot labels
    xlabel = None
    if 'xlabel' in plot:
        xlabel = plot['xlabel']
    if 'ylabel' in plot:
        ylabel = plot['ylabel']
    else:
        if (metric == 'CoreHours' or metric == 'Approved') and 'queue' in plot and plot['queue'].upper() == "GPU":
            ylabel = 'GPU Hour Equivalents [thousand h]'
        elif metric == 'CoreHours' or metric == 'Approved':
            ylabel = 'Core Hour Equivalents [million h]'
        elif metric == 'WaitingSeconds':
            ylabel = "Waiting Time"
        elif metric == 'User':
            ylabel = "User Count"
        else:
            ylabel = metric

    if title != None:
        plt.title(title, fontsize='xx-large')
    plt.xlabel(xlabel, fontsize='xx-large')
    plt.ylabel(ylabel, fontsize='xx-large')

    #format the ticks
    plt.xticks(rotation=45)
    plt.yticks(fontsize='x-large')
    plt.xticks(fontsize='x-large')

    plt.grid(visible=True, which='major', axis='y', color='grey', linestyle='--', linewidth=1, alpha=0.2)
    plt.tight_layout()

    #saving the plot to file
    plt.savefig(plotfile,bbox_inches='tight')
    plt.close()

    return True

def filter_dataframe(data: pd.DataFrame, excludes: list = [], includes: list = []) -> pd.DataFrame:
    if len(includes) == 0 and len(excludes) == 0:
        return data

    exclude_filter = np.array([True for _ in data.index])
    include_filter = np.array([True for _ in data.index])
    for exclude in excludes:
        exclude_filter = exclude_filter & np.array(data[exclude['type']] != exclude['name'])
    if len(includes) > 0:
        include_filter = np.array([False for _ in data.index])
        for include in includes:
            include_filter = include_filter | np.array(data[include['type']] == include['name'])
    data = data[exclude_filter & include_filter]

    return data

def create_plot(df: pd.DataFrame, metricdata: dict, site: str = '', cluster: str = '', outdir: str = './plots', format: str = 'png', event_data: pd.DataFrame = None, project_data: pd.DataFrame = None, corehours: list = []) -> list:
    """Function to create generic plots from feather data.

    """

    metric = metricdata['metric']
    groupby = metricdata['groupby']

    #fill the colormaps
    for i,project in enumerate(project_classes):
        project["color"] = mpl.colormaps['tab20c'].colors[i]

    for i in range(0, 20):
        size_classes.append({'size':2**i, 'color':mpl.colormaps['tab20b'].colors[i]})


    #filter based on site and cluster
    if 'site' in metricdata:
        df = df[df['Site'].str.fullmatch(metricdata['site'])]
    if 'cluster' in metricdata:
        df = df[df['Cluster'].str.fullmatch(metricdata['cluster'])]

    #filter based on include / exclude rules
    df = filter_dataframe(df, metricdata['exclude'] if 'exclude' in metricdata else [], metricdata['include'] if 'include' in metricdata else [])

    #function to calculate the daily capacity from the provided quarterly numbers
    def get_capacity(date: dt.datetime, queue: str) -> float:
        quarter_days = {
            '1':91 if calendar.isleap(date.year) else 90,
            '2':91,
            '3':92,
            '4':92
        }

        for entry in corehours:
            if str(entry['year']) == str(date.year) and str(entry['quarter']) == str(date.quarter) and entry['queue'].upper() == queue.upper():
                return entry['value']/quarter_days[str(entry['quarter'])]
        return 0.0

    #for availability graphs, we require the event data and pre-process it
    if groupby == "Availability":
        events = event_data.groupby(pd.Grouper(key='Date', freq='1D')).aggregate({'GPUCoreHours':'sum', 'CPUCoreHours':'sum'})
        events.rename(columns={'CPUCoreHours':'CPUUnavailable', 'GPUCoreHours':'GPUUnavailable'}, inplace=True)
        events.reset_index(inplace=True)
        events['CPUCapacity'] = events.apply(lambda x: get_capacity(x.Date, 'cpu'), axis=1)
        events['GPUCapacity'] = events.apply(lambda x: get_capacity(x.Date, 'gpu'), axis=1)
    else:
        events = None

    plotcount = 0
    plotlist = []
    for plot in metricdata['plots']:
        #restrict the data to the provided timeframe
        plot['start'] = dt.datetime.strptime(plot['start'],"%Y-%m-%d")
        plot['end'] = dt.datetime.strptime(plot['end'],"%Y-%m-%d")
        data = df[(df.Date >= plot['start']) & (df.Date <= plot['end'])].copy()

        #filter based on CPU/GPU queue
        if 'queue' in plot and 'Queue' in data.columns:
            data = data[data['Queue'] == plot['queue'].upper()]

        #filter based on include / exclude rules
        data = filter_dataframe(data, plot['exclude'] if 'exclude' in plot else [], plot['include'] if 'include' in plot else [])

        #create copies of the event and project data
        if events is not None:
            event_copy = events.copy()
        else:
            event_copy = None
        if project_data is not None:
            project_copy = project_data.copy()
        else:
            project_copy = None

        success = True
        if plot['type'] == 'table':
            output_format = 'table'
            plotfile = os.path.join(outdir,site+"_"+cluster+"_"+groupby+"_"+metric+"_"+str(plotcount)+".tex")

            success = make_table(data, metric, groupby, plot, plotfile, event_copy, project_copy)
        else:
            output_format = format
            plotfile = os.path.join(outdir,site+"_"+cluster+"_"+groupby+"_"+metric+"_"+str(plotcount)+"."+format)

            success = make_graph(data, metric, groupby, plot, format, plotfile, event_copy, project_copy)

        if success:
            plotcount += 1
            if 'paragraph' in plot:
                plotlist.append({'format':output_format, 'path':plotfile, 'paragraph':plot['paragraph']})
            else:
                plotlist.append({'format':output_format, 'path':plotfile})

    return plotlist

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Plot a graph from a feather data file.')
    parser.add_argument('--output', dest='output', metavar="PATH", required=False, default='./plots', help='Path to desired output folder.')
    parser.add_argument('--datafile', dest='datafile', metavar="PATH", required=True, help='Path to the feather file containing job data.')
    parser.add_argument('--format', dest='format', required=False, choices=['png','pgf'], default='png', help='File format of the graphs. Tables are always in .tex.')
    metricgroup = parser.add_mutually_exclusive_group(required=True)
    metricgroup.add_argument('--metricstring', dest='metricstring', metavar="json", help='JSON String with the metric data.')
    metricgroup.add_argument('--metricfile', dest='metricfile', metavar="PATH", help='Path to a json file containing metric data.')
    args = parser.parse_args()

    if args.metricstring:
        metricdata = json.loads(args.metricstring)
    elif args.metricfile:
        with open(args.metricfile) as jsonfile:
            metricdata = json.load(jsonfile)


    plotlist = create_plot(pd.read_feather(args.datafile), metricdata=metricdata, outdir=args.output, format=args.format)
    for plot in plotlist:
        print("Created plot of type {}: {}".format(plot['format'],plot['path']))
