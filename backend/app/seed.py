"""`flask seed`: demo accounts and records for development. All data is invented."""
import hashlib
import os
from datetime import timedelta
from pathlib import Path

import click
from flask import current_app
from flask.cli import with_appcontext
from werkzeug.security import generate_password_hash

from app.extensions import db
from app.models import (
    AuditLog,
    Detection,
    DetectionRun,
    Image,
    Inspection,
    MaintenanceTask,
    TaskStatusHistory,
    User,
)
from app.utils.images import placeholder_png
from app.utils.time import utcnow

USERS = [
    # key, name, email, role, account status
    ("admin", "Demo Administrator", "admin@smartmunicipal.test", "admin", "active"),
    ("engineer", "Demo Engineer", "engineer@smartmunicipal.test", "engineer", "active"),
    ("officer", "Demo Officer", "officer@smartmunicipal.test", "officer", "active"),
    ("officer2", "Second Officer", "officer2@smartmunicipal.test", "officer", "active"),
    ("pending", "New Applicant", "pending@smartmunicipal.test", None, "pending"),
]

# Approximate points around Kathmandu valley; ward numbers are invented.
# category, class, severity, confidence, latitude, longitude, ward, task status
INSPECTIONS = [
    ("road", "Pothole", "High", 0.92, 27.7041, 85.3145, 11, "assigned"),
    ("bridge", "Bridge Crack", "Critical", 0.88, 27.6915, 85.3206, 4, "in_progress"),
    ("road", "Road Crack", "Medium", 0.81, 27.7172, 85.3240, 9, "completed"),
    ("building", "Building Crack", "Low", 0.67, 27.6766, 85.3162, 3, None),
    ("road", "Pothole", "Medium", 0.79, 27.6710, 85.3240, 5, "pending"),
    ("road", None, None, None, 27.7100, 85.3300, 7, None),  # no damage found
]

PRIORITY = {"Low": "low", "Medium": "normal", "High": "high", "Critical": "urgent"}
STEPS = ["pending", "assigned", "in_progress", "completed"]
WIDTH, HEIGHT, BOX = 640, 480, (200, 180, 440, 330)


def save_placeholder(name, uploader, **owner):
    """Write a placeholder photo to the upload folder and return its database row."""
    folder = Path(current_app.config["UPLOAD_FOLDER"]) / "seed"
    folder.mkdir(parents=True, exist_ok=True)
    content = placeholder_png(WIDTH, HEIGHT, BOX)
    (folder / name).write_bytes(content)
    return Image(
        file_path=f"seed/{name}",
        mime_type="image/png",
        size_bytes=len(content),
        width=WIDTH,
        height=HEIGHT,
        sha256=hashlib.sha256(content).hexdigest(),
        uploaded_by=uploader.id,
        **owner,
    )


def add_task(number, inspection, status, users):
    engineer, officer = users["engineer"], users["officer"]
    assigned = status != "pending"
    task = MaintenanceTask(
        reference_code=f"MT-{inspection.created_at.year}-{number:04d}",
        inspection=inspection,
        created_by=engineer.id,
        priority=PRIORITY[inspection.overall_severity],
        status=status,
        instructions="Inspect the marked area and repair.",
        due_date=(utcnow() + timedelta(days=number + 1)).date(),
    )
    if assigned:
        task.assigned_to = officer.id
        task.approved_by = engineer.id
        task.approved_at = utcnow()
    db.session.add(task)
    db.session.flush()

    previous = None
    for step in STEPS[: STEPS.index(status) + 1]:
        actor = officer if step in ("in_progress", "completed") else engineer
        task.history.append(
            TaskStatusHistory(from_status=previous, to_status=step, changed_by=actor.id)
        )
        previous = step

    if status == "completed":
        task.completed_at = utcnow()
        task.repair_remarks = "Repair completed and area cleared."
        db.session.add(
            save_placeholder(
                f"repair-{number}.png", officer, task=task, kind="post_repair"
            )
        )


def add_inspection(number, row, users, now):
    category, class_name, severity, confidence, lat, lng, ward, task_status = row
    engineer = users["engineer"]
    when = now - timedelta(days=len(INSPECTIONS) - number)
    inspection = Inspection(
        reference_code=f"INS-{when.year}-{number:04d}",
        engineer=engineer,
        category=category,
        description="Sample record",
        latitude=lat,
        longitude=lng,
        location_source="gps",
        gps_accuracy_m=8,
        ward_no=ward,
        status="reviewed" if task_status else "completed",
        detection_status="damage_found" if class_name else "no_damage",
        overall_severity=severity,
        review_outcome="maintenance_required" if task_status else None,
        reviewed_by=engineer.id if task_status else None,
        reviewed_at=when if task_status else None,
        captured_at=when,
        created_at=when,
    )
    image = save_placeholder(
        f"inspection-{number}.png", engineer, inspection=inspection, kind="inspection"
    )
    run = DetectionRun(
        inspection=inspection,
        image=image,
        provider="mock",
        model_name="sample-data",
        model_version="1.0",
        is_simulated=True,
        status="completed",
        finished_at=when,
    )
    db.session.add_all([inspection, image, run])
    if class_name:
        x1, y1, x2, y2 = BOX
        run.detections.append(
            Detection(
                class_name=class_name,
                confidence=confidence,
                x1=x1,
                y1=y1,
                x2=x2,
                y2=y2,
                severity=severity,
                system_severity=severity,
            )
        )
    db.session.flush()
    if task_status:
        add_task(number, inspection, task_status, users)


def seed_database(password):
    """Insert the sample data in one transaction. Returns False if users exist."""
    if db.session.query(User).first() is not None:
        return False

    try:
        password_hash = generate_password_hash(password)
        users = {}
        for key, name, email, role, status in USERS:
            users[key] = User(
                full_name=name,
                email=email,
                role=role,
                account_status=status,
                password_hash=password_hash,
            )
        db.session.add_all(users.values())
        db.session.flush()

        now = utcnow()
        for number, row in enumerate(INSPECTIONS, start=1):
            add_inspection(number, row, users, now)

        db.session.add(
            AuditLog(
                actor_id=users["admin"].id,
                action="sample_data_loaded",
                entity_type="system",
            )
        )
        db.session.commit()
        # Sample inspections get a first report, so the Reports screen is not empty.
        from app.services import reports

        reports.backfill(users["admin"])
    except Exception:
        db.session.rollback()  # all or nothing
        raise
    return True


@click.command("seed")
@with_appcontext
def seed_command():
    """Load demo users and sample records into an empty database."""
    password = os.environ.get("SEED_PASSWORD", "")
    if len(password) < 8:
        raise click.ClickException(
            "Set SEED_PASSWORD (at least 8 characters) in backend/.env."
        )
    if seed_database(password):
        click.echo("Sample data loaded. Demo accounts:")
        for _, _, email, role, status in USERS:
            click.echo(f"  {email}  ({role or status})")
    else:
        click.echo("Users already exist, so nothing was changed.")


@click.command("backfill-reports")
@with_appcontext
def backfill_reports_command():
    """Create a first report for inspections made before reports existed."""
    from app.services import reports

    admin = db.session.query(User).filter_by(role="admin", account_status="active").first()
    if admin is None:
        raise click.ClickException("No active administrator found.")
    click.echo(f"Reports created: {reports.backfill(admin)}")


@click.command("reset-demo")
@click.option("--yes", is_flag=True, help="Confirm that ALL data and uploaded photos will be erased.")
@with_appcontext
def reset_demo_command(yes):
    """Erase every record and uploaded photo, then load the sample data again."""
    import shutil
    from pathlib import Path

    from flask import current_app

    password = os.environ.get("SEED_PASSWORD", "")
    if len(password) < 8:
        raise click.ClickException("Set SEED_PASSWORD (at least 8 characters) in backend/.env.")
    if not yes:
        raise click.ClickException("This erases everything. Run again with --yes to confirm.")
    for table in reversed(db.metadata.sorted_tables):
        db.session.execute(table.delete())
    db.session.commit()
    uploads = Path(current_app.config["UPLOAD_FOLDER"])
    if uploads.exists():
        for child in uploads.iterdir():
            shutil.rmtree(child) if child.is_dir() else child.unlink()
    seed_database(password)
    click.echo("Demo data reset. Accounts are the same as after `flask seed`.")
