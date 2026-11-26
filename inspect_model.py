
from pathlib import Path
import pickletools

p = Path(r"C:\wheat_ai_project\models\resnet50_0.497.pkl")

print("Exists:", p.exists())

if p.exists():
    print("Size:", round(p.stat().st_size / (1024 * 1024), 2), "MB")

    with p.open("rb") as f:
        header = f.read(64)

    print("First 64 bytes:", repr(header))

    try:
        with p.open("rb") as f:
            for opcode, arg, pos in pickletools.genops(f):
                print(pos, opcode.name, repr(arg)[:120])
                if pos > 300:
                    break
    except Exception as e:
        print("Pickle inspection:", type(e).__name__, str(e))
