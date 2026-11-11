#!/bin/bash

set -e
set -x

python3 -m venv env
source env/bin/activate
pip install paho-mqtt
pip install pycryptodome
pip install pyserial

echo 'Enter env with: . env/bin/activate'
