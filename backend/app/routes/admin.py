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
    from app.models import Customer, Property, Prediction, Payment, Review, MLModel  # type: ignore
    from app.utils.responses import success_response, error_response  # type: ignore
    from app.utils.auth import login_required, role_required  # type: ignore
except ImportError:
    from backend.app.extensions import db  # type: ignore
    from backend.app.models import Customer, Property, Prediction, Payment, Review, MLModel  # type: ignore
    from backend.app.utils.responses import success_response, error_response  # type: ignore
    from backend.app.utils.auth import login_required, role_required  # type: ignore

admin_bp = Blueprint('admin', __name__, url_prefix='/api/admin')

@admin_bp.route('/dashboard', methods=['GET'])
@login_required
@role_required('Admin')
def dashboard_stats():
    total_customers = Customer.query.count()
    buyer_count = Customer.query.filter_by(Role='Buyer').count()
    seller_count = Customer.query.filter_by(Role='Seller').count()

    total_properties = Property.query.count()
    available_properties = Property.query.filter_by(Status='Available').count()
    token_paid_properties = Property.query.filter_by(Status='Token Paid').count()
    sold_properties = Property.query.filter_by(Status='Sold').count()

    total_predictions = Prediction.query.count()
    total_payments = Payment.query.count()
    successful_payments = Payment.query.filter_by(Payment_Status='Successful').count()
    total_reviews = Review.query.count()

    # Active ML model
    active_model = MLModel.query.filter_by(Status='Active').first()

    # Recent items
    recent_properties = Property.query.order_by(Property.Property_ID.desc()).limit(5).all()
    recent_payments = Payment.query.order_by(Payment.Payment_ID.desc()).limit(5).all()
    recent_predictions = Prediction.query.order_by(Prediction.Prediction_ID.desc()).limit(5).all()

    return success_response(data={
        'stats': {
            'total_customers': total_customers,
            'total_users': total_customers,
            'buyer_count': buyer_count,
            'seller_count': seller_count,
            'total_properties': total_properties,
            'available_properties': available_properties,
            'token_paid_properties': token_paid_properties,
            'sold_properties': sold_properties,
            'total_predictions': total_predictions,
            'total_payments': total_payments,
            'successful_payments': successful_payments,
            'total_reviews': total_reviews
        },
        'active_ml_model': active_model.to_dict() if active_model else {
            'model_name': 'Random Forest Regressor',
            'version': 'v2.0',
            'accuracy': 91.80,
            'status': 'Active'
        },
        'recent_properties': [p.to_dict() for p in recent_properties],
        'recent_payments': [p.to_dict() for p in recent_payments],
        'recent_predictions': [p.to_dict() for p in recent_predictions]
    })

@admin_bp.route('/customers', methods=['GET'])
@admin_bp.route('/users', methods=['GET'])
@login_required
@role_required('Admin')
def list_customers():
    role_filter = request.args.get('role')
    query = Customer.query
    if role_filter and role_filter != 'ALL':
        query = query.filter_by(Role=role_filter)
    customers = query.order_by(Customer.Customer_ID.desc()).all()
    data = []
    for c in customers:
        cdict = c.to_dict()
        try:
            cdict['predictions_count'] = c.predictions.count()
        except Exception:
            cdict['predictions_count'] = 0
        try:
            cdict['properties_count'] = c.properties.count()
        except Exception:
            cdict['properties_count'] = 0
        try:
            cdict['shortlists_count'] = c.shortlists.count()
        except Exception:
            cdict['shortlists_count'] = 0
        try:
            cdict['payments_count'] = c.payments.count()
        except Exception:
            cdict['payments_count'] = 0
        try:
            cdict['reviews_count'] = c.reviews.count()
        except Exception:
            cdict['reviews_count'] = 0
        data.append(cdict)
    return success_response(data=data)

@admin_bp.route('/customers/<int:customer_id>/status', methods=['PUT'])
@admin_bp.route('/users/<int:customer_id>/status', methods=['PUT'])
@login_required
@role_required('Admin')
def update_customer_status(customer_id):
    customer = db.session.get(Customer, customer_id)
    if not customer:
        return error_response("Customer not found.", status_code=404)

    data = request.get_json() or {}
    new_status = data.get('status')
    if new_status not in ['Active', 'Inactive', 'Suspended']:
        return error_response("Invalid status value. Choose Active, Inactive, or Suspended.", status_code=400)

    customer.Status = new_status
    db.session.commit()
    return success_response(data=customer.to_dict(), message=f"Customer status updated to {new_status}.")

@admin_bp.route('/ml-models', methods=['GET'])
@login_required
@role_required('Admin')
def list_ml_models():
    models = MLModel.query.order_by(MLModel.Model_ID.desc()).all()
    return success_response(data=[m.to_dict() for m in models])
