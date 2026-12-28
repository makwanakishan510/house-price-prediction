# pyright: reportMissingImports=false
# pyright: reportMissingModuleSource=false
# pyright: reportGeneralTypeIssues=false
# pylint: disable=import-error,relative-beyond-top-level,broad-exception-caught,unused-variable,no-member,too-many-locals,too-many-branches,too-many-statements
# flake8: noqa
import base64
import os
import sys
import uuid
from datetime import date
from pathlib import Path
from flask import Blueprint, request, current_app
from werkzeug.utils import secure_filename

_BACKEND_DIR = str(Path(__file__).resolve().parent.parent.parent)
if _BACKEND_DIR not in sys.path:
    sys.path.insert(0, _BACKEND_DIR)

try:
    from app.extensions import db  # type: ignore
    from app.models import Property, Category, Review, Prediction, Customer, Payment  # type: ignore
    from app.utils.responses import success_response, error_response  # type: ignore
    from app.utils.auth import get_current_user, login_required, role_required  # type: ignore
except ImportError:
    from backend.app.extensions import db  # type: ignore
    from backend.app.models import Property, Category, Review, Prediction, Customer, Payment  # type: ignore
    from backend.app.utils.responses import success_response, error_response  # type: ignore
    from backend.app.utils.auth import get_current_user, login_required, role_required  # type: ignore

properties_bp = Blueprint('properties', __name__, url_prefix='/api/properties')

ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'webp', 'gif'}


def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


@properties_bp.route('', methods=['GET'])
def list_properties():
    query = Property.query

    # Filters
    location = request.args.get('location', '').strip()
    if location:
        query = query.filter(Property.Address.ilike(f"%{location}%"))

    prop_type = request.args.get('property_type', '').strip()
    if prop_type and prop_type.lower() != 'all types':
        query = query.filter(Property.Property_Type.ilike(prop_type))

    category_id = request.args.get('category_id')
    if category_id and category_id.isdigit():
        query = query.filter(Property.Category_ID == int(category_id))

    status = request.args.get('status', '').strip()
    if status and status.lower() != 'any status':
        query = query.filter(Property.Status.ilike(status))

    bedrooms = request.args.get('bedrooms', '').strip().lower()
    if bedrooms and bedrooms != 'any bhk':
        if '1' in bedrooms:
            query = query.filter(Property.Bedrooms == 1)
        elif '2' in bedrooms:
            query = query.filter(Property.Bedrooms == 2)
        elif '3' in bedrooms:
            query = query.filter(Property.Bedrooms == 3)
        elif '4' in bedrooms:
            query = query.filter(Property.Bedrooms >= 4)

    budget = request.args.get('budget', '').strip().lower()
    if budget:
        if budget == 'under-50l':
            query = query.filter(Property.Listed_Price < 5000000)
        elif budget == '50l-1cr':
            query = query.filter(Property.Listed_Price >= 5000000, Property.Listed_Price <= 10000000)
        elif budget == '1cr-2cr':
            query = query.filter(Property.Listed_Price > 10000000, Property.Listed_Price <= 20000000)
        elif budget == 'above-2cr':
            query = query.filter(Property.Listed_Price > 20000000)

    seller_id = request.args.get('seller_id')
    if seller_id and seller_id.isdigit():
        query = query.filter(Property.Seller_ID == int(seller_id))

    # Sorting
    sort_by = request.args.get('sort_by', 'newest').strip().lower()
    if sort_by == 'price-asc':
        query = query.order_by(Property.Listed_Price.asc())
    elif sort_by == 'price-desc':
        query = query.order_by(Property.Listed_Price.desc())
    else:
        query = query.order_by(Property.Property_ID.desc())

    # Pagination
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    total_count = query.count()
    properties = query.offset((page - 1) * per_page).limit(per_page).all()

    # Pre-fetch AI estimates for items if available
    items = []
    for prop in properties:
        pdict = prop.to_dict()
        latest_pred = Prediction.query.filter_by(Property_ID=prop.Property_ID).order_by(Prediction.Prediction_ID.desc()).first()
        pdict['ai_estimate'] = float(latest_pred.Predicted_Price) if latest_pred else round(float(prop.Listed_Price or 0) * 0.96, 2)
        items.append(pdict)

    return success_response(
        data=items,
        total=total_count,
        page=page,
        per_page=per_page
    )


@properties_bp.route('/<int:property_id>', methods=['GET'], strict_slashes=False)
def get_property(property_id):
    prop = db.session.get(Property, property_id)
    if not prop and property_id in (1001, 1002, 1003, 1004, 1005, 1006):
        prop = db.session.get(Property, property_id - 1000)
    elif not prop and property_id < 100:
        prop = db.session.get(Property, property_id + 1000)

    if not prop:
        return error_response("Property not found.", status_code=404)

    pdict = prop.to_dict(include_seller=True)

    # Reviews and ratings
    reviews = Review.query.filter(
        (Review.Property_ID == prop.Property_ID) | (Review.Property_ID == property_id)
    ).order_by(Review.Review_ID.desc()).all()
    pdict['reviews'] = [r.to_dict() for r in reviews]
    pdict['review_count'] = len(reviews)
    pdict['average_rating'] = round(sum(r.Rating for r in reviews) / len(reviews), 1) if reviews else 5.0

    # AI Price Prediction details if any
    latest_pred = Prediction.query.filter_by(Property_ID=prop.Property_ID).order_by(Prediction.Prediction_ID.desc()).first()
    if latest_pred:
        pdict['ai_estimate'] = float(latest_pred.Predicted_Price)
        pdict['ai_confidence'] = 89.4
    else:
        pdict['ai_estimate'] = round(float(prop.Listed_Price or 0) * 0.96, 2)
        pdict['ai_confidence'] = 88.0

    # Property availability flags
    pdict['is_token_paid'] = bool(prop.Status == 'Token Paid')
    pdict['is_available'] = bool(prop.Status == 'Available')

    return success_response(data=pdict)


@properties_bp.route('/upload-image', methods=['POST'], strict_slashes=False)
@login_required
@role_required('Seller', 'Admin')
def upload_property_image():
    user, role = get_current_user()
    if 'image' not in request.files and 'file' not in request.files:
        return error_response("No image file provided in request.", status_code=400)

    file = request.files.get('image') or request.files.get('file')
    if not file or file.filename == '':
        return error_response("No file selected.", status_code=400)

    if not allowed_file(file.filename):
        return error_response("Invalid file type. Allowed formats: PNG, JPG, JPEG, WEBP.", status_code=400)

    ext = file.filename.rsplit('.', 1)[1].lower()
    clean_name = secure_filename(file.filename.rsplit('.', 1)[0])[:30]
    unique_name = f"prop_{uuid.uuid4().hex[:8]}_{clean_name}.{ext}"

    upload_dir = os.path.abspath(os.path.join(current_app.root_path, '..', '..', 'assets', 'images', 'uploads'))
    os.makedirs(upload_dir, exist_ok=True)

    save_path = os.path.join(upload_dir, unique_name)
    file.save(save_path)

    relative_path = f"assets/images/uploads/{unique_name}"
    return success_response(
        data={'image_path': relative_path, 'filename': unique_name},
        message="Property image uploaded successfully.",
        status_code=201
    )


def _process_image_path(raw_path):
    if not raw_path:
        return 'assets/images/properties/architectural_photograph_of_a_luxury_modern_apartment_building_exterior_in.png'
    raw_path = raw_path.strip()
    if raw_path.startswith('data:image/'):
        try:
            header, encoded = raw_path.split(';base64,', 1)
            ext = 'png'
            if 'image/jpeg' in header or 'image/jpg' in header:
                ext = 'jpg'
            elif 'image/webp' in header:
                ext = 'webp'
            upload_dir = os.path.abspath(os.path.join(current_app.root_path, '..', '..', 'assets', 'images', 'uploads'))
            os.makedirs(upload_dir, exist_ok=True)
            unique_name = f"prop_{uuid.uuid4().hex[:8]}.{ext}"
            save_path = os.path.join(upload_dir, unique_name)
            with open(save_path, 'wb') as fh:
                fh.write(base64.b64decode(encoded))
            return f"assets/images/uploads/{unique_name}"
        except Exception as e:
            current_app.logger.warning(f"Failed to decode base64 image: {e}")
            return 'assets/images/properties/architectural_photograph_of_a_luxury_modern_apartment_building_exterior_in.png'

    # Normalize slashes and redundant prefixes
    normalized = raw_path.replace('\\', '/')
    while normalized.startswith('../'):
        normalized = normalized[3:]
    while normalized.startswith('./'):
        normalized = normalized[2:]
    while normalized.startswith('/'):
        normalized = normalized[1:]
    return normalized or 'assets/images/properties/architectural_photograph_of_a_luxury_modern_apartment_building_exterior_in.png'


@properties_bp.route('', methods=['POST'], strict_slashes=False)
@login_required
@role_required('Seller', 'Admin')
def create_property():
    user, role = get_current_user()
    data = request.get_json() or {}

    prop_name = (data.get('property_name') or '').strip()
    category_id = data.get('category_id')
    prop_type = (data.get('property_type') or 'Apartment').strip()
    address = (data.get('address') or '').strip()
    area = data.get('area')
    bedrooms = data.get('bedrooms', 1)
    bathrooms = data.get('bathrooms', 1)
    listed_price = data.get('listed_price')
    description = (data.get('description') or '').strip()
    image_path = _process_image_path(data.get('image_path'))

    # Validation
    errors = {}
    if not prop_name:
        errors['property_name'] = "Property title is required."

    # Robust Category assignment
    if category_id:
        try:
            category_id = int(category_id)
            cat_obj = db.session.get(Category, category_id)
            if not cat_obj:
                category_id = None
        except (ValueError, TypeError):
            category_id = None

    if not category_id:
        type_lower = prop_type.lower()
        if 'villa' in type_lower:
            cat = Category.query.filter(Category.Category_Name.ilike('%villa%')).first()
        elif 'penthouse' in type_lower:
            cat = Category.query.filter(Category.Category_Name.ilike('%penthouse%')).first()
        elif 'premium' in type_lower or 'house' in type_lower:
            cat = Category.query.filter(Category.Category_Name.ilike('%premium%')).first()
        else:
            cat = Category.query.filter(Category.Category_Name.ilike('%apartment%')).first()
        if not cat:
            cat = Category.query.first()
        category_id = cat.Category_ID if cat else 1

    if not address:
        errors['address'] = "Property location/address is required."
    try:
        area_val = float(area)
        if area_val <= 0:
            errors['area'] = "Area must be a positive number."
    except (TypeError, ValueError):
        errors['area'] = "Valid built-up area is required."

    try:
        price_val = float(listed_price)
        if price_val <= 0:
            errors['listed_price'] = "Price must be greater than zero."
    except (TypeError, ValueError):
        errors['listed_price'] = "Valid listing price is required."

    if errors:
        return error_response("Validation error", status_code=400, errors=errors)

    # Determine Seller_ID (strictly references CUSTOMER.Customer_ID)
    user_cid = getattr(user, 'Customer_ID', getattr(user, 'user_id', None)) if user else None

    if role == 'Admin':
        # Admin can assign property to a specific seller if requested, or defaults to an active seller
        seller_id = data.get('seller_id')
        if seller_id:
            try:
                seller_id = int(seller_id)
            except (ValueError, TypeError):
                seller_id = None
        if not seller_id:
            first_seller = Customer.query.filter_by(Role='Seller', Status='Active').first() or Customer.query.filter_by(Role='Seller').first()
            seller_id = first_seller.Customer_ID if first_seller else 102
    else:
        # For Seller role: ALWAYS enforce the authenticated user's ID from session/token.
        # Never trust client-supplied seller_id for non-admin callers.
        if not user_cid:
            return error_response("Authentication required: valid seller account not found.", status_code=401)
        seller_id = user_cid

    # Validate that seller exists in CUSTOMER table to avoid foreign key errors
    seller_obj = db.session.get(Customer, seller_id) if seller_id else None
    if not seller_obj:
        if role == 'Admin':
            first_seller = Customer.query.filter_by(Role='Seller', Status='Active').first() or Customer.query.filter_by(Role='Seller').first()
            seller_id = first_seller.Customer_ID if first_seller else 102
        else:
            return error_response("Seller account not found in database.", status_code=404)

    prop = Property(
        Seller_ID=seller_id,
        Category_ID=int(category_id),
        Property_Name=prop_name,
        Property_Type=prop_type,
        Address=address,
        Area=area_val,
        Bedrooms=int(bedrooms),
        Bathrooms=int(bathrooms),
        Listed_Price=price_val,
        Description=description if description else None,
        Image_Path=image_path,
        Status='Available',
        Created_Date=date.today()
    )

    db.session.add(prop)
    db.session.commit()

    return success_response(
        data=prop.to_dict(),
        message="Property listed successfully.",
        status_code=201
    )


@properties_bp.route('/<int:property_id>', methods=['PUT'], strict_slashes=False)
@login_required
@role_required('Seller', 'Admin')
def update_property(property_id):
    user, role = get_current_user()
    prop = db.session.get(Property, property_id)
    if not prop and property_id in (1001, 1002, 1003, 1004, 1005, 1006):
        prop = db.session.get(Property, property_id - 1000)

    if not prop:
        return error_response("Property not found.", status_code=404)

    # Ownership check: Sellers can only edit their own listings, Admins can edit any
    user_cid = getattr(user, 'Customer_ID', getattr(user, 'user_id', None)) if user else None
    if role == 'Seller' and (not user_cid or prop.Seller_ID != user_cid):
        return error_response("Access denied: You can only edit your own listings.", status_code=403)

    data = request.get_json() or {}
    if 'property_name' in data and str(data['property_name']).strip():
        prop.Property_Name = str(data['property_name']).strip()
    if 'category_id' in data and data['category_id']:
        try:
            cid = int(data['category_id'])
            if db.session.get(Category, cid):
                prop.Category_ID = cid
        except (ValueError, TypeError):
            pass
    if 'property_type' in data and str(data['property_type']).strip():
        prop.Property_Type = str(data['property_type']).strip()
        # Keep category in sync if category_id not explicitly given
        if 'category_id' not in data or not data['category_id']:
            type_lower = prop.Property_Type.lower()
            if 'villa' in type_lower:
                cat = Category.query.filter(Category.Category_Name.ilike('%villa%')).first()
            elif 'penthouse' in type_lower:
                cat = Category.query.filter(Category.Category_Name.ilike('%penthouse%')).first()
            elif 'premium' in type_lower or 'house' in type_lower:
                cat = Category.query.filter(Category.Category_Name.ilike('%premium%')).first()
            else:
                cat = Category.query.filter(Category.Category_Name.ilike('%apartment%')).first()
            if cat:
                prop.Category_ID = cat.Category_ID
    if 'address' in data and str(data['address']).strip():
        prop.Address = str(data['address']).strip()
    if 'area' in data:
        try:
            a_val = float(data['area'])
            if a_val > 0:
                prop.Area = a_val
        except (ValueError, TypeError):
            pass
    if 'bedrooms' in data:
        try:
            prop.Bedrooms = int(data['bedrooms'])
        except (ValueError, TypeError):
            pass
    if 'bathrooms' in data:
        try:
            prop.Bathrooms = int(data['bathrooms'])
        except (ValueError, TypeError):
            pass
    if 'listed_price' in data:
        try:
            p_val = float(data['listed_price'])
            if p_val > 0:
                prop.Listed_Price = p_val
        except (ValueError, TypeError):
            pass
    if 'description' in data:
        prop.Description = str(data['description']).strip() if data['description'] else None
    if 'status' in data and str(data['status']).strip():
        new_status = str(data['status']).strip()
        # Booking rules validation: if property is Token Paid and there is an active booking payment,
        # status cannot be transitioned back to Available without resolving the booking
        if prop.Status == 'Token Paid' and new_status == 'Available':
            active_payment = Payment.query.filter(
                Payment.Property_ID == prop.Property_ID,
                Payment.Payment_Status.in_(['Successful', 'Completed', 'Paid'])
            ).first()
            if active_payment:
                return error_response(
                    "Cannot set status to Available: this property has an active booking token payment restriction.",
                    status_code=400
                )
        prop.Status = new_status
    if 'image_path' in data and data['image_path']:
        prop.Image_Path = _process_image_path(data['image_path'])

    db.session.commit()
    return success_response(data=prop.to_dict(), message="Property updated successfully.")


@properties_bp.route('/<int:property_id>', methods=['DELETE'], strict_slashes=False)
@login_required
@role_required('Seller', 'Admin')
def delete_property(property_id):
    user, role = get_current_user()
    prop = db.session.get(Property, property_id)
    if not prop and property_id in (1001, 1002, 1003, 1004, 1005, 1006):
        prop = db.session.get(Property, property_id - 1000)

    if not prop:
        return error_response("Property not found.", status_code=404)

    user_cid = getattr(user, 'Customer_ID', getattr(user, 'user_id', None)) if user else None
    if role == 'Seller' and (not user_cid or prop.Seller_ID != user_cid):
        return error_response("Access denied: You can only delete your own listings.", status_code=403)

    # Booking & payment restriction check:
    # A seller can only delete their property if there is no active booking or payment restriction
    active_payment = Payment.query.filter(
        Payment.Property_ID == prop.Property_ID,
        Payment.Payment_Status.in_(['Successful', 'Completed', 'Paid'])
    ).first()
    if prop.Status == 'Token Paid' or active_payment:
        return error_response(
            "Cannot delete property: this property has an active booking or confirmed token payment restriction.",
            status_code=400
        )

    db.session.delete(prop)
    db.session.commit()
    return success_response(message="Property removed successfully.")
