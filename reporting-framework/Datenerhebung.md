# Installation
Das Framework benötigt keine besondere Installation:

```
$ mkdir -p $REPORTING_DIR
$ cd $REPORTING_DIR
$ git clone git@git-ce.rwth-aachen.de:hpc.nrw/ap3/reporting/reporting-framework.git
```

# Konfiguration
Die Konfigurationsdateien für alle Standorte liegen in `settings/Standort.cfg` und sind im `json` Format geschrieben.
Eine volle Auflistung aller möglichen Parameter findet sich in der `README.md`, eine minimale Beispielkonfiguration findet sich in `settings/Example.cfg`.
Für eine volle Konfiguration, guckt euch gerne `settings/Aachen.cfg` an.

**Bei Konfigurationsänderung bitte einen Merge-request stellen, damit die Reportgenerierung für alle funktioniert.**

Mindestens angepasst werden müssen wahrscheinlich:
* `data_collection.cluster_specific.wlm_node` (Knoten, von dem `sacct` aus ausgeführt werden kann)
* `data_collection.cluster_specific.ssh_user` (Nutzer mit vollen SLURM Rechten, also wahrscheinlich `root`)
* `data_collection.cluster_specific.event_nodelist_{cpu,gpu}`
* `data_collection.cluster_specific.gpu_filter`
* `report_generation.clusters.corehours` **Bitte beachten, dass GPU-queue Werte in GPU-Stunden angegeben werden (nicht CPU-Stunden)**

# Ausführung
Genaue Erklärungen zur Ausführung finden sich ebenfalls in der `README.md`.

Wir empfehlen, die Session in `screen`/`tmux` zu handhaben, da die Datenerhebung je nach Jobmenge lange dauern kann (in Aachen Größenordnung 24h).
Außerdem sollte `ssh-agent` benutzt werden, da viele einzelne ssh-Verbindungen aufgebaut werden.

Für die einmalige Datenerhebung sollte in den meisten Fällen folgendes reichen:
```
$ $REPORTING_DIR/reporting-framework/bin/collect_data -s <SITE> -b 2023-01-01 -e 2025-12-31
$ <Projekt Datenbank anlegen>
$ $REPORTING_DIR/reporting-framework/bin/process_data -s <SITE> -b 2023-01-01 -e 2023-12-31 --noprojects 
$ $REPORTING_DIR/reporting-framework/bin/process_data -s <SITE> -b 2024-01-01 -e 2024-12-31 --noprojects 
$ $REPORTING_DIR/reporting-framework/bin/process_data -s <SITE> -b 2025-01-01 -e 2025-12-31 --noprojects 
```

**Die Projektdatenbank ist für Tier-2 Zentren vonnöten. Bitte die volle README für eine Beschreibung heranziehen.**


# Probleme
Bei Problemen bitte Philipp Martin anschreiben (`pm.martin@itc.rwth-aachen.de` oder `Philipp Martin (HPC)` in Element)
