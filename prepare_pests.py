
from pathlib import Path
from collections import Counter
import xml.etree.ElementTree as ET
import random
import shutil

# Dataset paths confirmed from your screenshots
BASE = Path(r"C:\Wheat and pest detection\IP102_v1.1\Detection\VOC2007")

XML_DIR = BASE / "Annotations" / "Annotations"
IMAGE_DIR = BASE / "JPEGImages"
SPLIT_DIR = BASE / "ImageSets" / "Main"

# Output dataset: keep the original data untouched
OUT = Path(r"C:\wheat_ai_project\datasets\wheat_pests")

SEED = 42
VAL_RATIO = 0.20

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp"}

def read_ids(filename):
    path = SPLIT_DIR / filename
    if not path.exists():
        raise FileNotFoundError(f"Missing split file: {path}")
    return [
        line.strip().split()[0]
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]

def find_images():
    result = {}
    for p in IMAGE_DIR.rglob("*"):
        if p.is_file() and p.suffix.lower() in IMAGE_EXTENSIONS:
            result.setdefault(p.stem, p)
    return result

def parse_annotation(xml_path):
    root = ET.parse(xml_path).getroot()
    size = root.find("size")
    if size is None:
        raise ValueError(f"Missing size in {xml_path}")

    width = float(size.findtext("width", "0"))
    height = float(size.findtext("height", "0"))

    if width <= 0 or height <= 0:
        raise ValueError(f"Invalid image dimensions in {xml_path}")

    objects = []
    for obj in root.findall("object"):
        name = (obj.findtext("name") or "").strip()
        box = obj.find("bndbox")
        if not name or box is None:
            continue

        xmin = float(box.findtext("xmin", "0"))
        ymin = float(box.findtext("ymin", "0"))
        xmax = float(box.findtext("xmax", "0"))
        ymax = float(box.findtext("ymax", "0"))

        # Clamp coordinates to the image dimensions
        xmin = max(0, min(xmin, width))
        xmax = max(0, min(xmax, width))
        ymin = max(0, min(ymin, height))
        ymax = max(0, min(ymax, height))

        if xmax <= xmin or ymax <= ymin:
            continue

        objects.append((name, xmin, ymin, xmax, ymax))

    return width, height, objects

def main():
    if not XML_DIR.exists():
        raise FileNotFoundError(f"XML folder not found: {XML_DIR}")
    if not IMAGE_DIR.exists():
        raise FileNotFoundError(f"Image folder not found: {IMAGE_DIR}")

    image_map = find_images()
    xml_map = {p.stem: p for p in XML_DIR.glob("*.xml")}

    trainval_ids = list(dict.fromkeys(read_ids("trainval.txt")))
    test_ids = list(dict.fromkeys(read_ids("test.txt")))

    print("Images found:", len(image_map))
    print("XML files found:", len(xml_map))
    print("Official trainval IDs:", len(trainval_ids))
    print("Official test IDs:", len(test_ids))

    # Audit annotation class names and image/XML matching
    class_counts = Counter()
    missing_images = []
    usable = []

    for image_id in sorted(set(trainval_ids + test_ids)):
        xml_path = xml_map.get(image_id)
        image_path = image_map.get(image_id)

        if xml_path is None or image_path is None:
            missing_images.append(image_id)
            continue

        try:
            _, _, objects = parse_annotation(xml_path)
        except Exception as exc:
            print("Bad annotation:", xml_path.name, exc)
            continue

        if not objects:
            continue

        usable.append(image_id)
        class_counts.update(obj[0] for obj in objects)

    print("\nAnnotation class names:", len(class_counts))
    print("Most common class names:", class_counts.most_common(20))
    print("Missing image/XML pairs:", len(missing_images))
    if missing_images:
        print("Examples:", missing_images[:10])

    if not class_counts:
        raise RuntimeError("No usable annotated objects found.")

    # Keep numeric IDs as class IDs when possible. Otherwise assign IDs
    # in sorted order and write an explicit class mapping.
    labels = sorted(class_counts.keys())
    if all(name.isdigit() for name in labels):
        ids = sorted(int(name) for name in labels)
        if ids != list(range(max(ids) + 1)):
            print("WARNING: numeric class IDs are not contiguous:", ids)
        class_to_id = {str(i): i for i in ids}
    else:
        class_to_id = {name: i for i, name in enumerate(labels)}

    # Use official trainval list; split it into train and validation.
    test_set = set(test_ids)
    candidates = [
        i for i in trainval_ids
        if i in usable and i not in test_set
    ]

    rng = random.Random(SEED)
    rng.shuffle(candidates)
    n_val = max(1, round(len(candidates) * VAL_RATIO)) if len(candidates) > 1 else 0
    val_set = set(candidates[:n_val])
    train_set = set(candidates[n_val:])
    final_test = [i for i in test_ids if i in usable]

    split_ids = {
        "train": sorted(train_set),
        "val": sorted(val_set),
        "test": sorted(set(final_test)),
    }

    # Avoid accidentally mixing old labels with a new conversion.
    for split in split_ids:
        (OUT / "images" / split).mkdir(parents=True, exist_ok=True)
        (OUT / "labels" / split).mkdir(parents=True, exist_ok=True)

    for split, ids_for_split in split_ids.items():
        for image_id in ids_for_split:
            image_path = image_map[image_id]
            xml_path = xml_map[image_id]
            width, height, objects = parse_annotation(xml_path)

            destination_image = OUT / "images" / split / image_path.name
            destination_label = OUT / "labels" / split / f"{image_id}.txt"

            shutil.copy2(image_path, destination_image)

            lines = []
            for name, xmin, ymin, xmax, ymax in objects:
                if name not in class_to_id:
                    continue

                class_id = class_to_id[name]
                x_center = ((xmin + xmax) / 2) / width
                y_center = ((ymin + ymax) / 2) / height
                box_width = (xmax - xmin) / width
                box_height = (ymax - ymin) / height

                lines.append(
                    f"{class_id} {x_center:.6f} {y_center:.6f} "
                    f"{box_width:.6f} {box_height:.6f}"
                )

            destination_label.write_text(
                "\n".join(lines) + ("\n" if lines else ""),
                encoding="utf-8"
            )

    # Create explicit class mapping for later semantic verification
    mapping = {
        str(class_id): name
        for name, class_id in class_to_id.items()
    }
    (OUT / "class_mapping.txt").write_text(
        "\n".join(f"{k}: {v}" for k, v in mapping.items()),
        encoding="utf-8"
    )

    # Write YOLO dataset configuration
    yaml_lines = [
        f"path: '{OUT.as_posix()}'",
        "train: images/train",
        "val: images/val",
        "test: images/test",
        "names:"
    ]
    for class_id in sorted(mapping, key=int):
        yaml_lines.append(f"  {class_id}: 'class_{class_id}'")

    (OUT / "data.yaml").write_text(
        "\n".join(yaml_lines) + "\n",
        encoding="utf-8"
    )

    print("\nConversion complete.")
    print("Output:", OUT)
    print("Train:", len(split_ids["train"]))
    print("Validation:", len(split_ids["val"]))
    print("Test:", len(split_ids["test"]))
    print("Classes:", len(mapping))
    print("Class mapping:", OUT / "class_mapping.txt")
    print("Dataset YAML:", OUT / "data.yaml")
    print("\nIMPORTANT: verify class_mapping.txt before training.")

if __name__ == "__main__":
    main()
