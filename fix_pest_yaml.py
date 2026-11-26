
from pathlib import Path

out = Path(r"C:\wheat_ai_project\datasets\wheat_pests")
yaml_path = out / "data.yaml"

lines = [
    f"path: '{out.as_posix()}'",
    "train: images/train",
    "val: images/val",
    "test: images/test",
    "names:"
]

for class_id in range(102):
    lines.append(f"  {class_id}: 'class_{class_id}'")

yaml_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
print("Updated:", yaml_path)
print("Defined 102 contiguous class IDs: 0-101")
