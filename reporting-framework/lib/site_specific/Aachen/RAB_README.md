# Instructions for creating RAB reports

1) Check the environment and load/install all missing modules
    ```bash
    ../../../bin/check-env.sh
    ```

2) Get a fresh dump of the RZDB and DataHamster IDs 2667 and 3135
    ```bash
    /usr/local_host/sbin/rzdbq --database=projectdb --output-format=xml > rzdb.xml
    ```

3) Run RAB data processing script
    ```bash
    python3 ./process_rab.py rzdb.xml messdaten_2667.csv messdaten_3135.csv applicationlist_nhr.csv ./customdata/ac/claix
    ```

4) Adjust `custom_rab.cfg`
    - Set start and end dates. e.g:
        ```bash
        sed -ri 's/("start"): "([0-9|-]+)",/\1: "YYYY-MM-DD",/g' ./custom_rab.cfg
        sed -ri 's/("end"): "([0-9|-]+)",/\1: "YYYY-MM-DD",/g' ./custom_rab.cfg
        ```
    - Set or add/remove customizations where applicable
        - `"title": "Projekt Daten für GPU Ressourcen"` sets the section, plot or table title
        - `"description": ""` sets the description text for a section
        - `"locale": "de_DE.utf8"` sets the locale for the time
        - `"ylabel": "Summe von Cores/Woche"` sets the plot y-label
        - `"xlabel": "Woche"` sets the plot x-label
        - `"factor": "24"` adds a multiplicative factor to the data e.g. x24 
        - `"exclude": ["thes", "lect"]` removes e.g. thes and lect from the dataset
        - `"max": ["Name","50","50","45","40","40","40","40","40","40","40","40","40"]` adds a "Name" line to project graphs and adjusts percentages to the set max instead of the sum total.
        - `"colour": {"bund": 0, "default": 5, "jara": 10, "nhr-l": 15, "nhr-n": 2, "prep": 7, "rwth-m": 9, "rwth-s": 12, "sonstiges": 14}` colormap (see tab20c)
        - `"filter": "0.02"` removes percentage labels smaller than 2%
        - `"xdates": "true"` sets the core/h plots xticks to dates instead of week numbers.
    - Adjust data and output paths if necessary

5) Create the custom RAB report
    ```bash
    python3 ../../../bin/custom_report.py custom_rab.cfg
    ```
    The report and additional artifacts will be saved to the configured output path. (Default: `./RAB-Report`)