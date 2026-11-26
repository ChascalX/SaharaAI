@echo off
title SaharaAI — Wheat Pest & Disease Detection Platform
cd /d C:\wheat_ai_project
echo Starting SaharaAI Backend & Frontend on http://127.0.0.1:8000 ...
C:\Users\Chascal\.conda\envs\wheat_rl\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
pause
