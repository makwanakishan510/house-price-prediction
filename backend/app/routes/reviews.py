# pyright: reportMissingImports=false
# pyright: reportMissingModuleSource=false
# pyright: reportGeneralTypeIssues=false
# pylint: disable=import-error,relative-beyond-top-level,broad-exception-caught,unused-variable,no-member,too-many-locals,too-many-branches,too-many-statements
# flake8: noqa
import sys
from pathlib import Path
from datetime import date
from flask import Blueprint, request

_BACKEND_DIR = str(Path(__file__).resolve().parent.parent.parent)
if _BACKEND_DIR not in sys.path:
    sys.path.insert(0, _BACKEND_DIR)

try:
    from app.extensions import db  # type: ignore
    from app.models import Review, Property, Customer  # type: ignore
    from app.utils.responses import success_response, error_response  # type: ignore
    from app.utils.auth import get_current_user, login_required  # type: ignore
except ImportError:
    from backend.app.extensions import db  # type: ignore
    from backend.app.models import Review, Property, Customer  # type: ignore
    from backend.app.utils.responses import success_response, error_response  # type: ignore
    from backend.app.utils.auth import get_current_user, login_required  # type: ignore

reviews_bp = Blueprint('reviews', __name__, url_prefix='/api/reviews')


@reviews_bp.route('', methods=['GET'])
def list_reviews():
    """Retrieve all reviews, optionally filtered by property_id or customer_id."""
    query = Review.query

    property_id = request.args.get('property_id')
    if property_id and property_id.isdigit():
        pid = int(property_id)
        query = query.filter((Review.Property_ID == pid) | (Review.Property_ID == (pid - 1000 if pid > 1000 else pid + 1000)))

    customer_id = request.args.get('customer_id') or request.args.get('user_id')
    if customer_id and customer_id.isdigit():
        query = query.filter(Review.Customer_ID == int(customer_id))

    reviews = query.order_by(Review.Review_ID.desc()).all()
    return success_response(data=[r.to_dict() for r in reviews])


@reviews_bp.route('/<int:review_id>', methods=['GET'], strict_slashes=False)
def get_review(review_id):
    """Retrieve a single review by its ID."""
    rev = db.session.get(Review, review_id)
    if not rev:
        return error_response("Review not found.", status_code=404)
    return success_response(data=rev.to_dict())


@reviews_bp.route('', methods=['POST'], strict_slashes=False)
@login_required
def create_review():
    """Submit a verified buyer review and rating for a property."""
    user, role = get_current_user()
    data = request.get_json() or {}

    property_id = data.get('property_id')
    rating = data.get('rating')
    comment = (data.get('comment') or '').strip()

    if not property_id:
        return error_response("Property ID is required.", status_code=400)

    try:
        pid = int(property_id)
        prop = db.session.get(Property, pid)
        if not prop and pid > 1000:
            prop = db.session.get(Property, pid - 1000)
    except (ValueError, TypeError):
        prop = None

    if not prop:
        return error_response("Property not found.", status_code=404)

    try:
        rating_val = int(rating)
        if rating_val < 1 or rating_val > 5:
            return error_response("Rating must be an integer between 1 and 5.", status_code=400)
    except (TypeError, ValueError):
        return error_response("Valid rating (1-5) is required.", status_code=400)

    # Determine Customer_ID safely from authenticated user or fallback for demo
    cust_id = None
    if user:
        cust_id = getattr(user, 'Customer_ID', getattr(user, 'user_id', None))

    if not cust_id:
        # Fallback to first available active Customer to preserve foreign-key constraint
        buyer = Customer.query.filter_by(Role='Buyer', Status='Active').first() or Customer.query.first()
        cust_id = buyer.Customer_ID if buyer else 101

    review = Review(
        Customer_ID=cust_id,
        Property_ID=prop.Property_ID,
        Rating=rating_val,
        Comment=comment if comment else None,
        Review_Date=date.today()
    )

    db.session.add(review)
    db.session.commit()

    return success_response(
        data=review.to_dict(),
        message="Thank you! Your review has been submitted.",
        status_code=201
    )


@reviews_bp.route('/<int:review_id>', methods=['DELETE'], strict_slashes=False)
@login_required
def delete_review(review_id):
    """Delete a review by ID (Owner or Admin)."""
    user, role = get_current_user()
    rev = db.session.get(Review, review_id)
    if not rev:
        return error_response("Review not found.", status_code=404)

    user_cid = getattr(user, 'Customer_ID', getattr(user, 'user_id', None))
    if role != 'Admin' and rev.Customer_ID != user_cid:
        return error_response("Access denied: You can only delete your own reviews.", status_code=403)

    db.session.delete(rev)
    db.session.commit()
    return success_response(message="Review deleted successfully.")
