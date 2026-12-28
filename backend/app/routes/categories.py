# pyright: reportMissingImports=false
# pyright: reportMissingModuleSource=false
# pyright: reportGeneralTypeIssues=false
import sys
from pathlib import Path
from flask import Blueprint, request

_BACKEND_DIR = str(Path(__file__).resolve().parent.parent.parent)
if _BACKEND_DIR not in sys.path:
    sys.path.insert(0, _BACKEND_DIR)

try:
    from app.extensions import db  # type: ignore
    from app.models import Category, Property  # type: ignore
    from app.utils.responses import success_response, error_response  # type: ignore
    from app.utils.auth import login_required, role_required  # type: ignore
except ImportError:
    from backend.app.extensions import db  # type: ignore
    from backend.app.models import Category, Property  # type: ignore
    from backend.app.utils.responses import success_response, error_response  # type: ignore
    from backend.app.utils.auth import login_required, role_required  # type: ignore

categories_bp = Blueprint('categories', __name__, url_prefix='/api/categories')

@categories_bp.route('', methods=['GET'])
def list_categories():
    categories = Category.query.order_by(Category.Category_ID.asc()).all()
    return success_response(data=[c.to_dict() for c in categories])

@categories_bp.route('/<int:category_id>', methods=['GET'])
def get_category(category_id):
    cat = db.session.get(Category, category_id)
    if not cat:
        return error_response("Category not found.", status_code=404)
    return success_response(data=cat.to_dict())

@categories_bp.route('', methods=['POST'])
@login_required
@role_required('Admin')
def create_category():
    data = request.get_json() or {}
    name = (data.get('category_name') or '').strip()
    desc = (data.get('description') or '').strip()
    status = (data.get('status') or 'Active').strip()

    if not name:
        return error_response("Category name is required.", status_code=400)

    if Category.query.filter_by(Category_Name=name).first():
        return error_response("Category with this name already exists.", status_code=409)

    cat = Category(
        Category_Name=name,
        Description=desc if desc else None,
        Status=status
    )
    db.session.add(cat)
    db.session.commit()

    return success_response(data=cat.to_dict(), message="Category created successfully.", status_code=201)

@categories_bp.route('/<int:category_id>', methods=['PUT'])
@login_required
@role_required('Admin')
def update_category(category_id):
    cat = db.session.get(Category, category_id)
    if not cat:
        return error_response("Category not found.", status_code=404)

    data = request.get_json() or {}
    name = (data.get('category_name') or '').strip()
    desc = data.get('description')
    status = data.get('status')

    if name:
        existing = Category.query.filter(Category.Category_Name == name, Category.Category_ID != category_id).first()
        if existing:
            return error_response("Category name is already in use.", status_code=409)
        cat.Category_Name = name

    if desc is not None:
        cat.Description = desc
    if status is not None:
        cat.Status = status

    db.session.commit()
    return success_response(data=cat.to_dict(), message="Category updated successfully.")

@categories_bp.route('/<int:category_id>', methods=['DELETE'])
@login_required
@role_required('Admin')
def delete_category(category_id):
    cat = db.session.get(Category, category_id)
    if not cat:
        return error_response("Category not found.", status_code=404)

    # Safe deletion check: prevent deleting category with linked properties
    prop_count = Property.query.filter_by(Category_ID=category_id).count()
    if prop_count > 0:
        return error_response(
            f"Cannot delete category: {prop_count} properties are currently assigned to this category.",
            status_code=409
        )

    db.session.delete(cat)
    db.session.commit()
    return success_response(message="Category deleted successfully.")
