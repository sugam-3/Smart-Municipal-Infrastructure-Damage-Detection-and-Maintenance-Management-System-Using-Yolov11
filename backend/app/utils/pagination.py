from app.extensions import db


def paginate(statement, page, per_page):
    """Run a query for one page and describe where that page sits."""
    result = db.paginate(statement, page=page, per_page=per_page, error_out=False)
    meta = {
        "page": page,
        "per_page": per_page,
        "total": result.total,
        "pages": result.pages,
    }
    return result.items, meta
