#!/usr/bin/env bash
set -o errexit

pip install --no-cache-dir -r requirements.txt
cd frontend
npm install --no-audit --no-fund
npm run build
cd ..
mkdir -p data
