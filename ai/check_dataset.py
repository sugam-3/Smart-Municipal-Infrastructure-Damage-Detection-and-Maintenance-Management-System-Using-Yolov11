"""Checks a YOLO segmentation dataset before training and says what to fix.

Usage (any computer with Python 3, no extra packages needed):
    python check_dataset.py path\\to\\dataset

Expected layout:
    dataset/images/train|val|test/*.jpg      (test is optional but strongly advised)
    dataset/labels/train|val|test/*.txt      (same file name as the photo)

Each label line is:  class_id x1 y1 x2 y2 x3 y3 ...   (the outline, every value from 0 to 1)
Class ids must match the system:  0 Pothole, 1 Road Crack, 2 Building Crack, 3 Bridge Crack.
An empty label file means "this photo has no damage" (a useful negative example).
Exit code 0 = no errors, 1 = errors found (warnings never fail the check).
"""
import hashlib
import sys
from collections import Counter, defaultdict
from pathlib import Path

CLASSES = {0: "Pothole", 1: "Road Crack", 2: "Building Crack", 3: "Bridge Crack"}
SPLITS = ("train", "val", "test")
IMAGE_TYPES = {".jpg", ".jpeg", ".png"}
MIN_PER_CLASS_TRAIN = 100  # rule of thumb for a first model, not a guarantee


def read_label(path):
    """(list of (class_id, points), list of problems)."""
    rows, problems = [], []
    for number, line in enumerate(path.read_text().splitlines(), start=1):
        if not line.strip():
            continue
        parts = line.split()
        try:
            class_id = int(parts[0])
            values = [float(v) for v in parts[1:]]
        except ValueError:
            problems.append(f"line {number}: not numbers")
            continue
        if class_id not in CLASSES:
            problems.append(f"line {number}: class id {class_id} is not 0 to 3")
        elif len(values) < 6 or len(values) % 2:
            problems.append(f"line {number}: a polygon needs at least 3 points (x y pairs); "
                            "this looks like a box or is cut short")
        elif any(not 0 <= v <= 1 for v in values):
            problems.append(f"line {number}: coordinates must be between 0 and 1 (divide by the photo size)")
        else:
            rows.append((class_id, values))
    return rows, problems


def polygon_area(values):
    points = list(zip(values[0::2], values[1::2]))
    twice = sum(x1 * y2 - x2 * y1 for (x1, y1), (x2, y2) in zip(points, points[1:] + points[:1]))
    return abs(twice) / 2


def main(root):
    root = Path(root)
    errors, warnings = [], []
    per_split = {}
    hashes = defaultdict(list)
    for split in SPLITS:
        image_dir, label_dir = root / "images" / split, root / "labels" / split
        if not image_dir.is_dir():
            (errors if split in ("train", "val") else warnings).append(f"missing folder images/{split}")
            continue
        images = sorted(p for p in image_dir.iterdir() if p.suffix.lower() in IMAGE_TYPES)
        counts, empty, tiny = Counter(), 0, 0
        for image in images:
            hashes[hashlib.sha256(image.read_bytes()).hexdigest()].append(f"{split}/{image.name}")
            label = label_dir / (image.stem + ".txt")
            if not label.is_file():
                errors.append(f"{split}/{image.name}: no label file (use an empty .txt for no damage)")
                continue
            rows, problems = read_label(label)
            errors += [f"{split}/{label.name}: {p}" for p in problems]
            if not rows and not problems:
                empty += 1
            for class_id, values in rows:
                counts[CLASSES[class_id]] += 1
                if polygon_area(values) < 0.0002:
                    tiny += 1
        stems = {p.stem for p in images}
        for label in label_dir.glob("*.txt") if label_dir.is_dir() else []:
            if label.stem not in stems:
                warnings.append(f"{split}/{label.name}: label without a photo")
        if tiny:
            warnings.append(f"{split}: {tiny} very tiny outline(s); check they are real damage")
        per_split[split] = (len(images), empty, counts)

    for paths in hashes.values():
        splits = {p.split("/")[0] for p in paths}
        if len(paths) > 1 and len(splits) > 1:
            errors.append("the same photo is in several splits (leak): " + ", ".join(paths))
        elif len(paths) > 1:
            warnings.append("exact duplicate photos: " + ", ".join(paths))

    print(f"Dataset: {root}")
    for split, (n, empty, counts) in per_split.items():
        total = sum(counts.values())
        print(f"  {split:5s} {n:5d} photos, {empty} without damage, {total} outlines "
              + ", ".join(f"{name} {counts[name]}" for name in CLASSES.values()))
    if "train" in per_split:
        for name in CLASSES.values():
            have = per_split["train"][2][name]
            if have < MIN_PER_CLASS_TRAIN:
                warnings.append(f"train has only {have} {name} outlines; aim for {MIN_PER_CLASS_TRAIN}+ (more is better)")
    if "train" in per_split and "val" in per_split:
        t, v = per_split["train"][0], per_split["val"][0]
        if t and not 0.1 <= v / (t + v) <= 0.35:
            warnings.append(f"validation is {v / (t + v):.0%} of train+val; about 15 to 25% is usual")
    if "test" not in per_split:
        warnings.append("no test split: keep a set of photos (from places not in train) for the final honest numbers")
    for w in warnings:
        print("WARNING:", w)
    for e in errors[:60]:
        print("ERROR:", e)
    if len(errors) > 60:
        print(f"... and {len(errors) - 60} more errors")
    print("RESULT:", "no errors." if not errors else f"{len(errors)} error(s) to fix before training.")
    return 1 if errors else 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    sys.exit(main(sys.argv[1]))
