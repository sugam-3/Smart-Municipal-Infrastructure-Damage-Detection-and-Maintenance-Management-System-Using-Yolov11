"""Checks a trained model against what the Smart Municipal system expects, before it is switched on.

Usage (needs:  pip install ultralytics):
    python check_model.py path\\to\\best.pt path\\to\\folder_of_test_photos

It confirms the class names, runs the model on the photos, prints what it finds, and saves
preview pictures in a folder named model_check_preview next to the photos.
It does NOT measure accuracy: use the Colab notebook's test numbers for that.
"""
import sys
from pathlib import Path

EXPECTED = ["Pothole", "Road Crack", "Building Crack", "Bridge Crack"]


def main(weights, photos):
    from ultralytics import YOLO

    model = YOLO(weights)
    names = [model.names[i] for i in sorted(model.names)]
    print("Model classes:", names)
    unknown = sorted(set(names) - set(EXPECTED))
    if unknown:
        sys.exit(f"PROBLEM: classes the system does not know: {unknown}. Retrain with exactly {EXPECTED}.")
    if names != EXPECTED:
        print(f"NOTE: the order differs from {EXPECTED}. The system uses the names, so this is allowed,"
              " but keep the order in future datasets to avoid mistakes.")
    files = sorted(p for p in Path(photos).iterdir() if p.suffix.lower() in {".jpg", ".jpeg", ".png"})
    if not files:
        sys.exit("No photos found in that folder.")
    out = Path(photos) / "model_check_preview"
    no_outline = 0
    for photo in files:
        result = model.predict(str(photo), conf=0.25, verbose=False, save=True,
                               project=str(out), name=".", exist_ok=True)[0]
        found = [(names[int(c)], float(s)) for c, s in zip(result.boxes.cls, result.boxes.conf)]
        if found and result.masks is None:
            no_outline += 1
        print(f"{photo.name}: " + (", ".join(f"{n} {s:.0%}" for n, s in found) or "nothing found"))
    if no_outline:
        print(f"PROBLEM: {no_outline} photo(s) had boxes but no outlines. This is not a segmentation model;"
              " train with a -seg model (for example yolo11n-seg.pt).")
    print("Preview pictures:", out)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
