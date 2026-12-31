@echo off
echo Syncing GitHub telemetry and building site...
python scripts\sync_telemetry.py
python build.py
echo.
echo Preview running at http://localhost:8000
echo Press Ctrl+C to stop.
start "" http://localhost:8000
python -m http.server 8000 -d dist
