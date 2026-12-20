"""Turns a saved report into a PDF. Only the snapshot is used, plus the photo."""
import re
from io import BytesIO
from xml.sax.saxutils import escape

import cv2
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Image, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app.extensions import db
from app.models import Image as ImageRow
from app.services.images import file_on_disk

INK = colors.HexColor("#14202B")
MUTED = colors.HexColor("#56636F")
RULE = colors.HexColor("#D5D9D4")
PRIMARY = colors.HexColor("#173A5E")
SEVERITY_BGR = {"Low": (114, 101, 74), "Medium": (0, 90, 138), "High": (14, 71, 180), "Critical": (27, 27, 142)}

styles = getSampleStyleSheet()
BODY = ParagraphStyle("body", parent=styles["BodyText"], fontSize=9.5, leading=13, textColor=INK)
SMALL = ParagraphStyle("small", parent=BODY, fontSize=8, leading=11, textColor=MUTED)
HEAD = ParagraphStyle("head", parent=BODY, fontName="Helvetica-Bold", fontSize=12, leading=16,
                      textColor=PRIMARY, spaceBefore=10, spaceAfter=4)
TITLE = ParagraphStyle("title", parent=BODY, fontName="Helvetica-Bold", fontSize=17, leading=22,
                       textColor=PRIMARY)
NOTICE = ParagraphStyle("notice", parent=BODY, fontName="Helvetica-Bold", textColor=colors.HexColor("#8A5A00"))


# The PDF uses the built-in Helvetica font, which has no Devanagari (Nepali) letters and
# cannot join them correctly. Drawing them would print wrong shapes, so each run of such
# text is replaced by a clear marker. The full text stays in the app and in the report data.
UNSUPPORTED_RUN = re.compile(r"[^\u0000-\u024F\u2000-\u206F\u20A0-\u20CF]+")
MARKER = "[text not shown in PDF]"


def printable(value):
    return UNSUPPORTED_RUN.sub(MARKER, str(value))


def text(value, default="-"):
    return escape(printable(value)) if value not in (None, "") else default


def p(value, style=BODY):
    return Paragraph(text(value), style)


def stamp(value):
    return value[:16].replace("T", " ") + " UTC" if value else "-"


def annotated_photo(detection):
    """The stored photo with numbered boxes, scaled to fit the page."""
    image = db.session.get(ImageRow, detection["image"]["id"])
    if image is None or not file_on_disk(image).is_file():
        return None
    picture = cv2.imread(str(file_on_disk(image)))
    if picture is None:
        return None
    height, width = picture.shape[:2]
    thick = max(2, width // 300)
    for number, found in enumerate(detection["detections"], start=1):
        box = found["bbox"]
        color = SEVERITY_BGR[found["severity"]]
        cv2.rectangle(picture, (box["x1"], box["y1"]), (box["x2"], box["y2"]), color, thick)
        size = max(18, width // 35)
        cv2.rectangle(picture, (box["x1"], box["y1"]), (box["x1"] + size, box["y1"] + size), color, -1)
        cv2.putText(picture, str(number), (box["x1"] + 3, box["y1"] + size - 4),
                    cv2.FONT_HERSHEY_SIMPLEX, size / 32, (255, 255, 255), max(1, thick - 1))
    ok, data = cv2.imencode(".jpg", picture, [cv2.IMWRITE_JPEG_QUALITY, 85])
    if not ok:
        return None
    scale = min(170 * mm / width, 105 * mm / height)
    return Image(BytesIO(data.tobytes()), width=width * scale, height=height * scale)


def grid(rows, widths, header=True):
    table = Table(rows, colWidths=widths, repeatRows=1 if header else 0)
    style = [("VALIGN", (0, 0), (-1, -1), "TOP"), ("LINEBELOW", (0, 0), (-1, -1), 0.4, RULE),
             ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
             ("LEFTPADDING", (0, 0), (-1, -1), 2)]
    if header:
        style.append(("LINEBELOW", (0, 0), (-1, 0), 0.8, PRIMARY))
    table.setStyle(TableStyle(style))
    return table


def render(report):
    s = report.snapshot
    where, det, review = s["location"], s["detection"], s["review"]
    out = [Paragraph(f"Damage Inspection Report", TITLE),
           p(f"{report.reference_code}  |  Version {report.version}  |  Generated {stamp(s['generated_at'])}", SMALL),
           Spacer(1, 4)]
    if det and det["is_simulated"]:
        out += [Paragraph("SIMULATED DETECTION: the damage results below were produced by a test "
                          "detector, not by the trained model. They must not be used as findings.", NOTICE),
                Spacer(1, 4)]

    accuracy = f"{where['accuracy_m']:.0f} m" if where["accuracy_m"] is not None else "not recorded"
    facts = [
        ["Inspection", p(s["inspection_code"]), "Category", p(s["category"].title())],
        ["Engineer", p(s["engineer"]["full_name"]), "Captured", p(stamp(s["captured_at"]))],
        ["Location", p(f"{where['latitude']:.6f}, {where['longitude']:.6f} ({where['source']})"),
         "GPS accuracy", p(accuracy)],
        ["Ward", p(where["ward_no"]), "Address", p(where["address"])],
        ["Status", p(s["status"].title()), "Overall severity", p(s["overall_severity"] or "None")],
    ]
    for row in facts:
        row[0], row[2] = p(row[0], SMALL), p(row[2], SMALL)
    out.append(grid(facts, [24 * mm, 62 * mm, 28 * mm, 56 * mm], header=False))
    if s["description"]:
        out += [Paragraph("Engineer's notes", HEAD), p(s["description"])]

    summ = s.get("summary")
    if summ:
        who = summ["by"]["full_name"] if summ["by"] else "an engineer"
        how = ("The starting draft was written with Gemini (an outside AI service), then "
               "checked and saved by " if summ["ai_assisted"] else "Written and saved by ")
        out += [Paragraph("Summary", HEAD), p(summ["text"]), p(f"{how}{who}.", SMALL)]

    out.append(Paragraph("Detection result", HEAD))
    if det is None:
        out.append(p("Detection has not run."))
    elif det["status"] == "failed":
        out.append(p(f"Detection failed: {det['error'] or 'unknown error'}"))
    else:
        out.append(p(f"Provider: {det['provider']} (model {det['model']['name']} {det['model']['version']})", SMALL))
        photo = annotated_photo(det)
        if photo:
            out += [Spacer(1, 4), photo, Spacer(1, 4)]
        if not det["detections"]:
            out.append(p("No damage was detected."))
        else:
            rows = [[p(h, SMALL) for h in ("No.", "Class", "Confidence", "Severity", "Size (approx.)", "Source")]]
            for number, d in enumerate(det["detections"], start=1):
                source = "Engineer" if d["severity_source"] == "engineer" else "Rule"
                size = d.get("size_mm")
                size_text = f"{size['width_mm']} x {size['height_mm']} mm" if size else "-"
                rows.append([p(number), p(d["class_name"]), p(f"{d['confidence']:.0%}"),
                             p(d["severity"]), p(size_text), p(source)])
            out.append(grid(rows, [12 * mm, 42 * mm, 24 * mm, 24 * mm, 40 * mm, 20 * mm]))
            pr = s.get("priority")
            if pr:
                basis = ("real size from the photo scale" if pr["basis"] == "mm"
                         else "the share of the photo covered, because no scale was set")
                out.append(p(f"Priority: {pr['level']} (score {pr['score']} of 100). Severity judged on {basis}. "
                             "Severity bands are a draft pending confirmation.", SMALL))
            ctx = s.get("context")
            if ctx:
                road = ctx["road"]
                road_text = (f"{road['class']} road" + (f" ({road['name']})" if road["name"] else "")
                             if road else "no mapped road")
                places = ", ".join(f"{q['kind']} {q['distance_m']} m" for q in ctx["places"]) or "none"
                out.append(p(f"Surroundings (OpenStreetMap, within {ctx['road_radius_m']} m for the road and "
                             f"{ctx['place_radius_m']} m for places): {road_text}; places nearby: {places}. "
                             "Map data may be incomplete.", SMALL))
            scale = s.get("scale")
            if scale:
                out.append(p(f"Scale: a {scale['length_mm']:g} mm reference spans {scale['length_px']:g} px on the photo "
                             f"({scale['mm_per_px']:g} mm per px), marked by "
                             f"{scale['set_by']['full_name'] if scale['set_by'] else 'unknown'}. "
                             "Sizes are the width and height of each marked box, accurate only if the "
                             "reference and the damage lie in the same plane.", SMALL))
            else:
                out.append(p("No scale was set on the photo, so sizes are not given.", SMALL))
            changes = [(n, d, c) for n, d in enumerate(det["detections"], 1) for c in d["changes"]]
            if changes:
                out.append(Paragraph("Severity changes by engineer", HEAD))
                rows = [[p(h, SMALL) for h in ("No.", "Change", "By", "When", "Reason")]]
                for n, d, c in changes:
                    rows.append([p(n), p(f"{c['old_severity']} to {c['new_severity']}"),
                                 p(c["by"]["full_name"] if c["by"] else None),
                                 p(stamp(c["at"])), p(c["reason"])])
                out.append(grid(rows, [12 * mm, 32 * mm, 32 * mm, 34 * mm, 40 * mm]))

    out.append(Paragraph("Engineer review", HEAD))
    if review is None:
        out.append(p("Not reviewed yet."))
    else:
        outcome = "Maintenance required" if review["outcome"] == "maintenance_required" else "No action needed"
        out += [p(f"{outcome}, by {review['reviewer']['full_name']} on {stamp(review['reviewed_at'])}."),
                p(review["remarks"])]

    out += [Spacer(1, 8), p("Severity is a provisional rating from the size of each marked area; it does "
                            "not use detection confidence. The engineer's review is final.", SMALL)]

    buffer = BytesIO()
    SimpleDocTemplate(buffer, pagesize=A4, leftMargin=20 * mm, rightMargin=20 * mm,
                      topMargin=18 * mm, bottomMargin=18 * mm,
                      title=f"{report.reference_code} v{report.version}",
                      author="Smart Municipal").build(out)
    return buffer.getvalue()
