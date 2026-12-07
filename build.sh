#!/usr/bin/env bash
# Script de construcción para Render
set -o errexit
pip install -r requirements.txt
flask --app run.py init-db
flask --app run.py seed
