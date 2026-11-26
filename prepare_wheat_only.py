
from pathlib import Path
from collections import Counter
import xml.etree.ElementTree as ET

base = Path(
    r"C:\Wheat and pest detection\IP102_v1.1\Detection\VOC2007"
)
xml_dir = base / "Annotations" / "Annotations"

candidate_ids = {
    24: "aphids",
    27: "english grain aphid",
    28: "green bug",
    29: "bird cherry-oat aphid",
    30: "wheat blossom midge",
    31: "penthaleus major",
    33: "wheat phloeothrips",
    34: "wheat sawfly",
}

counts = Counter()
images_per_class = Counter()
bad_xml = []

for xml_file in xml_dir.glob("*.xml"):
    try:
        root = ET.parse(xml_file).getroot()
        seen = set()

        for obj in root.findall("object"):
            name = (obj.findtext("name") or "").strip()
            if name.isdigit():
                class_id = int(name)
                counts[class_id] += 1
                seen.add(class_id)

        images_per_class.update(seen)

    except ET.ParseError as exc:
        bad_xml.append((xml_file.name, str(exc)))

print("WHEAT CANDIDATE AUDIT")
for class_id, name in candidate_ids.items():
    print(
        f"XML ID {class_id:3} | {name:25} | "
        f"boxes={counts[class_id]:5} | "
        f"images={images_per_class[class_id]:5}"
    )

print("\nDistinct numeric IDs:", len(counts))
print("Malformed XML files:", len(bad_xml))
for filename, error in bad_xml[:10]:
    print(filename, error)
