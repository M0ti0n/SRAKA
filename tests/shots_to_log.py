"""Prints the pictures of the window as text, for whoever can only read the log of the run (an AI agent).
Back to pictures: take the lines between BEGIN and END and decode them as base64."""
import base64
import io
from pathlib import Path

from PIL import Image

for p in sorted(Path("shots").glob("*.png")):
    b = io.BytesIO()
    Image.open(p).convert("RGB").quantize(64).save(b, "PNG", optimize=True)
    print("BEGIN", p.name)
    t = base64.b64encode(b.getvalue()).decode()
    print("\n".join(t[i:i + 4000] for i in range(0, len(t), 4000)))
    print("END")
