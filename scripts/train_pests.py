
from pathlib import Path
import torch
from ultralytics import YOLO

ROOT = Path(r"C:\wheat_ai_project")
DATA = ROOT / "datasets" / "wheat_pests" / "data.yaml"

def main():
    if not DATA.exists():
        raise FileNotFoundError(f"Dataset YAML not found: {DATA}")

    print("CUDA available:", torch.cuda.is_available())
    if torch.cuda.is_available():
        print("GPU:", torch.cuda.get_device_name(0))

    model = YOLO("yolo11s.pt")

    model.train(
        data=str(DATA),
        epochs=50,
        imgsz=640,
        batch=8,
        device=0 if torch.cuda.is_available() else "cpu",
        workers=4,
        patience=12,
        amp=True,
        cache=False,
        project=str(ROOT / "pest_model"),
        name="wheat_pest_detector",
        seed=42,
        plots=True
    )

    print("Training complete.")
    print(ROOT / "pest_model" / "wheat_pest_detector" / "weights" / "best.pt")

if __name__ == "__main__":
    main()
