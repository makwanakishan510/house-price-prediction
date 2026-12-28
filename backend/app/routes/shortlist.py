# pyright: reportMissingImports=false
# pyright: reportMissingModuleSource=false
# pyright: reportGeneralTypeIssues=false
import sys
from pathlib import Path
from datetime import date
from flask import Blueprint, request

_BACKEND_DIR = str(Path(__file__).resolve().parent.parent.parent)
if _BACKEND_DIR not in sys.path:
    sys.path.insert(0, _BACKEND_DIR)

try:
    from app.extensions import db  # type: ignore
    from app.models import Shortlist, Property  # type: ignore
    from app.utils.responses import success_response, error_response  # type: ignore
    from app.utils.auth import get_current_user, login_required  # type: ignore
except ImportError:
    from backend.app.extensions import db  # type: ignore
    from backend.app.models import Shortlist, Property  # type: ignore
    from backend.app.utils.responses import success_response, error_response  # type: ignore
    from backend.app.utils.auth import get_current_user, login_required  # type: ignore

shortlist_bp = Blueprint('shortlist', __name__, url_prefix='/api/shortlist')

@shortlist_bp.route('', methods=['GET'])
@login_required
def list_shortlist():
    user, role = get_current_user()
    if role == 'Admin':
        cid_filter = request.args.get('customer_id') or request.args.get('user_id')
        if cid_filter and cid_filter.isdigit():
            items = Shortlist.query.filter_by(Customer_ID=int(cid_filter)).all()
        else:
            items = Shortlist.query.all()
    else:
        items = Shortlist.query.filter_by(Customer_ID=user.Customer_ID).all()

    return success_response(data=[item.to_dict() for item in items])

@shortlist_bp.route('', methods=['POST'])
@login_required
def add_to_shortlist():
    user, role = get_current_user()
    data = request.get_json() or {}
    property_id = data.get('property_id')

    if not property_id:
        return error_response("Property ID is required.", status_code=400)

    try:
        prop = db.session.get(Property, int(property_id))
    except (ValueError, TypeError):
        prop = None

    if not prop:
        return error_response("Property not found.", status_code=404)

    # Check for existing shortlist item
    existing = Shortlist.query.filter_by(Customer_ID=user.Customer_ID, Property_ID=prop.Property_ID).first()
    if existing:
        return success_response(
            data=existing.to_dict(),
            message="Property is already in your shortlist."
        )

    shortlist_item = Shortlist(
        Customer_ID=user.Customer_ID,
        Property_ID=prop.Property_ID,
        Added_Date=date.today()
    )
    db.session.add(shortlist_item)
    db.session.commit()

    return success_response(
        data=shortlist_item.to_dict(),
        message="Property added to your shortlist.",
        status_code=201
    )

@shortlist_bp.route('/<int:property_id>', methods=['DELETE'])
@login_required
def remove_from_shortlist(property_id):
    user, role = get_current_user()
    item = Shortlist.query.filter_by(Customer_ID=user.Customer_ID, Property_ID=property_id).first()
    if not item:
        return error_response("Item not found in your shortlist.", status_code=404)

    db.session.delete(item)
    db.session.commit()
    return success_response(message="Property removed from shortlist.")

@shortlist_bp.route('/status/<int:property_id>', methods=['GET'])
def check_shortlist_status(property_id):
    user, role = get_current_user()
    if not user or role == 'Admin':
        return success_response(data={'is_shortlisted': False})

    item = Shortlist.query.filter_by(Customer_ID=user.Customer_ID, Property_ID=property_id).first()
    return success_response(data={'is_shortlisted': item is not None})
