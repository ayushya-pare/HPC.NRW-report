#!/bin/bash

#SBATCH --job-name=datenerhebung_bonn
#SBATCH --partition=intelsr_devel
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --ntasks-per-node=1
#SBATCH --cpus-per-task=16
#SBATCH --time=01:00:00
#SBATCH --output=logs/%A.out
#SBATCH --error=logs/%A.err
## add email notification
#SBATCH --mail-type=BEGIN,END,FAIL
#SBATCH --mail-user=apare@uni-bonn.de
## ========================

set -euo pipefail

chmod +x bin/collect_data bin/create_report bin/process_data

#Load modules
module load Python/3.13.5-GCCcore-14.3.0
module load texlive/20230313-GCC-11.3.0

#Load environment
source .venv_datenerhebung/bin/activate

echo "========================"
echo "Report creation started"
bin/create_report --site Bonn --year 2025 --output report_Bonn_marvin.pdf
bin/create_report --site Bonn --year 2025 --output report_Bonn_marvinml.pdf


echo "========================"

echo "script complete"
echo "========================"