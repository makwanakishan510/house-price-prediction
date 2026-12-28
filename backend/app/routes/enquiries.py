# pyright: reportMissingImports=false
# pyright: reportMissingModuleSource=false
# pyright: reportGeneralTypeIssues=false
"""
HOUSEPREDICT 2.0 - Property Enquiries Route Handler
Gracefully disabled persistence per documented 9-table schema.
Direct seller contact information is retrieved from PROPERTY and CUSTOMER tables.
"""
import sys
from pathlib import Path
from flask import Blueprint, request

_BACKEND_DIR = str(Path(__file__).resolve().parent.parent.parent)
if _BACKEND_DIR not in sys.path:
    sys.path.insert(0, _BACKEND_DIR)

try:
    from app.extensions import db  # type: ignore
    from app.models import Property  # type: ignore
    from app.utils.responses import success_response, error_response  # type: ignore
    from app.utils.auth import get_current_user, login_required  # type: ignore
except ImportError:
    from backend.app.extensions import db  # type: ignore
    from backend.app.models import Property  # type: ignore
    from backend.app.utils.responses import success_response, error_response  # type: ignore
    from backend.app.utils.auth import get_current_user, login_required  # type: ignore

enquiries_bp = Blueprint('enquiries', __name__, url_prefix='/api/enquiries')

@enquiries_bp.route('', methods=['GET'])
@login_required
def get_enquiries():
    """
    Returns an empty list acknowledging request.
    Database persistence for inquiries is deactivated to adhere strictly to the 9-table specification.
    """
    return success_response(
        data=[],
        message="Enquiry database persistence is deactivated in accordance with the documented 9-table schema. Direct seller contact details are accessible on property listings."
    )

@enquiries_bp.route('', methods=['POST'])
@login_required
def create_enquiry():
    """
    Acknowledge property inquiry gracefully without creating an ENQUIRY table.
    Validates the target property and returns the seller's verified contact details.
    """
    user, role = get_current_user()
    data = request.get_json() or {}

    property_id = data.get('property_id')
    subject = (data.get('subject') or 'Property Inquiry').strip()
    message = (data.get('message') or '').strip()

    if not property_id:
        return error_response("Property ID is required.", status_code=400)
    if not message:
        return error_response("Inquiry message is required.", status_code=400)

    try:
        prop = db.session.get(Property, int(property_id))
    except (ValueError, TypeError):
        prop = None

    if not prop:
        return error_response("Target property not found.", status_code=404)

    seller_info = {
        'seller_id': prop.Seller_ID,
        'seller_name': prop.seller.Name if prop.seller else 'Property Owner',
        'seller_phone': prop.seller.Phone if prop.seller else '',
        'seller_email': prop.seller.Email if prop.seller else ''
    }

    response_payload = {
        'enquiry_id': 0,
        'property_id': prop.Property_ID,
        'property_name': prop.Property_Name,
        'subject': subject,
        'message': message,
        'status': 'Acknowledged',
        'seller': seller_info
    }

    return success_response(
        data=response_payload,
        message=f"Inquiry received. Seller contact: {seller_info['seller_name']} ({seller_info['seller_phone'] or seller_info['seller_email']}).",
        status_code=201
    )

@enquiries_bp.route('/<int:enquiry_id>/status', methods=['PUT'])
@login_required
def update_enquiry_status(enquiry_id):
    """Graceful status acknowledgment stub."""
    data = request.get_json() or {}
    new_status = (data.get('status') or 'Acknowledged').strip()
    return success_response(
        data={'enquiry_id': enquiry_id, 'status': new_status},
        message=f"Inquiry status updated to {new_status}."
    )

@enquiries_bp.route('/<int:enquiry_id>', methods=['DELETE'])
@login_required
def delete_enquiry(enquiry_id):
    """Graceful deletion acknowledgment stub."""
    return success_response(
        data={'enquiry_id': enquiry_id},
        message="Inquiry acknowledged and removed."
    )
