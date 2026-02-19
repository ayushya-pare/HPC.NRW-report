#!/usr/local_rwth/bin/zsh
#SCRIPT_DIR=$( cd -- "$( dirname -- "${BASH_SOURCE[0]}" )" &> /dev/null && pwd )
SCRIPT_DIR=${0:a:h}

source ${1}

cd ${DIRECTORY}/${SHORTNAME}/${CLUSTER}
echo "$(ssh -i /home/pm093530/.ssh/claix root@login-hpc /usr/local_host/sbin/rzdbq --database=projectdb --output-format=xml 2>/dev/null)" > rzdb.xml

python3 ${SCRIPT_DIR}/eliminate_ih.py rzdb.xml ${DIRECTORY}/${SHORTNAME}/${CLUSTER}/accounting_*.raw
python3 ${SCRIPT_DIR}/generate_project_mapping.py rzdb.xml > projectdb.json

rm -rf rzdb.xml