#!/bin/bash

#SBATCH --job-name=datenerhebung_bonn
#SBATCH --partition=intelsr_short
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --ntasks-per-node=1
#SBATCH --cpus-per-task=32
#SBATCH --time=03:00:00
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
echo "Data collection started"
bin/process_data --site Bonn -b 2025-01-01 -e 2025-12-31 -c marvinml -v

echo "========================"

echo "script complete"
echo "========================"