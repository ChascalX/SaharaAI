# SaharaAI — Wheat Pest & Disease Detection + Crop Advisory

SaharaAI is a full-stack agricultural AI platform combining **Ultralytics YOLO11s-cls** 15-class wheat pest and disease classification with live online agricultural source retrieval (ICAR, PPQ&S, KVK/SAU, CABI PlantwisePlus, OpenAlex, Wikipedia), optional **Gemini AI** grounded advisory synthesis, and persistent SQLite detection history.

## Features

- **15-Class YOLO11s-cls Classification**: Identifies `Aphid`, `Black Rust`, `Blast`, `Brown Rust`, `Common Root Rot`, `Fusarium Head Blight`, `Healthy`, `Leaf Blight`, `Mildew`, `Mite`, `Septoria`, `Smut`, `Stem fly`, `Tan spot`, and `Yellow Rust` using `runs/classify/wheat_pest_disease_yolo11s_cls-3/weights/best.pt`.
- **Direct Step-by-Step Crop Advisory**: Separately displays prediction confidence alongside numbered, farmer-friendly action steps (confirm symptoms, immediate actions, cultural/IPM management, prevention, verified chemical/safety precautions, and online references).
- **Online Agricultural Retrieval**: Fetches live references prioritizing Indian wheat research & extension sources, with graceful offline/fallback handling.
- **Location-Aware Context**: Optional Indian State, District, Village/Locality, Crop Growth Stage, and Sowing Season inputs.
- **Detection History & Analytics**: SQLite persistence (`backend/wheat_ai.db`) with search, category/class filtering, PDF export, and Recharts analytics.

## Quick Start (Windows / Anaconda Prompt)

1. Activate your Python environment (`wheat_rl`) and install backend dependencies:
   ```bat
   conda activate wheat_rl
   pip install -r requirements.txt
   ```

2. (Optional) Configure Gemini API key in `.env`:
   ```bat
   copy .env.example .env
   ```
   Set `GEMINI_API_KEY` inside `.env`. Without a key, SaharaAI runs cleanly using live online source retrieval + verified baseline agronomy.

3. Build the React + Vite frontend:
   ```bat
   cd frontend
   npm install
   npm run build
   cd ..
   ```

4. Launch SaharaAI:
   ```bat
   python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
   ```
   Then open `http://127.0.0.1:8000` in your browser (or run `start_wheatai.bat`).
