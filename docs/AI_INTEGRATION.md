# AI integration: how the trained model plugs into the system

Status: **the system is ready for a model; no model exists yet.** Every detection today comes from `MockDetectionProvider` and is
labelled "Simulated" in the app, the API (`is_simulated`) and every PDF. The phone never talks to the model; only the backend does.

## What is already built (step 8.7)
- `backend/app/detection/yolo.py`: `YoloDetectionProvider`, loaded only when `DETECTION_PROVIDER=yolo`. It runs the model,
  checks that the class names are the system's four (Pothole, Road Crack, Building Crack, Bridge Crack), keeps only classes that
  fit the inspection's category, clamps boxes to the photo, keeps outlines (at most 200 points), and reports the model file name
  and a fingerprint of the weights as its version.
- Outlines are stored (`detections.polygon_json`), returned by the API and used to compute the area in mm² when a scale is set.
- The backend refuses to start with `DETECTION_PROVIDER=yolo` unless `YOLO_MODEL_PATH` is an existing file.
- The provider is tested with a stand-in model (`tests/test_yolo_provider.py`). It has **not** been run with real weights or
  with the real `ultralytics` library, because no model exists yet. Expect to fix small things on first real use.

## Hand-over from the AI team
See `ai/README.md`: dataset guide, dataset checker, Colab notebook, model checker. They give the system team `best.pt` and a
`report.json` with test-set numbers.

## When a model arrives (system team)
1. Run `python ai\check_model.py best.pt <photos>`; fix any PROBLEM it prints.
2. Put `DETECTION_PROVIDER=yolo`, `YOLO_MODEL_PATH` and `YOLO_CONFIDENCE` in `backend\.env`; `pip install -r requirements-model.txt`.
3. Check speed on the laptop (a detection should finish in a few seconds) and the confidence threshold.
4. Re-run `python -m pytest -q`, then try real photos in the app. The "damage no longer detected" repair check starts working.
5. Decide with the supervisor whether severity stays box/size based (draft bands in `config/severity_bands.py`).
6. State accuracy in the report from the **test-set** numbers only, with the failure cases.

## Things still to decide
Maximum photo size, confidence threshold, and whether to also use the outline (not only the box) for severity.
