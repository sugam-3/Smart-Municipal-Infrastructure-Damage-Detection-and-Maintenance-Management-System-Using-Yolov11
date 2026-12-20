# Dataset guide for the AI team

The system, the app and the severity rules already use these four classes. The model must use exactly the same names.

| id | Class | Used for inspections of |
| --- | --- | --- |
| 0 | Pothole | road |
| 1 | Road Crack | road |
| 2 | Building Crack | building |
| 3 | Bridge Crack | bridge |

## 1. Collecting photos

- **Use a phone camera, like the app does.** The app takes photos with the camera only. Training on photos taken the same way gives the fairest results.
- **Vary everything:** many different places and surfaces, dry and wet, sun and shade, morning and evening, near (about 1 m) and far (about 3 m), straight-on and a little angled. A model trained on one street learns that street.
- **Add a size reference to some photos.** The app measures damage by tapping the two ends of an object of known length (an A4 sheet, 297 mm, or a ruler) lying beside the damage. Take a good share of photos (about a third) with such an object in the same plane, so you can also test measuring end to end. Do not label the reference object.
- **Include photos with no damage** (about 5 to 10% of the set), including things that look like damage: patches, manhole covers, shadows, wet spots, paint lines, joints. These teach the model what is not damage. Each gets an empty label file.
- **A rough start:** about 100 labelled outlines per class is the least that makes a first training worth trying; several hundred per class is a better aim. More varied photos beat more photos of the same spot. These are rules of thumb, not guarantees.
- **Keep the original files.** Never resize or edit them. Use unique file names. Keep a small table (CSV) with the file name, date, place (ward), who took it and the weather.
- **Public datasets** can add variety, but check their licence, and mix with local photos rather than replacing them: roads elsewhere look different from yours. **Test only on your own local photos.**

## 2. Safety and privacy

- Do not stand on a live road or a bridge deck with traffic. Take photos from the side, or with someone watching traffic.
- Ask permission for private buildings. Some bridges and public buildings restrict photography.
- Avoid faces and number plates. If one is clear in a photo, leave it out of the set.
- Remove location data (EXIF) before sharing photos outside the team.

## 3. Labelling

- **Draw an outline (polygon) around each damaged area**, one outline per separate damage. For a crack, a thin outline along the crack. Do not draw a box around a diagonal crack.
- Label every visible damage in the photo, not only the biggest. A missed label teaches the model that real damage is background.
- Agree one rule for the team before starting (for example: the smallest crack worth labelling; what counts as a pothole versus a patch) and write it down. Two people labelling the same ten photos and comparing is a good test of the rule.
- **Tools:** CVAT, Roboflow or Label Studio, exporting in "YOLO segmentation" format. If you label with boxes to save time, the notebook can turn them into outlines with SAM, but check the results by eye.

## 4. Folder layout and label format

```
dataset/
  images/train/*.jpg   images/val/*.jpg   images/test/*.jpg
  labels/train/*.txt   labels/val/*.txt   labels/test/*.txt
```
One `.txt` per photo with the same name. Each line is one damage:
`class_id x1 y1 x2 y2 x3 y3 ...` with every value between 0 and 1 (the point's position divided by the photo width or height).
A photo with no damage has an empty `.txt`.

## 5. Splitting (this matters more than it looks)

- Split about 70% train, 20% val, 10% test.
- **Split by place, not by photo.** If three photos of the same crack land in train, val and test, the test scores look better than they are. Put all photos of one spot in the same split.
- The **test set is used once**, at the end, for the numbers you report. Never tune the model on it.
- Run `python check_dataset.py path\to\dataset` before every training. It catches wrong class ids, boxes instead of outlines, values outside 0 to 1, missing labels, and the same photo in two splits.

## 6. What to report

Report the test numbers from the notebook (mask and box mAP, per class), plus a short written list of where the model fails
(for example thin cracks in shadow, wet patches called potholes). Say how many photos and from how many places the test set has.
Do not quote a number from the validation set as the final accuracy.
