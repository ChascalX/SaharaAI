from pathlib import Path
import os
import re
import shutil
import sys

DATA_SOURCE = Path(r"C:\wheat_ai_project\datasets\wheat_diseases\data")
DATA_READY = Path(r"C:\wheat_ai_project\datasets\wheat_diseases_yolo_cls")
RUNS_DIR = r"C:\wheat_ai_project\runs\classify"
RUN_NAME = "wheat_diseases_fast"

def canonical(name):
    name = name.strip().lower()
    changed = True
    while changed:
        changed = False
        for suffix in ("_valid", "_test", "_train"):
            if name.endswith(suffix):
                name = name[:-len(suffix)]
                changed = True
    return re.sub(r"\s+", " ", name.replace("_", " ")).strip()

def link_or_copy(src, dst):
    dst.parent.mkdir(parents=True, exist_ok=True)
    try:
        os.link(src, dst)  # same-drive hard link; avoids duplicating image bytes
    except OSError:
        shutil.copy2(src, dst)

def prepare_data():
    if not DATA_SOURCE.exists():
        raise FileNotFoundError(f"Dataset not found: {DATA_SOURCE}")
    train_dir = DATA_SOURCE / "train"
    for split in ("train", "valid", "test"):
        if not (DATA_SOURCE / split).is_dir():
            raise FileNotFoundError(f"Missing split: {DATA_SOURCE / split}")

    class_dirs = sorted(p for p in train_dir.iterdir() if p.is_dir())
    classes = {canonical(p.name): p.name for p in class_dirs}
    if len(classes) != len(class_dirs):
        raise RuntimeError("Training class names collide after normalization.")

    # Build only if not already prepared; avoid overwriting a user's existing copy.
    if DATA_READY.exists():
        print(f"Prepared dataset folder already exists: {DATA_READY}")
        print("Reusing it. If you need to rebuild, rename or remove that folder first.")
        return

    DATA_READY.mkdir(parents=True)
    image_exts = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}
    totals = {}

    for split in ("train", "valid", "test"):
        src_split = DATA_SOURCE / split
        dst_split = DATA_READY / split
        dst_split.mkdir()
        seen = set()
        split_count = 0

        for src_class_dir in sorted(p for p in src_split.iterdir() if p.is_dir()):
            key = canonical(src_class_dir.name)
            if key not in classes:
                raise RuntimeError(
                    f"Unknown class folder '{src_class_dir.name}' in {split}. "
                    "No data was trained."
                )
            class_name = classes[key]
            if class_name in seen:
                raise RuntimeError(f"Duplicate class mapping in {split}: {class_name}")
            seen.add(class_name)

            for src in src_class_dir.rglob("*"):
                if src.is_file() and src.suffix.lower() in image_exts:
                    dst = dst_split / class_name / src.name
                    if dst.exists():
                        # Avoid filename collisions by adding a unique parent prefix.
                        dst = dst_split / class_name / f"{src_class_dir.name}_{src.name}"
                    link_or_copy(src, dst)
                    split_count += 1

        if seen != set(classes.values()):
            missing = sorted(set(classes.values()) - seen)
            raise RuntimeError(f"{split} is missing classes: {missing}")
        totals[split] = split_count

    print("\nPrepared normalized classification dataset:")
    print(DATA_READY)
    for split, count in totals.items():
        print(f"{split}: {count} images")
    print(f"Classes ({len(classes)}):")
    for name in sorted(classes.values()):
        print(" -", name)
    print("\nOriginal dataset was not modified.")

def train():
    try:
        import torch
        from ultralytics import YOLO
    except Exception as exc:
        raise RuntimeError(
            "Missing dependencies. In the wheat_rl environment run: pip install ultralytics"
        ) from exc

    if not torch.cuda.is_available():
        raise RuntimeError("PyTorch cannot see CUDA. Check the wheat_rl environment first.")

    print(f"\nGPU: {torch.cuda.get_device_name(0)}")
    print(f"PyTorch: {torch.__version__}")
    print("Starting fast YOLO classification training.")
    print("Batch=0.8 asks Ultralytics to auto-select a batch using about 80% GPU memory.")
    print("If the batch auto-selection is unsupported in your installed version, use batch=32.")

    # Pretrained YOLO classification model: fastest practical path to good accuracy.
    model = YOLO("yolo11s-cls.pt")
    model.train(
        data=str(DATA_READY),
        epochs=50,
        imgsz=224,
        batch=0.8,
        device=0,
        workers=4,
        amp=True,
        cache="disk",
        patience=8,
        pretrained=True,
        project=RUNS_DIR,
        name=RUN_NAME,
        exist_ok=False,
        val=True,
        plots=True,
        save=True,
        verbose=True,
    )

    print("\nTraining finished.")
    print(f"Best weights should be at: {Path(RUNS_DIR) / RUN_NAME / 'weights' / 'best.pt'}")

if __name__ == "__main__":
    prepare_data()
    answer = input("\nStart training now? Type YES to begin: ").strip()
    if answer == "YES":
        train()
    else:
        print("Dataset preparation complete. Training was not started.")
