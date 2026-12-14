from flask_smorest import Blueprint
from sqlalchemy import select

from app.middleware.auth import roles_required
from app.models import AuditLog
from app.routes.auth import SECURED
from app.schemas.common import PageQuery
from app.schemas.user import AuditListResponse
from app.utils.pagination import paginate

audit_bp = Blueprint("audit", __name__, url_prefix="/api/audit-logs", description="Activity")


@audit_bp.route("", methods=["GET"])
@audit_bp.doc(security=SECURED)
@audit_bp.arguments(PageQuery, location="query")
@audit_bp.response(200, AuditListResponse)
@roles_required("admin")
def list_audit_logs(paging):
    """Recent system activity (administrator)"""
    newest_first = select(AuditLog).order_by(AuditLog.id.desc())
    items, meta = paginate(newest_first, **paging)
    return {"data": items, "meta": meta}
