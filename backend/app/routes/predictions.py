# pyright: reportMissingImports=false
# pyright: reportMissingModuleSource=false
# pyright: reportGeneralTypeIssues=false
import sys
from pathlib import Path
from datetime import datetime, timezone
from flask import Blueprint, request

_BACKEND_DIR = str(Path(__file__).resolve().parent.parent.parent)
_ROOT_DIR = str(Path(__file__).resolve().parent.parent.parent.parent)
for p in (_BACKEND_DIR, _ROOT_DIR):
    if p not in sys.path:
        sys.path.insert(0, p)

try:
    from app.extensions import db  # type: ignore
    from app.models import Prediction, Property, Customer  # type: ignore
    from ml.predict import predict_house_price  # type: ignore
    from app.utils.responses import success_response, error_response  # type: ignore
    from app.utils.auth import get_current_user, login_required  # type: ignore
except ImportError:
    from backend.app.extensions import db  # type: ignore
    from backend.app.models import Prediction, Property, Customer  # type: ignore
    from ml.predict import predict_house_price  # type: ignore
    from backend.app.utils.responses import success_response, error_response  # type: ignore
    from backend.app.utils.auth import get_current_user, login_required  # type: ignore

predictions_bp = Blueprint('predictions', __name__, url_prefix='/api/predictions')

@predictions_bp.route('', methods=['POST'])
def create_prediction():
    data = request.get_json() or {}
    user, role = get_current_user()

    # Run inference
    res = predict_house_price(data)
    if not res.get('success'):
        return error_response(res.get('message', 'Prediction failed'), status_code=500)

    # Save to history for authenticated customers
    prediction_record = None
    if user and data.get('save_history', True):
        try:
            property_id = data.get('property_id')
            if property_id and str(property_id).isdigit():
                prop = db.session.get(Property, int(property_id))
                property_id = prop.Property_ID if prop else None
            else:
                property_id = None

            area_val = float(data.get('area', 1450))
            loc_val = str(data.get('location', 'Ahmedabad')).strip()
            bhk_val = int(data.get('bedrooms', 3))
            bath_val = int(data.get('bathrooms', 2))
            ptype_val = str(data.get('property_type', 'Apartment')).strip()
            pred_price = float(res['predicted_price'])

            # Determine Customer_ID for history record
            if role == 'Admin':
                first_cust = Customer.query.first()
                cust_id = first_cust.Customer_ID if first_cust else 101
            else:
                cust_id = user.Customer_ID

            prediction_record = Prediction(
                Customer_ID=cust_id,
                Property_ID=property_id,
                Area=area_val,
                Location=loc_val,
                Bedrooms=bhk_val,
                Bathrooms=bath_val,
                Property_Type=ptype_val,
                Predicted_Price=pred_price,
                Model_Version=res.get('model_version', 'v2.0'),
                Prediction_Date=datetime.now(timezone.utc)
            )
            db.session.add(prediction_record)
            db.session.commit()
            res['prediction_id'] = prediction_record.Prediction_ID
            res['saved_to_history'] = True
        except Exception as e:
            db.session.rollback()
            res['saved_to_history'] = False
            res['save_warning'] = str(e)
    else:
        res['saved_to_history'] = False

    return success_response(data=res, message="Property valuation generated successfully.")

@predictions_bp.route('/history', methods=['GET'])
@login_required
def get_prediction_history():
    user, role = get_current_user()
    
    # If Admin, can view all predictions or filter by customer_id/user_id
    if role == 'Admin':
        cid_filter = request.args.get('customer_id') or request.args.get('user_id')
        if cid_filter and cid_filter.isdigit():
            preds = Prediction.query.filter_by(Customer_ID=int(cid_filter)).order_by(Prediction.Prediction_ID.desc()).all()
        else:
            preds = Prediction.query.order_by(Prediction.Prediction_ID.desc()).all()
    else:
        preds = Prediction.query.filter_by(Customer_ID=user.Customer_ID).order_by(Prediction.Prediction_ID.desc()).all()

    return success_response(data=[p.to_dict() for p in preds])

@predictions_bp.route('/<int:prediction_id>', methods=['GET'])
@login_required
def get_prediction_detail(prediction_id):
    user, role = get_current_user()
    pred = db.session.get(Prediction, prediction_id)
    if not pred:
        return error_response("Prediction record not found.", status_code=404)

    if role != 'Admin' and pred.Customer_ID != user.Customer_ID:
        return error_response("Access denied: You can only view your own predictions.", status_code=403)

    return success_response(data=pred.to_dict())

@predictions_bp.route('/<int:prediction_id>', methods=['DELETE'])
@login_required
def delete_prediction(prediction_id):
    user, role = get_current_user()
    pred = db.session.get(Prediction, prediction_id)
    if not pred:
        return error_response("Prediction record not found.", status_code=404)

    if role != 'Admin' and pred.Customer_ID != user.Customer_ID:
        return error_response("Access denied: You can only delete your own predictions.", status_code=403)

    db.session.delete(pred)
    db.session.commit()
    return success_response(message="Prediction record deleted successfully.")
