from flask import Response
from flask_jwt_extended import current_user
from flask_smorest import Blueprint

from app.middleware.auth import login_required
from app.routes.auth import SECURED
from app.schemas.report import ReportListResponse, ReportQuery, ReportResponse
from app.services import report_pdf
from app.services import reports as report_service

reports_bp = Blueprint("reports", __name__, url_prefix="/api/reports", description="Reports")


@reports_bp.route("", methods=["GET"])
@reports_bp.doc(security=SECURED)
@reports_bp.arguments(ReportQuery, location="query")
@reports_bp.response(200, ReportListResponse)
@login_required
def list_reports(filters):
    """Latest report of each inspection, or all versions with inspection_id"""
    items, meta = report_service.list_reports(current_user, **filters)
    return {"data": items, "meta": meta}


@reports_bp.route("/<int:report_id>", methods=["GET"])
@reports_bp.doc(security=SECURED)
@reports_bp.response(200, ReportResponse)
@login_required
def get_report(report_id):
    """One report with its full saved content"""
    return {"data": report_service.get_report(current_user, report_id)}


@reports_bp.route("/<int:report_id>/pdf", methods=["GET"])
@reports_bp.doc(security=SECURED, responses={200: {"description": "PDF file"}})
@login_required
def get_pdf(report_id):
    """Download the report as a PDF"""
    report = report_service.get_report(current_user, report_id)
    response = Response(report_pdf.render(report), mimetype="application/pdf")
    name = f"{report.reference_code}-v{report.version}.pdf"
    response.headers["Content-Disposition"] = f'attachment; filename="{name}"'
    response.cache_control.private = True
    return response
