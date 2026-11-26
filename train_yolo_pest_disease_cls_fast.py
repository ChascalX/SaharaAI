from pathlib import Path
import os
import re
import shutil
import torch
from ultralytics import YOLO

# Dataset paths
SOURCE = Path(r"C:\wheat_ai_project\datasets\wheat_diseases\data")
DEST = Path(r"C:\wheat_ai_project\datasets\wheat_pest_disease_cls")
RUNS = r"C:\wheat_ai_project\runs\classify"
RUN_NAME = "wheat_pest_disease_yolo11s_cls"

# Use the actual training folder names as canonical labels.
IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}
SPLITS = ("train", "valid", "test")

def canonical(name):
    n = name.strip().lower()
    changed = True
    while changed:
        changed = False
        for suffix in ("_valid", "_test", "_train"):
            if n.endswith(suffix):
                n = n[:-len(suffix)]
                changed = True
    return re.sub(r"\s+", " ", n.replace("_", " ")).strip()

def main():
    if not SOURCE.is_dir():
        raise FileNotFoundError(f"Original dataset not found: {SOURCE}")
    for split in SPLITS:
        if not (SOURCE / split).is_dir():
            raise FileNotFoundError(f"Missing split folder: {SOURCE / split}")

    train_classes = sorted(p.name for p in (SOURCE / "train").iterdir() if p.is_dir())
    canon_to_class = {canonical(name): name for name in train_classes}
    if len(canon_to_class) != len(train_classes):
        raise RuntimeError("Ambiguous class folder names in training split.")

    print("Classes to train:")
    for i, name in enumerate(train_classes):
        print(f"  {i}: {name}")

    if DEST.exists():
        print(f"\nDestination already exists: {DEST}")
        print("To protect existing files, this script will not overwrite it.")
        print("Rename or remove that destination manually only if you intend to rebuild it.")
        return

    DEST.mkdir(parents=True)
    totals = {}
    for split in SPLITS:
        src_split = SOURCE / split
        dst_split = DEST / split
        dst_split.mkdir()
        seen = set()
        for folder in sorted(p for p in src_split.iterdir() if p.is_dir()):
            key = canonical(folder.name)
            if key not in canon_to_class:
                raise RuntimeError(f"Unknown folder '{folder.name}' in split '{split}'.")
            class_name = canon_to_class[key]
            if class_name in seen:
                raise RuntimeError(f"Duplicate mapping to '{class_name}' in split '{split}'.")
            seen.add(class_name)
            for src in folder.rglob("*"):
                if src.is_file() and src.suffix.lower() in IMAGE_EXTS:
                    out_dir = dst_split / class_name
                    out_dir.mkdir(parents=True, exist_ok=True)
                    out = out_dir / src.name
                    if out.exists():
                        out = out_dir / f"{folder.name}_{src.name}"
                    try:
                        os.link(src, out)  # no extra image storage if same volume
                    except OSError:
                        shutil.copy2(src, out)
        if seen != set(train_classes):
            raise RuntimeError(
                f"Split '{split}' classes differ. Missing: {sorted(set(train_classes)-seen)}"
            )
        totals[split] = sum(
            1 for f in dst_split.rglob("*")
            if f.is_file() and f.suffix.lower() in IMAGE_EXTS
        )

    print(f"\nCreated a separate, normalized dataset at:\n{DEST}")
    print("Original dataset was not modified.")
    for split in SPLITS:
        print(f"{split}: {totals[split]} images")

    answer = input("\nStart YOLO classification training now? Type YES: ").strip()
    if answer != "YES":
        print("Dataset prepared; training not started.")
        return

    if not torch.cuda.is_available():
        raise RuntimeError("CUDA is unavailable to PyTorch. Check the wheat_rl environment.")
    print(f"\nGPU: {torch.cuda.get_device_name(0)}")
    print(f"PyTorch: {torch.__version__}")

    # Small pretrained classifier is a practical speed/accuracy baseline for an 8 GB GPU.
    model = YOLO("yolo11s-cls.pt")
    model.train(
        data=str(DEST),
        epochs=40,
        imgsz=256,
        batch=0.8,
        device=0,
        workers=6,
        amp=True,
        cache="ram",
        patience=8,
        pretrained=True,
        project=RUNS,
        name=RUN_NAME,
        exist_ok=False,
        val=True,
        plots=True,
        save=True,
        verbose=True,
    )
    print("\nTraining finished.")
    print(f"Best model: {Path(RUNS) / RUN_NAME / 'weights' / 'best.pt'}")
    print("Review validation metrics before relying on the model in the field.")

if __name__ == "__main__":
    main()
