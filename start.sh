#!/usr/bin/env bash
echo "Starting PulseHR HRMS Server on http://localhost:8000 ..."
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
