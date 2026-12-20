# AI part of Smart Municipal

This folder is the hand-over between the system team and the AI team.

| File | For |
| --- | --- |
| `DATASET_GUIDE.md` | How to collect, label and split the photos so the model fits the system |
| `check_dataset.py` | Checks a dataset folder before training (no extra packages needed) |
| `notebooks/train_yolo_seg.ipynb` | Google Colab notebook: optional SAM outlines, training, honest test numbers, previews |
| `check_model.py` | Checks a trained `best.pt` against what the system expects (needs `pip install ultralytics`) |

## The flow

1. Collect and label photos following `DATASET_GUIDE.md`.
2. `python ai\check_dataset.py path\to\dataset`  until it says "no errors".
3. Train in Colab with the notebook. Keep `best.pt`, `report.json` and your written list of failures.
4. `python ai\check_model.py best.pt path\to\some_test_photos`  to confirm class names and outlines.
5. Give `best.pt` to the system team.

## Switching the model on in the system (system team)

Nothing needs to change in the app. In `backend\.env`:
```
DETECTION_PROVIDER=yolo
YOLO_MODEL_PATH=C:\path\to\best.pt
YOLO_CONFIDENCE=0.25
```
then `pip install -r requirements-model.txt` in the backend venv, and restart the backend. The backend refuses to start with
`yolo` if the file is missing, so a mistake is loud, not silent. Never commit `best.pt` or `.env` to GitHub (use Drive).
Results then stop being labelled "Simulated", and every report records the model file's name and a short fingerprint of its weights.

## What the system does with the model's output

- Each damage: class, confidence, box and outline (polygon).
- With a scale set on the photo: size in mm, and the area of the outline in cm².
- Severity bands and priority come from the rules engine (draft values, to be confirmed by the supervisor).
- Only classes that fit the inspection's category are kept (a bridge photo never reports a pothole).
- The repair check "damage no longer detected" starts working with a real model.
- The model is trained only offline. The phone never talks to it.

## Honest limits to state in the report

Accuracy depends on the photos used. Say how many photos and places were used, report test numbers (not validation),
and list failure cases. The system never decides repairs: an engineer reviews every detection.
