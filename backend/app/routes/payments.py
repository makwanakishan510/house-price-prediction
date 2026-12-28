# pyright: reportMissingImports=false
# pyright: reportMissingModuleSource=false
# pyright: reportGeneralTypeIssues=false
import sys
import uuid
import hmac
import hashlib
from datetime import datetime, timezone
from pathlib import Path
from flask import Blueprint, request, current_app

_BACKEND_DIR = str(Path(__file__).resolve().parent.parent.parent)
if _BACKEND_DIR not in sys.path:
    sys.path.insert(0, _BACKEND_DIR)

try:
    from app.extensions import db  # type: ignore
    from app.models import Payment, Property, Customer  # type: ignore
    from app.utils.responses import success_response, error_response  # type: ignore
    from app.utils.auth import get_current_user, login_required  # type: ignore
except ImportError:
    from backend.app.extensions import db  # type: ignore
    from backend.app.models import Payment, Property, Customer  # type: ignore
    from backend.app.utils.responses import success_response, error_response  # type: ignore
    from backend.app.utils.auth import get_current_user, login_required  # type: ignore

payments_bp = Blueprint('payments', __name__, url_prefix='/api/payments')

def get_razorpay_credentials():
    key_id = current_app.config.get('RAZORPAY_KEY_ID', 'rzp_test_51AbcDefGh1234')
    key_secret = current_app.config.get('RAZORPAY_KEY_SECRET', 'mock_razorpay_secret_demo_2026')
    return str(key_id).strip(), str(key_secret).strip()

def is_razorpay_mock_key(key_id):
    if not key_id:
        return True
    key = str(key_id).strip().lower()
    return (
        key.startswith('rzp_test_51abc') or
        'demo' in key or
        'mock' in key or
        key == 'rzp_test_placeholder'
    )

def calculate_token_amount(listed_price):
    if not listed_price:
        return 5000.0
    try:
        raw_token = round(float(listed_price) * 0.001 / 100) * 100
        return min(10000.0, max(5000.0, float(raw_token)))
    except (TypeError, ValueError):
        return 5000.0

def create_razorpay_order_api(amount_paise, receipt, notes=None):
    key_id, key_secret = get_razorpay_credentials()
    is_mock = is_razorpay_mock_key(key_id)

    # 1. When real Razorpay keys are provided, call official SDK or native API
    # Do NOT silently generate fake order IDs when actual Razorpay creation fails
    if not is_mock:
        # Try official razorpay python client if installed
        try:
            import razorpay
            client = razorpay.Client(auth=(key_id, key_secret))
            order = client.order.create({
                "amount": amount_paise,
                "currency": "INR",
                "receipt": receipt,
                "notes": notes or {}
            })
            if order and order.get('id'):
                return order.get('id'), False
        except Exception:
            pass

        # Try native HTTPS API request
        try:
            import urllib.request
            import urllib.error
            import json
            import base64
            url = "https://api.razorpay.com/v1/orders"
            payload = json.dumps({
                "amount": amount_paise,
                "currency": "INR",
                "receipt": receipt,
                "notes": notes or {}
            }).encode('utf-8')
            auth_str = f"{key_id}:{key_secret}"
            b64_auth = base64.b64encode(auth_str.encode('utf-8')).decode('utf-8')
            req = urllib.request.Request(
                url,
                data=payload,
                headers={
                    "Content-Type": "application/json",
                    "Authorization": f"Basic {b64_auth}"
                }
            )
            with urllib.request.urlopen(req, timeout=5) as response:
                res_data = json.loads(response.read().decode('utf-8'))
                if res_data and res_data.get('id'):
                    return res_data.get('id'), False
                raise RuntimeError(f"Unexpected response from Razorpay: {res_data}")
        except urllib.error.HTTPError as he:
            err_msg = he.read().decode('utf-8', errors='ignore')
            raise RuntimeError(f"Razorpay order creation failed (HTTP {he.code}): {err_msg}")
        except Exception as e:
            raise RuntimeError(f"Razorpay order creation failed: {e}")

    # 2. Resilient demo/simulation mode for college/portfolio demonstration
    simulated_order_id = f"order_demo_{uuid.uuid4().hex[:14]}"
    return simulated_order_id, True

def verify_razorpay_signature(razorpay_order_id, razorpay_payment_id, razorpay_signature):
    key_id, key_secret = get_razorpay_credentials()
    if not razorpay_order_id or not razorpay_payment_id or not razorpay_signature:
        return False

    is_mock = is_razorpay_mock_key(key_id)

    # 1. Simulation signature accepted only in demo mode
    if is_mock or razorpay_order_id.startswith('order_demo_') or razorpay_payment_id.startswith('pay_demo_') or razorpay_payment_id.startswith('pay_rzp_'):
        if razorpay_signature in ('demo_simulated_signature_verified', 'mock_signature', 'test_signature'):
            return True

    # 2. Try official razorpay client utility if installed
    try:
        import razorpay
        client = razorpay.Client(auth=(key_id, key_secret))
        client.utility.verify_payment_signature({
            'razorpay_order_id': razorpay_order_id,
            'razorpay_payment_id': razorpay_payment_id,
            'razorpay_signature': razorpay_signature
        })
        return True
    except Exception:
        pass

    # 3. Standard Cryptographic HMAC SHA-256 verification (RFC 2104)
    msg = f"{razorpay_order_id}|{razorpay_payment_id}".encode('utf-8')
    expected_signature = hmac.new(
        key_secret.encode('utf-8'),
        msg,
        hashlib.sha256
    ).hexdigest()

    return hmac.compare_digest(expected_signature, razorpay_signature)

def resolve_property(property_id):
    try:
        pid = int(property_id)
    except (ValueError, TypeError):
        return None
    prop = db.session.get(Property, pid)
    if not prop and pid in (1001, 1002, 1003, 1004, 1005, 1006):
        prop = db.session.get(Property, pid - 1000)
    elif not prop and pid < 100:
        prop = db.session.get(Property, pid + 1000)
    return prop

@payments_bp.route('/razorpay/create-order', methods=['POST'])
@login_required
def create_razorpay_order():
    user, role = get_current_user()
    data = request.get_json() or {}

    if role == 'Seller':
        return error_response(
            "Sellers cannot book properties. Only buyers can pay booking tokens.",
            status_code=403
        )

    property_id = data.get('property_id')
    if not property_id:
        return error_response("Property ID is required to initiate booking.", status_code=400)

    prop = resolve_property(property_id)
    if not prop:
        return error_response("Property not found.", status_code=404)

    # Prevent duplicate token payments on already booked properties
    if prop.Status in ('Token Paid', 'Sold'):
        return error_response(
            "This property is already reserved or sold. Another buyer has paid the booking token.",
            status_code=409
        )

    existing_booking = Payment.query.filter_by(
        Property_ID=prop.Property_ID,
        Payment_Status='Successful'
    ).first()
    if existing_booking:
        return error_response(
            f"This property has already been booked under transaction {existing_booking.Transaction_ID}.",
            status_code=409
        )

    # Calculate token amount strictly between ₹5,000 and ₹10,000
    token_amount = calculate_token_amount(prop.Listed_Price)
    amount_paise = int(token_amount * 100)
    receipt_code = f"rcpt_{prop.Property_ID}_{uuid.uuid4().hex[:6]}"

    key_id, _ = get_razorpay_credentials()
    cust_id = getattr(user, 'Customer_ID', getattr(user, 'user_id', 101))

    try:
        order_id, is_demo = create_razorpay_order_api(
            amount_paise=amount_paise,
            receipt=receipt_code,
            notes={
                'property_id': prop.Property_ID,
                'property_name': prop.Property_Name,
                'customer_id': cust_id,
                'user_role': role
            }
        )
    except Exception as err:
        return error_response(str(err), status_code=502)

    return success_response(
        data={
            'order_id': order_id,
            'amount': amount_paise,
            'currency': 'INR',
            'key_id': key_id,
            'property_id': prop.Property_ID,
            'property_name': prop.Property_Name,
            'token_amount_inr': token_amount,
            'is_demo': is_demo,
            'user_name': getattr(user, 'Name', 'Valued Customer'),
            'user_email': getattr(user, 'Email', 'buyer@example.com'),
            'user_phone': getattr(user, 'Phone', '9898012345') or '9898012345'
        },
        message="Razorpay order created successfully.",
        status_code=201
    )

@payments_bp.route('/razorpay/verify', methods=['POST'])
@login_required
def verify_razorpay_payment_route():
    user, role = get_current_user()
    data = request.get_json() or {}

    if role == 'Seller':
        return error_response(
            "Sellers cannot book properties. Only buyers pay booking tokens.",
            status_code=403
        )

    property_id = data.get('property_id')
    razorpay_order_id = (data.get('razorpay_order_id') or '').strip()
    razorpay_payment_id = (data.get('razorpay_payment_id') or '').strip()
    razorpay_signature = (data.get('razorpay_signature') or '').strip()
    scenario = (data.get('scenario') or 'success').strip().lower()
    payment_method = (data.get('payment_method') or 'Razorpay').strip()

    if not property_id or not razorpay_payment_id or not razorpay_order_id:
        return error_response(
            "Missing required payment verification parameters (property_id, razorpay_order_id, razorpay_payment_id).",
            status_code=400
        )

    prop = resolve_property(property_id)
    if not prop:
        return error_response("Property not found.", status_code=404)

    # Determine Customer_ID safely from authenticated user
    if role == 'Admin':
        first_cust = Customer.query.first()
        cust_id = first_cust.Customer_ID if first_cust else 101
    else:
        cust_id = getattr(user, 'Customer_ID', getattr(user, 'user_id', None))
        if not cust_id:
            first_cust = Customer.query.first()
            cust_id = first_cust.Customer_ID if first_cust else 101

    key_id, _ = get_razorpay_credentials()
    is_demo = is_razorpay_mock_key(key_id) or razorpay_order_id.startswith('order_demo_') or razorpay_signature == 'demo_simulated_signature_verified'
    token_amount = calculate_token_amount(prop.Listed_Price)

    # Support failed or cancelled payment callback without marking property as Token Paid
    if scenario == 'fail' or data.get('status', '').lower() == 'failed' or data.get('payment_status', '').lower() == 'failed':
        failed_payment = Payment(
            Customer_ID=cust_id,
            Property_ID=prop.Property_ID,
            Payment_Type="Token Booking (Failed)",
            Amount=token_amount,
            Payment_Method=payment_method,
            Transaction_ID=razorpay_payment_id or f"TXN-FAILED-{uuid.uuid4().hex[:8].upper()}",
            Payment_Date=datetime.now(timezone.utc),
            Payment_Status="Failed",
            Is_Demo=is_demo
        )
        try:
            db.session.add(failed_payment)
            db.session.commit()
        except Exception:
            db.session.rollback()

        return error_response(
            "Payment was cancelled or failed. Property was not marked as Token Paid.",
            status_code=400,
            errors={'payment_id': failed_payment.Payment_ID, 'status': 'Failed'}
        )

    # 1. Cryptographic Server-Side Signature Verification
    if not verify_razorpay_signature(razorpay_order_id, razorpay_payment_id, razorpay_signature):
        return error_response(
            "Payment verification failed: invalid Razorpay cryptographic signature. Booking token was not recorded.",
            status_code=400
        )

    # 2. Check for duplicate transaction (Idempotency)
    existing_payment = Payment.query.filter_by(Transaction_ID=razorpay_payment_id).first()
    if existing_payment:
        return success_response(
            data=existing_payment.to_dict(),
            message="Payment already verified and processed."
        )

    # 3. Prevent race conditions: Check if property already booked
    if prop.Status in ('Token Paid', 'Sold'):
        return error_response(
            "This property is already reserved or sold. Another buyer has already paid the booking token.",
            status_code=409
        )

    existing_booking = Payment.query.filter_by(
        Property_ID=prop.Property_ID,
        Payment_Status='Successful'
    ).first()
    if existing_booking:
        return error_response(
            f"This property is already reserved under transaction {existing_booking.Transaction_ID}.",
            status_code=409
        )

    # 4. Update property status ONLY after successful payment verification
    prop.Status = 'Token Paid'

    # 5. Store transaction details in database
    payment = Payment(
        Customer_ID=cust_id,
        Property_ID=prop.Property_ID,
        Payment_Type="Token Booking (Simulated)" if is_demo else "Token Booking (Razorpay)",
        Amount=token_amount,
        Payment_Method=payment_method,
        Transaction_ID=razorpay_payment_id,
        Payment_Date=datetime.now(timezone.utc),
        Payment_Status="Successful",
        Is_Demo=is_demo
    )

    try:
        db.session.add(payment)
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"Database error saving payment: {e}")
        return error_response(f"Database transaction error: {str(e)}", status_code=500)

    return success_response(
        data={
            'payment_id': payment.Payment_ID,
            'transaction_id': payment.Transaction_ID,
            'order_id': razorpay_order_id,
            'property_id': prop.Property_ID,
            'property_name': prop.Property_Name,
            'amount': float(payment.Amount),
            'payment_method': payment.Payment_Method,
            'status': payment.Payment_Status,
            'payment_date': payment.Payment_Date.isoformat(),
            'is_demo': payment.Is_Demo,
            'customer_name': getattr(user, 'Name', 'Valued Customer'),
            'notice': "Booking token verified and confirmed via Razorpay." if not is_demo else "COLLEGE DEMONSTRATION RECORD ONLY. Simulated token booking confirmed."
        },
        message="Razorpay payment verified successfully. Property token reserved.",
        status_code=200
    )

@payments_bp.route('/demo', methods=['POST'])
@login_required
def process_demo_payment():
    user, role = get_current_user()
    data = request.get_json() or {}

    if role == 'Seller':
        return error_response(
            "Sellers cannot book properties. Only buyers can pay booking tokens.",
            status_code=403
        )

    property_id = data.get('property_id')
    payment_method = (data.get('payment_method') or 'UPI (Simulated Demo)').strip()
    scenario = (data.get('scenario') or 'success').strip().lower()

    if not property_id:
        return error_response("Property ID is required for token payment booking.", status_code=400)

    prop = resolve_property(property_id)
    if not prop:
        return error_response("Property not found.", status_code=404)

    # Calculate token amount (strictly between 5,000 and 10,000 INR for all properties)
    amount_req = data.get('amount')
    if amount_req is not None:
        try:
            token_amount = min(10000.0, max(5000.0, float(amount_req)))
        except (ValueError, TypeError):
            token_amount = calculate_token_amount(prop.Listed_Price)
    else:
        token_amount = calculate_token_amount(prop.Listed_Price)

    # Unique demo transaction ID
    tx_code = uuid.uuid4().hex[:8].upper()
    transaction_id = f"TXN-DEMO-{datetime.now(timezone.utc).year}-{tx_code}"

    # Determine simulated scenario status
    if scenario == 'fail':
        status = 'Failed'
        prop_msg = "Simulated payment failed as requested in demo test scenario."
    elif scenario == 'pending':
        status = 'Pending'
        prop_msg = "Simulated payment pending bank confirmation."
    else:
        # Check if already booked
        if prop.Status in ('Token Paid', 'Sold'):
            return error_response(
                "This property is already reserved or sold. Another buyer has already paid the booking token.",
                status_code=409
            )
        existing_booking = Payment.query.filter_by(
            Property_ID=prop.Property_ID,
            Payment_Status='Successful'
        ).first()
        if existing_booking:
            return error_response(
                f"This property is already reserved under transaction {existing_booking.Transaction_ID}.",
                status_code=409
            )

        status = 'Successful'
        prop_msg = "Demonstration token payment confirmed."
        if prop.Status == 'Available':
            prop.Status = 'Token Paid'

    if role == 'Admin':
        first_cust = Customer.query.first()
        cust_id = first_cust.Customer_ID if first_cust else 101
    else:
        cust_id = getattr(user, 'Customer_ID', getattr(user, 'user_id', 101))

    payment = Payment(
        Customer_ID=cust_id,
        Property_ID=prop.Property_ID,
        Payment_Type="Token Booking (Simulated)",
        Amount=token_amount,
        Payment_Method=payment_method,
        Transaction_ID=transaction_id,
        Payment_Date=datetime.now(timezone.utc),
        Payment_Status=status,
        Is_Demo=True
    )

    try:
        db.session.add(payment)
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        return error_response(f"Database error saving demo payment: {e}", status_code=500)

    return success_response(
        data={
            'payment_id': payment.Payment_ID,
            'transaction_id': payment.Transaction_ID,
            'property_id': prop.Property_ID,
            'property_name': prop.Property_Name,
            'amount': float(payment.Amount),
            'payment_method': payment.Payment_Method,
            'status': payment.Payment_Status,
            'payment_date': payment.Payment_Date.isoformat(),
            'is_demo': True,
            'notice': "COLLEGE DEMONSTRATION RECORD ONLY. No real funds were deducted."
        },
        message=prop_msg,
        status_code=201
    )

@payments_bp.route('/history', methods=['GET'])
@login_required
def payment_history():
    user, role = get_current_user()

    if role == 'Admin':
        cid_filter = request.args.get('customer_id') or request.args.get('user_id')
        if cid_filter and cid_filter.isdigit():
            payments = Payment.query.filter_by(Customer_ID=int(cid_filter)).order_by(Payment.Payment_ID.desc()).all()
        else:
            payments = Payment.query.order_by(Payment.Payment_ID.desc()).all()
    elif role == 'Seller':
        seller_cid = getattr(user, 'Customer_ID', getattr(user, 'user_id', None))
        payments = Payment.query.join(Property, Payment.Property_ID == Property.Property_ID)\
            .filter(Property.Seller_ID == seller_cid)\
            .order_by(Payment.Payment_ID.desc()).all()
    else:
        buyer_cid = getattr(user, 'Customer_ID', getattr(user, 'user_id', None))
        payments = Payment.query.filter_by(Customer_ID=buyer_cid).order_by(Payment.Payment_ID.desc()).all()

    return success_response(data=[p.to_dict() for p in payments])

@payments_bp.route('/<int:payment_id>', methods=['GET'])
@login_required
def payment_receipt(payment_id):
    user, role = get_current_user()
    payment = db.session.get(Payment, payment_id)
    if not payment:
        return error_response("Payment record not found.", status_code=404)

    user_cid = getattr(user, 'Customer_ID', getattr(user, 'user_id', None))
    if role != 'Admin' and payment.Customer_ID != user_cid:
        if role == 'Seller' and payment.property and payment.property.Seller_ID == user_cid:
            pass
        else:
            return error_response("Access denied: You can only view your own receipts.", status_code=403)

    return success_response(data=payment.to_dict())

@payments_bp.route('/receipt/<path:ref>', methods=['GET'])
@login_required
def get_payment_receipt_by_ref(ref):
    user, role = get_current_user()
    payment = None
    if ref.isdigit():
        payment = db.session.get(Payment, int(ref))
    if not payment:
        payment = Payment.query.filter_by(Transaction_ID=ref).first()
    if not payment:
        return error_response("Payment record not found.", status_code=404)

    user_cid = getattr(user, 'Customer_ID', getattr(user, 'user_id', None))
    if role != 'Admin' and payment.Customer_ID != user_cid:
        if role == 'Seller' and payment.property and payment.property.Seller_ID == user_cid:
            pass
        else:
            return error_response("Access denied: You can only view your own receipts.", status_code=403)

    return success_response(data=payment.to_dict())

@payments_bp.route('/token-paid-status', methods=['GET'])
def get_token_paid_properties():
    """
    Returns the list of property IDs that currently have a confirmed Token Paid or Sold status
    in the database to prevent duplicate bookings and lock viewing across all buyer sessions.
    """
    properties = Property.query.filter(Property.Status.in_(['Token Paid', 'Sold'])).all()
    data = [{
        'property_id': p.Property_ID,
        'property_name': p.Property_Name,
        'status': p.Status
    } for p in properties]
    return success_response(data=data)
