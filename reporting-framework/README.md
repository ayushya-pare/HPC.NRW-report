# HPC.nrw Reporting Framework
This framework is intended to automate the collection of reporting data on all HPC.nrw sites and the creation of a unified report.
It is split into two main parts, the data collection and the report generation.

[[_TOC_]]

## Requirements
The usage of the HPC.nrw Reporting Framework requires the following software to be installed:

* `Python` >= 3.10
  * `PyArrow`
  * `Pandas`
  * `Matplotlib` (report generation only)
  * `PyLaTeX` (report generation only)
  * `Jinja2` (report generation only)
* `jq`
* `curl`
* `TeX Live` or other LaTeX distribution (report generation only)

## Data Collection
In order to provide the necessary data, it needs to be read from the workload manager database and then processed, which anonymizes the data and aggregates the relevant data points.
To use the framework, complete these steps in order:

1. Configure your settings file (see below)
2. Collect the data: `bin/collect_data -s <SITENAME> -b YYYY-MM-DD -e YYYY-MM-DD [-c cluster]`
3. Optionally provide a project database (see below)
4. Process the data: `bin/process_data --site <SITENAME> [-b YYYY-MM-DD] [-e YYYY-MM-DD] [-c cluster]`

The `<SITENAME>` passed to the `-s`/`--site` parameter has to correspond to a `SITENAME.cfg` file in the `settings` directory.
The optional `-c` parameter should give the cluster `shortname` (see settings file configuration below) if multiple clusters are configured.
The begin (`-b`) and end (`-e`) date parameters are required for the `collect_data` script and optional for `process_data`.
If not provided to the latter, they will be determined by the files available in the specified directory.

Note that during step 2, the SLURM database will be queried individually for each day in the given time period.
If connection via `ssh` is configured, it would therefore be prudent to have an instance of `ssh-agent` running.

The `process_data` script supports some additional settings for special cases:
* `--noevents`: Don't process event data. This is the data used to determine availability by checking for downed and/or drained nodes.
* `--nojobs`: Don't process job data. Useful if you only want to look at event and/or project data.
* `--noprojects`: Don't process project data. Usually, Tier-3 sites will want to specify this. Note that a project database (see below) may still be useful to map DFG categories.
* `-s, --settings <PATH>`: Provide a path to a settings file instead of looking for a site config in `settings/SITENAME.cfg`. Mutually exclusive with `--site`.
* `-v`: Enable additional output, useful for debugging purposes.

### Configure your settings file
An example settings file is provided in [`settings/Example.cfg`](settings/Example.cfg)
For this part, only the `general` and `data_collection` sections need to be filled out.
The possible parameters and values are as follows:

1. General
  * `shortname`: **Required**. Short identifier for your site, should be one word only. Used internally, will not show up in final report.
  * `fullname`: **Required**. The full name of your site as it should appear in the report.
  * `clusters`: **Required**. Array of clusters for your site.
    * `shortname`: **Required**. Short name of this cluster for identification.
    * `fullname`: **Required**. Full name of the cluster as it should appear in the report.
2. Data Collection
  * `directory`: **Required**. Path to the directory where the raw data files should be stored. Will create a `<directory>/<sitename>/<clustername>` subdirectory.
  * `upload`: Optional. Whether or not to upload the data. Defaults to `no`.
  * `postprocess`: Optional. Path to a post processing script that runs at the end of `collect_data`. Gets the following arguments:
    1. The full path to the directory where the raw data files are stored
    2. The start date that is considered in `YYYY-MM-DD` format
    3. The end date that is considered in `YYYY-MM-DD` format
  * `cluster_specific`: **Required**. Array of options as follows:
    * `shortname`: **Required**. Same as `shortname` under `general.clusters`.
    * `dfg_version`: Optional. DFG version to use. Defaults to `2016`. Only used when a project database is provided.
    * `event_nodelist_cpu`: Optional. List of nodes to consider for the event data collection for the CPU queue in SLURM syntax (e.g. `"node[001-003]"`). If not set, **all** nodes will be considered.
    * `event_nodelist_gpu`: Optional. List of nodes to consider for the event data collection for the GPU queue in SLURM syntax (e.g. `"node[001-003]"`). If not set, **no** nodes will be considered.
    * `enforce_max_tres`: Optional. If set to `yes`, billing values will be adjusted as if SLURM's `MAX_TRES` value was set. Requires a list of TRES factors to be provided in the `tres_factors` setting. Defaults to `no`.
    * `exclude`: Optional. Array of filters for the SLURM data. Each filter entry must have the fields `type` and `name`.  Data entries where the value for `type` matches `name` will be excluded. Currently supported types are `Class` or `Partition`. For example, you might remove entries where the `Class` is `nhr-l`.
    * `gpu_filter`: Optional. Array of filters for the SLURM data. Each filter entry must have the fields `type`, `name` and `corefactor`. Currently supported types are `Class` or `Partition`. All matching entries will be sorted into the GPU queue instead of the CPU queue and the `corefactor` will be used to determine the GPU hour equivalents as a divisor for the CPU hour equivalents. For example, you might provide a filter where the `Partition` is `GPU`. If this is not provided, all entries will be sorted into the CPU queue.
    * `hyperthreading_factor`: Optional. Value to divide core hour values by to account for hyperthreading.
    * `include`: Optional. Array of filters for the SLURM data. Each filter entry must have the fields `type` and `name`. Only data entries where the value for `type` matches `name` will be included. Currently supported types are `Class` or `Partition`. For example, you might require the `Class` to be `nhr-l`.
    * `sacct_executable`: Optional. Executable of the SLURM `sacct` command. Used to query the SLURM database for job information. Defaults to `sacct`.
    * `sacctmgr_executable`: Optional. Executable of the SLURM `sacctmgr` command. Used to query the SLURM database for event information. Defaults to `sacctmgr`.
    * `ssh_options`: Optional. Options to provide to `ssh` such as an identity file. Ignored if `wlm_node` is not provided.
    * `ssh_user`: Optional. User as which to connect to `wlm_node`.
    * `tres_factors`: Optional. Array of TRES factors to be used in maximum TRES calculation. Is only used when `enforce_max_tres` is provided. Entry format is as follows:
      * `type`: Collection of nodes. May be `Class` or `Partition`.
      * `name`: Name of the corresponding `type`.
      * `memory`: Amount of memory on the specified nodes (in GiB).
      * `cpus`: Amount of CPU cores on the specified nodes.
      * `gpus`: Amount of GPUs on the specified nodes. Omit if no GPUs are present.
    * `use_billing_string`: Optional. Specify the string to search for in the SLURM `TRES` field to provide billing values. Examples are `gpu`, `billing` or `cpu`. Defaults to `billing`.
    * `wlm`: Optional. Provide the workload manager used. Defaults to `slurm`.
    * `wlm_node`: Optional. Node from which to access the workload manager. Will be `ssh`'d onto. If not provided, workload commands will be executed on the current machine.

### Project Database
This is required in order to map information to SLURM accounts that is not provided by SLURM itself, i.e. for project classes, DFG categories and user groups.
The file should be placed in the configured directory (`data_collection.directory/cluster.shortname`) and named `projectdb.json`.
The format is as follows (explanations below):

```json
{
    "<slurm account name>": [
        {
            "start": "YYYY-MM-DD",
            "end": "YYYY-MM-DD",
            "approved_corehours_cpu": 000000,
            "approved_corehours_gpu": 000000,
            "approved_gpuhours": 000000,
            "dfg": "2016:000-00",
            "class": "default",
            "subject": "default",
            "usergroups": {"local":0.25, "nrw":0.25, "state":0.25, "other":0.25}
        },
        {
            <second period> ...
        }
    ],
    "<next slurm account name>" : [
      {
        "usergroups": {"local":1, "nrw":0, "state":0, "other":0}
      }

      ...
    ]
}
```

Each entry consists of two parts, the SLURM account name and then an array of accounting periods.
* `<slurm account name>`: This is the name of the corresponding SLURM account (i.e. what is listed under `Account` in `sacct` and what is provided as `--account=...` in job submission). This is usually **not** the UNIX user name.
* `accounting periods`: Each entry in this array may have as much or as little information as required. If multiple or no accounting periods would fit, information from the first array entry is taken. This also applies if no start or end dates are given. All values are optional (see note below).
  * `start`: The start date of the period in format YYYY-MM-DD
  * `end`: The end date of the period in format YYYY-MM-DD
  * `approved_corehours_cpu`: How many core hours were approved in the CPU queue for the account during this period.
  * `approved_corehours_gpu`: How many core hours were approved in the GPU queue for the account during this period. Measured in core hour equivalents.
  * `approved_gpuhours`: How many core hours were approved in the GPU queue for the account during this period. Measured in GPU hour equivalents.
  * `dfg`: The DFG category for jobs submitted from the account. Format is version:major-minor. The version and/or minor category may be omitted.
  * `class`: The project class of the account. This may be something like "NHR-large".
  * `usergroups`: A fractional allotment into the categories `local`, `nrw`, `state`, `other`. Numbers should add up to one.

Note: All values for accounting periods are optional. If no valid period for a given day can be found, the values from the last period are taken. This also applies if the `end` or `start` values are missing for example.

## Report Creation

Reports may be created by using [`bin/create_report`](bin/create_report).
By default, the report will be created by using all the `*.cfg` files in [settings/](settings/) and saved as `report.pdf`.
Note that `Example.cfg`, `StandardReport.cfg` and any files starting with an underscore `_` will be ignored.

In order to work, the script assumes that there is a structure of `./data/<sitename>/<clustername>/\*<sitename>\*<clustername>\*{event,job,login}.feather` present in the location where the script is being called from.

The script works by creating a temporary configuration file.
If a custom report is desired, you may provide an arbitrary configuration file to the script.

The following command line flags are supported:

* `--output=<PATH>`: Sets a different output filename. Defaults to `report.pdf`
* `--site=<SITE>`: Create the report for a specific site only. Needs to correspond to a `settings/<SITE>.cfg` file. Also changes the default output value to `report_<SITE>.pdf`
* `--preliminary`: Create a "preliminary" watermark on all pages of the report.
* `--year=<YEAR>`: Create the report for a given year instead of last year.
* `--config=<PATH>`: Allows the passing of a custom configuration file. Note that this is **NOT** a `settings/*.cfg` file but rather a complete description of the entire report. Not compatible with the `--keep-config` flag.
* `--keep-config`: Saves the automatically generated configuration file as `auto.cfg`. Not compatible with the `--config` flag.
* `--keep-tex`: Keeps intermediary LaTeX files, useful for debugging and inspection.

In order to create a custom report, it is recommended to generate an automatic config and save it with `--keep-config` to edit it further if you need a lot of customisability or to generate a separate `<site>.cfg` file, e.g. `SiteCustom.cfg`, place it in the `settings` directory and run `bin/create_report --site SiteCustom`.

Note that config files that are preceded by an underscore (`_`) are omitted from full reports and ignored by git, which allows the creation of test configurations etc. that don't disturb the normal operation of the framework.

### Site.cfg format
The automatic report generation reads the templates provided in `settings/*.cfg` files for each site and generates a report configuration file from these.
For the report generation, the `data_collection` part may be safely ignored.
For the `general` section, please refer to [the explanation above](#configure-your-settings-file).

In the `report_generation` section, there is a `clusters` array with one entry for each cluster defined in `general.clusters`, with the following parameters:
* `shortname`: **Required**. Corresponds to `shortname` from the `general.clusters` section.
* `sections`: **Required**. An array of sections to include in the report.
* `tier`: Optional. The Tier of the cluster (2 or 3).
* `corehours`: Optional. An array to enter maximally available core hours with entries in the form `{"year": YYYY, "quarter": Q, "queue": <cpu/gpu>, "value": xxxx}`. The core hours in `value` should be in core hour equivalents for the CPU queue and in GPU equivalents for the GPU queue. Corresponds to the 'Theoretical Capacity' in the availability plots of the report.
* `operation`: Optional. An array with details about the hardware. Each entry has the following parameters:
  * `begin`: **Required**. Begin of life for that cluster hardware.
  * `end`: Optional. The end of life for that hardware.
  * `vendor`: Optional. Hardware vendor.
  * `name`: Optional. Name of that hardware. If not given, the `general.clusters.shortname` will be used.
  * `procurement`: Optional. Procurement sum for the hardware in euros.

The `sections` array contains entries corresponding to each section in the finished report.
Note that if the `title` is not one of the options defined in the `StandardReport.cfg`, the other values become required.
* `title`: **Required**. A title for the section. If this is `_StandardReport`, `_CPUOnly`, `_GPUOnly` or `_Tier2`, the corresponding sections from `StandardReport.cfg` will be included. Otherwise, the other values will have to be defined.
* `metric`: Optional. The metric to show. Corresponds to the y-axes of produced plots. Common values include `CoreHours` and `WaitingSeconds`.
* `groupby`: Optional. Categories in which to group the data. Common values include `SizeClass` or `Date`.
* `plots`: Optional. An array of plots to generate for the given section.

Each entry in the `plots` array contains the following parameters:
* `start`: **Required**. The start date to consider for the plot in YYYY-MM-DD format. There are two possible placeholders that will be substituted as appropriate when the script is run:
  * `_LastYearJanuary` will set it to January 1st of last year.
  * `_LastYear` will set it to the first day of the current month, one year ago.
* `end`: **Required**. The end date to consider in YYYY-MM-DD format. There are also two possible placeholders:
  * `_LastYearDecember` will set it to December 31st of last year.
  * `_LastMonth` will set it to the last day of the previous month.
* `timestep`: Optional. Timestep to use when relevant, may be `daily`, `monthly` or `quarterly`. Defaults to `monthly`.
* `type`: **Required**. Type of plot to generate. May be `stacked`, `percentiles` or `table`. Depending on the type, there may be additional parameters required or possible.
  * `stackgroup`: Type `stacked`, **required**. Which data column to use for stacking the bars in the `stacked` graph.
  * `divisor`: Any type, optional. Divide the metric by a certian fixed amount. Currently supports `mio` for a divisor of one million.
  * `percentiles`: Type `percentiles`, **required**. Array of percentiles to show.
  * `rows`: Type `table`, **required**. Chose the data column for the table rows. Equivalent to `stackgroup` for `stacked` graphs.
  * `extras`: Any, optional. Array of values. Current valid values are:
    * `dfg-area` truncates DFG subject codes to DFG subject area. Only useful for a `groupby` value of DFG.
    * `xlog`, `ylog` make the corresponding axis logarithmic on base two.
    * `ytimes` is useful for logarithmic `WaitingSeconds` and transforms the values to closest human readable times from the seconds, i.e. minutes, hours, days, weeks.

In addition to these values, the `report_generation` section has an additional, optional parameter `theses`, an array with entries of the form:
* `year`: **Required**. Year for the thesis information.
* `combined`: Optional. Combined number of bachelor and master theses completed during the year. Either this or both `bachelor` and `master` are required.
* `bachelor`: Optional. Number of bachelor theses completed during the year.
* `master`: Optional. Number of master theses completed during the year.
* `phd`: Optional. Number of PhD dissertations completed during the year.
