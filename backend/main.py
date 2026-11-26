"""FastAPI application for SaharaAI — Wheat Pest & Disease Detection + Crop Advisory."""
from __future__ import annotations

import os
import uuid
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

from fastapi import FastAPI, File, Form, HTTPException, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from .advisory_service import generate_crop_advisory
from .config import (
    ALLOWED_EXTENSIONS,
    BASE_DIR,
    CLASS_CATALOG,
    MAX_UPLOAD_BYTES,
    MODEL_PATH,
    MODEL_RUN_DIR,
    TEST_DATASET_DIR,
    UPLOAD_DIR,
    load_training_summary,
)
from .database import (
    delete_analysis,
    get_analysis,
    get_dashboard_stats,
    init_db,
    list_analyses,
    save_analysis,
    update_advisory,
)
from .model_service import classifier_service
from .research_service import retrieve_agricultural_sources

FRONTEND_DIST = BASE_DIR / "frontend" / "dist"
ALLOWED_MODEL_ARTIFACTS = {
    "results.png",
    "confusion_matrix.png",
    "confusion_matrix_normalized.png",
    "val_batch0_pred.jpg",
    "val_batch0_labels.jpg",
}


class AdvisoryRequest(BaseModel):
    record_id: str | None = None
    predicted_class: str = Field(..., min_length=1)
    confidence_pct: float | None = None
    top_predictions: list[dict[str, Any]] = Field(default_factory=list)
    state: str = ""
    district: str = ""
    village: str = ""
    growth_stage: str = ""
    sowing_season: str = ""


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    classifier_service.load()
    yield


app = FastAPI(
    title="SaharaAI API",
    description="AI-Powered Wheat Pest and Disease Detection & Crop Advisory Platform",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:8000",
        "http://127.0.0.1:8000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
async def health_check() -> dict[str, Any]:
    stats = get_dashboard_stats()
    return {
        "status": "ok" if classifier_service.loaded else "degraded",
        "model_loaded": classifier_service.loaded,
        "model_error": classifier_service.load_error,
        "model_architecture": "YOLO11s-cls",
        "checkpoint_path": str(MODEL_PATH),
        "device": classifier_service.device_name,
        "num_classes": len(classifier_service.class_names),
        "classes": list(classifier_service.class_names.values()),
        "localization_supported": False,
        "gemini_configured": bool(os.getenv("GEMINI_API_KEY", "").strip()),
        "total_analyses": stats["total_analyses"],
    }


@app.get("/api/dashboard")
async def dashboard_summary() -> dict[str, Any]:
    stats = get_dashboard_stats()
    model_summary = load_training_summary()
    model_summary["device"] = classifier_service.device_name
    model_summary["model_loaded"] = classifier_service.loaded
    classes = [
        {
            "name": name,
            "category": info["category"],
            "scientific_name": info["scientific_name"],
            "short_explanation": info["short_explanation"],
        }
        for name, info in CLASS_CATALOG.items()
    ]
    return {
        "stats": stats,
        "model_summary": model_summary,
        "classes": classes,
        "gemini_configured": bool(os.getenv("GEMINI_API_KEY", "").strip()),
    }


@app.post("/api/predict")
async def predict_image(
    file: UploadFile = File(...),
    state: str = Form(""),
    district: str = Form(""),
    village: str = Form(""),
    growth_stage: str = Form(""),
    sowing_season: str = Form(""),
) -> dict[str, Any]:
    if not file.filename:
        raise HTTPException(status_code=400, detail="No image filename provided.")

    ext = Path(file.filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail="Unsupported file format. Please upload a JPG, JPEG, PNG, or WEBP image.",
        )

    image_bytes = await file.read()
    if not image_bytes:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")
    if len(image_bytes) > MAX_UPLOAD_BYTES:
        raise HTTPException(
            status_code=400,
            detail="Image exceeds the 15 MB size limit.",
        )

    try:
        prediction = classifier_service.predict_bytes(image_bytes)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=500, detail=f"Model inference failed: {exc}"
        ) from exc

    stored_filename = f"{uuid.uuid4().hex}{ext}"
    save_path = UPLOAD_DIR / stored_filename
    save_path.write_bytes(image_bytes)

    location = {
        k: v.strip()
        for k, v in {
            "state": state,
            "district": district,
            "village": village,
            "growth_stage": growth_stage,
            "sowing_season": sowing_season,
        }.items()
        if v and v.strip()
    }

    record = save_analysis(
        filename=Path(file.filename).name,
        stored_filename=stored_filename,
        predicted_class=prediction["predicted_class"],
        category=prediction["category"],
        confidence=prediction["confidence"],
        top_predictions=prediction["top_predictions"],
        inference_ms=prediction["inference_ms"],
        location=location,
    )

    return {
        "record": record,
        "prediction": prediction,
    }


@app.post("/api/advisory")
async def create_advisory(req: AdvisoryRequest) -> dict[str, Any]:
    predicted_class = req.predicted_class.strip()
    if predicted_class not in CLASS_CATALOG:
        # Match case-insensitively against trained classes
        matched = next(
            (k for k in CLASS_CATALOG if k.lower() == predicted_class.lower()), None
        )
        if not matched:
            raise HTTPException(
                status_code=400, detail=f"Unknown wheat class: {predicted_class}"
            )
        predicted_class = matched

    location = {
        k: v.strip()
        for k, v in {
            "state": req.state,
            "district": req.district,
            "village": req.village,
            "growth_stage": req.growth_stage,
            "sowing_season": req.sowing_season,
        }.items()
        if v and v.strip()
    }

    research_result = await retrieve_agricultural_sources(
        predicted_class, state=location.get("state", "")
    )
    advisory = await generate_crop_advisory(
        predicted_class=predicted_class,
        confidence_pct=req.confidence_pct,
        top_predictions=req.top_predictions,
        location=location,
        research_result=research_result,
    )

    advisory_status = (
        "ready" if advisory.get("generation_mode") == "gemini_grounded" else "fallback"
    )
    updated_record = None
    if req.record_id:
        updated_record = update_advisory(
            req.record_id,
            advisory=advisory,
            advisory_status=advisory_status,
            location=location,
        )

    return {
        "advisory": advisory,
        "record": updated_record,
    }


@app.get("/api/history")
async def history_list(
    search: str = Query("", max_length=120),
    predicted_class: str = Query("all"),
    category: str = Query("all"),
    limit: int = Query(100, ge=1, le=500),
) -> dict[str, Any]:
    items = list_analyses(
        search=search,
        predicted_class=predicted_class,
        category=category,
        limit=limit,
    )
    return {"items": items, "count": len(items)}


@app.get("/api/history/{record_id}")
async def history_detail(record_id: str) -> dict[str, Any]:
    record = get_analysis(record_id)
    if not record:
        raise HTTPException(status_code=404, detail="Analysis record not found.")
    return {"record": record}


@app.delete("/api/history/{record_id}")
async def history_delete(record_id: str) -> dict[str, Any]:
    deleted = delete_analysis(record_id, UPLOAD_DIR)
    if not deleted:
        raise HTTPException(status_code=404, detail="Analysis record not found.")
    return {"deleted": True, "id": record_id}


@app.get("/api/uploads/{filename}")
async def get_upload(filename: str) -> FileResponse:
    safe_name = Path(filename).name
    target = UPLOAD_DIR / safe_name
    if not target.exists() or not target.is_file():
        raise HTTPException(status_code=404, detail="Uploaded image not found.")
    return FileResponse(target)


@app.get("/api/model-artifacts/{filename}")
async def get_model_artifact(filename: str) -> FileResponse:
    safe_name = Path(filename).name
    if safe_name not in ALLOWED_MODEL_ARTIFACTS:
        raise HTTPException(status_code=404, detail="Artifact not available.")
    target = MODEL_RUN_DIR / safe_name
    if not target.exists() or not target.is_file():
        raise HTTPException(status_code=404, detail="Artifact file missing.")
    return FileResponse(target)


@app.get("/api/samples")
async def list_sample_images() -> dict[str, Any]:
    """Return one real test image per trained class for quick validation in UI."""
    if not TEST_DATASET_DIR.is_dir():
        return {"samples": []}
    samples = []
    for class_name in sorted(CLASS_CATALOG.keys()):
        class_dir = TEST_DATASET_DIR / class_name
        if not class_dir.is_dir():
            continue
        first_img = next(
            (
                p
                for p in sorted(class_dir.iterdir())
                if p.is_file() and p.suffix.lower() in ALLOWED_EXTENSIONS
            ),
            None,
        )
        if first_img:
            samples.append(
                {
                    "class_name": class_name,
                    "category": CLASS_CATALOG[class_name]["category"],
                    "filename": first_img.name,
                    "url": f"/api/sample-image/{class_name}/{first_img.name}",
                }
            )
    return {"samples": samples}


@app.get("/api/sample-image/{class_name}/{filename}")
async def get_sample_image(class_name: str, filename: str) -> FileResponse:
    safe_cls = Path(class_name).name
    safe_file = Path(filename).name
    target = TEST_DATASET_DIR / safe_cls / safe_file
    if not target.exists() or not target.is_file():
        raise HTTPException(status_code=404, detail="Sample image not found.")
    return FileResponse(target)


# Mount built React app when available
if FRONTEND_DIST.is_dir():
    assets_dir = FRONTEND_DIST / "assets"
    if assets_dir.is_dir():
        app.mount("/assets", StaticFiles(directory=assets_dir), name="assets")

    @app.get("/{full_path:path}")
    async def serve_spa(full_path: str):
        if full_path.startswith("api/"):
            return JSONResponse({"detail": "API route not found"}, status_code=404)
        candidate = FRONTEND_DIST / full_path
        if full_path and candidate.exists() and candidate.is_file():
            return FileResponse(candidate)
        return FileResponse(FRONTEND_DIST / "index.html")
