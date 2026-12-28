# pyright: reportMissingImports=false
# pyright: reportMissingModuleSource=false
import hashlib
import hmac
import sys
from pathlib import Path
import pytest  # type: ignore

# Ensure backend root is on sys.path
BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from app import create_app  # type: ignore  # noqa: E402
from app.extensions import db  # type: ignore  # noqa: E402
from app.models import (  # type: ignore  # noqa: E402
    Customer,
    Admin,
    Category,
    Property,
    Prediction,
    Shortlist,
    Payment,
    Review,
    MLModel,
    User
)


@pytest.fixture
def app():
    app = create_app('testing')
    with app.app_context():
        db.create_all()
        # Seed test category
        cat = Category(Category_Name="Residential Test", Description="Test category")
        db.session.add(cat)
        db.session.commit()
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def auth_tokens(app):
    """Seed buyer, seller, and admin directly into CUSTOMER and ADMIN tables and return Authorization headers."""
    with app.app_context():
        # Buyer in CUSTOMER table
        buyer = Customer(
            Name='Test Buyer',
            Email='buyer_test@example.com',
            Phone='+91 9999900001',
            Role='Buyer',
            Status='Active'
        )
        buyer.set_password('Password123')
        db.session.add(buyer)

        # Seller in CUSTOMER table
        seller = Customer(
            Name='Test Seller',
            Email='seller_test@example.com',
            Phone='+91 9999900002',
            Role='Seller',
            Status='Active'
        )
        seller.set_password('Password123')
        db.session.add(seller)

        # Admin in ADMIN table
        admin = Admin(
            Name='Admin User',
            Email='admin_test@internal.com',
            Status='Active'
        )
        admin.set_password('AdminPass123')
        db.session.add(admin)
        db.session.commit()

        buyer_id = buyer.Customer_ID
        seller_id = seller.Customer_ID
        admin_id = admin.Admin_ID

    return {
        'buyer_headers': {'Authorization': f'Bearer {buyer_id}:Buyer'},
        'seller_headers': {'Authorization': f'Bearer {seller_id}:Seller'},
        'admin_headers': {'Authorization': f'Bearer {admin_id}:Admin'}
    }

# =====================================================================
# 0. STRICT 9-TABLE SCHEMA VERIFICATION TEST
# =====================================================================


def test_exact_9_documented_tables_in_database(app):
    """
    Verify that the database contains strictly and exactly the 9 documented tables:
    CUSTOMER, ADMIN, CATEGORY, PROPERTY, PREDICTION, SHORTLIST, PAYMENT, REVIEW, ML_MODEL.
    Ensures that no extra application tables (such as USER or ENQUIRY) exist.
    """
    with app.app_context():
        inspector = db.inspect(db.engine)
        actual_tables = set(t.upper() for t in inspector.get_table_names())
        expected_tables = {
            'CUSTOMER',
            'ADMIN',
            'CATEGORY',
            'PROPERTY',
            'PREDICTION',
            'SHORTLIST',
            'PAYMENT',
            'REVIEW',
            'ML_MODEL'
        }
        assert actual_tables == expected_tables, f"Database tables mismatch: {actual_tables} != {expected_tables}"
        assert 'USER' not in actual_tables, "USER table must not exist in documented schema"
        assert 'ENQUIRY' not in actual_tables, "ENQUIRY table must not exist in documented schema"
        assert len(actual_tables) == 9, f"Expected exactly 9 tables, found {len(actual_tables)}"

# =====================================================================


# 1. AUTHENTICATION & CUSTOMER TESTS
# =====================================================================


def test_registration_success(client):
    res = client.post('/api/auth/register', json={
        'name': 'New User',
        'email': 'newuser@example.com',
        'phone': '+91 9876543210',
        'password': 'SecurePassword1',
        'role': 'Buyer'
    })
    assert res.status_code == 201
    data = res.get_json()
    assert data['success'] is True
    assert data['data']['email'] == 'newuser@example.com'
    assert 'customer_id' in data['data']
    assert 'user_id' in data['data']


def test_registration_duplicate_email_rejected(client):
    payload = {
        'name': 'Duplicate User',
        'email': 'dup@example.com',
        'phone': '+91 9876543210',
        'password': 'SecurePassword1',
        'role': 'Buyer'
    }
    r1 = client.post('/api/auth/register', json=payload)
    assert r1.status_code == 201
    r2 = client.post('/api/auth/register', json=payload)
    assert r2.status_code == 409
    assert r2.get_json()['success'] is False


def test_registration_validation_errors(client):
    res = client.post('/api/auth/register', json={
        'name': 'A', # too short
        'email': 'invalid-email',
        'phone': '123',
        'password': '123'
    })
    assert res.status_code == 400
    data = res.get_json()
    assert data['success'] is False
    assert 'errors' in data


def test_login_and_logout(client):
    client.post('/api/auth/register', json={
        'name': 'Login Tester',
        'email': 'logintest@example.com',
        'phone': '+91 9876543210',
        'password': 'ValidPassword99',
        'role': 'Buyer'
    })

    # Wrong password
    r_bad = client.post('/api/auth/login', json={
        'email': 'logintest@example.com',
        'password': 'WrongPassword'
    })
    assert r_bad.status_code == 401

    # Correct password
    r_ok = client.post('/api/auth/login', json={
        'email': 'logintest@example.com',
        'password': 'ValidPassword99'
    })
    assert r_ok.status_code == 200
    assert r_ok.get_json()['success'] is True
    assert 'customer_id' in r_ok.get_json()['data']

    # Logout
    r_logout = client.post('/api/auth/logout')
    assert r_logout.status_code == 200

# =====================================================================


# 2. PROPERTY TESTS
# =====================================================================


def test_property_crud_and_ownership(client, auth_tokens):
    seller_h = auth_tokens['seller_headers']
    buyer_h = auth_tokens['buyer_headers']

    # 1. Create property as seller
    res_create = client.post('/api/properties', json={
        'property_name': 'Test Residency',
        'category_id': 1,
        'property_type': 'Apartment',
        'address': 'Bodakdev, Ahmedabad',
        'area': 1500,
        'bedrooms': 3,
        'bathrooms': 2,
        'listed_price': 8500000,
        'description': 'Beautiful apartment'
    }, headers=seller_h)
    assert res_create.status_code == 201
    prop_id = res_create.get_json()['data']['property_id']

    # 2. Buyer cannot update property
    r_unauth_update = client.put(f'/api/properties/{prop_id}', json={
        'property_name': 'Hacked Name'
    }, headers=buyer_h)
    assert r_unauth_update.status_code == 403

    # 3. Seller updates own property
    r_update = client.put(f'/api/properties/{prop_id}', json={
        'property_name': 'Updated Test Residency',
        'listed_price': 8900000
    }, headers=seller_h)
    assert r_update.status_code == 200
    assert r_update.get_json()['data']['property_name'] == 'Updated Test Residency'

    # 4. Search and filter properties
    r_list = client.get('/api/properties?location=Bodakdev&property_type=Apartment')
    assert r_list.status_code == 200
    items = r_list.get_json()['data']
    assert len(items) >= 1

    # 5. Get single property details
    r_get = client.get(f'/api/properties/{prop_id}')
    assert r_get.status_code == 200
    assert r_get.get_json()['data']['property_id'] == prop_id

# =====================================================================


# 3. PREDICTION & MACHINE LEARNING TESTS
# =====================================================================


def test_prediction_inference_and_history(client, auth_tokens):
    buyer_h = auth_tokens['buyer_headers']

    pred_payload = {
        'location': 'bodakdev',
        'property_type': 'apartment',
        'area': 1450,
        'bedrooms': 3,
        'bathrooms': 2,
        'property_age': '1-5',
        'property_condition': 'good',
        'features': ['parking', 'security', 'lift', 'power backup']
    }

    # Public prediction
    r_pub = client.post('/api/predictions', json=pred_payload)
    assert r_pub.status_code == 200
    data_pub = r_pub.get_json()['data']
    assert 'predicted_price' in data_pub
    assert data_pub['predicted_price'] > 1000000 # Reasonable property price
    assert 'fair_market_min' in data_pub
    assert 'fair_market_max' in data_pub
    assert data_pub['saved_to_history'] is False

    # Authenticated prediction saves to history in PREDICTION table
    r_auth = client.post('/api/predictions', json=pred_payload, headers=buyer_h)
    assert r_auth.status_code == 200
    data_auth = r_auth.get_json()['data']
    assert data_auth['saved_to_history'] is True

    # Retrieve history
    r_hist = client.get('/api/predictions/history', headers=buyer_h)
    assert r_hist.status_code == 200
    history_items = r_hist.get_json()['data']
    assert len(history_items) >= 1
    assert 'customer_id' in history_items[0]

# =====================================================================


# 4. SHORTLIST & REVIEW TESTS
# =====================================================================


def test_shortlist_and_reviews(client, auth_tokens):
    seller_h = auth_tokens['seller_headers']
    buyer_h = auth_tokens['buyer_headers']

    # Create test property
    r_p = client.post('/api/properties', json={
        'property_name': 'Shortlist Villa',
        'category_id': 1,
        'property_type': 'Villa',
        'address': 'Satellite, Ahmedabad',
        'area': 2500,
        'bedrooms': 4,
        'bathrooms': 4,
        'listed_price': 15000000
    }, headers=seller_h)
    prop_id = r_p.get_json()['data']['property_id']

    # Add to shortlist
    r_sl = client.post('/api/shortlist', json={'property_id': prop_id}, headers=buyer_h)
    assert r_sl.status_code in [200, 201]

    # Duplicate check
    r_sl_dup = client.post('/api/shortlist', json={'property_id': prop_id}, headers=buyer_h)
    assert r_sl_dup.status_code == 200
    assert "already in your shortlist" in r_sl_dup.get_json()['message']

    # List shortlist
    r_list_sl = client.get('/api/shortlist', headers=buyer_h)
    assert len(r_list_sl.get_json()['data']) == 1
    assert 'customer_id' in r_list_sl.get_json()['data'][0]

    # Remove from shortlist
    r_del_sl = client.delete(f'/api/shortlist/{prop_id}', headers=buyer_h)
    assert r_del_sl.status_code == 200

    # Submit review
    r_rev = client.post('/api/reviews', json={
        'property_id': prop_id,
        'rating': 5,
        'comment': 'Outstanding architecture and location.'
    }, headers=buyer_h)
    assert r_rev.status_code == 201
    assert 'customer_id' in r_rev.get_json()['data']

    # Invalid rating rejected
    r_bad_rev = client.post('/api/reviews', json={
        'property_id': prop_id,
        'rating': 10 # must be 1-5
    }, headers=buyer_h)
    assert r_bad_rev.status_code == 400

# =====================================================================


# 5. SIMULATED DEMO PAYMENT TESTS
# =====================================================================


def test_simulated_demo_payment_workflow(client, auth_tokens):
    seller_h = auth_tokens['seller_headers']
    buyer_h = auth_tokens['buyer_headers']

    r_p = client.post('/api/properties', json={
        'property_name': 'Demo Penthouse',
        'category_id': 1,
        'property_type': 'Penthouse',
        'address': 'SG Highway, Ahmedabad',
        'area': 3000,
        'bedrooms': 4,
        'bathrooms': 4,
        'listed_price': 22000000
    }, headers=seller_h)
    prop_id = r_p.get_json()['data']['property_id']

    # Successful scenario
    r_pay_success = client.post('/api/payments/demo', json={
        'property_id': prop_id,
        'payment_method': 'UPI (Demo)',
        'scenario': 'success'
    }, headers=buyer_h)
    assert r_pay_success.status_code == 201
    pay_data = r_pay_success.get_json()['data']
    assert pay_data['is_demo'] is True
    assert pay_data['status'] == 'Successful'
    assert pay_data['transaction_id'].startswith('TXN-DEMO-')

    # Failed scenario
    r_pay_fail = client.post('/api/payments/demo', json={
        'property_id': prop_id,
        'scenario': 'fail'
    }, headers=buyer_h)
    assert r_pay_fail.status_code == 201
    assert r_pay_fail.get_json()['data']['status'] == 'Failed'

    # Check payment history
    r_hist = client.get('/api/payments/history', headers=buyer_h)
    assert r_hist.status_code == 200
    assert len(r_hist.get_json()['data']) >= 2

    # --- Razorpay Payment Gateway Tests ---
    r_p2 = client.post('/api/properties', json={
        'property_name': 'Razorpay Test Villa',
        'address': 'Bodakdev, Ahmedabad',
        'area': 2500,
        'bedrooms': 3,
        'bathrooms': 3,
        'listed_price': 8200000
    }, headers=seller_h)
    prop2_id = r_p2.get_json()['data']['property_id']

    # Seller attempts to book -> Rejected (Sellers list and manage for free)
    r_seller_order = client.post('/api/payments/razorpay/create-order', json={
        'property_id': prop2_id
    }, headers=seller_h)
    assert r_seller_order.status_code == 403

    # Buyer creates Razorpay order -> Token amount strictly between 5,000 and 10,000 INR
    r_order = client.post('/api/payments/razorpay/create-order', json={
        'property_id': prop2_id
    }, headers=buyer_h)
    assert r_order.status_code == 201
    order_data = r_order.get_json()['data']
    assert 5000.0 <= order_data['token_amount_inr'] <= 10000.0
    assert order_data['amount'] == int(order_data['token_amount_inr'] * 100)
    assert order_data['order_id'].startswith('order_')

    # Razorpay verification fails with invalid signature
    r_verify_bad = client.post('/api/payments/razorpay/verify', json={
        'property_id': prop2_id,
        'razorpay_order_id': order_data['order_id'],
        'razorpay_payment_id': 'pay_invalid_123',
        'razorpay_signature': 'invalid_bad_hmac_signature'
    }, headers=buyer_h)
    assert r_verify_bad.status_code == 400

    # Razorpay verification succeeds with valid HMAC SHA256 signature
    pay_id = "pay_rzp_test_success_999"
    secret = "mock_razorpay_secret_demo_2026"
    valid_sig = hmac.new(secret.encode('utf-8'), f"{order_data['order_id']}|{pay_id}".encode('utf-8'), hashlib.sha256).hexdigest()

    r_verify_good = client.post('/api/payments/razorpay/verify', json={
        'property_id': prop2_id,
        'razorpay_order_id': order_data['order_id'],
        'razorpay_payment_id': pay_id,
        'razorpay_signature': valid_sig
    }, headers=buyer_h)
    assert r_verify_good.status_code == 200
    v_data = r_verify_good.get_json()['data']
    assert v_data['status'] == 'Successful'
    assert v_data['payment_method'] == 'Razorpay'

    # Property status updated to 'Token Paid' only after verification
    r_check_prop = client.get(f'/api/properties/{prop2_id}')
    assert r_check_prop.get_json()['data']['status'] == 'Token Paid'

# =====================================================================


# 6. ADMINISTRATOR & REPORT TESTS
# =====================================================================


def test_admin_dashboard_and_reports(client, auth_tokens):
    admin_h = auth_tokens['admin_headers']
    buyer_h = auth_tokens['buyer_headers']

    # Non-admin forbidden from dashboard
    r_forbidden = client.get('/api/admin/dashboard', headers=buyer_h)
    assert r_forbidden.status_code == 403

    # Admin dashboard allowed
    r_dash = client.get('/api/admin/dashboard', headers=admin_h)
    assert r_dash.status_code == 200
    data = r_dash.get_json()['data']
    assert 'stats' in data
    assert 'total_customers' in data['stats']
    assert 'total_users' in data['stats']

    # List customers via admin endpoints
    r_custs = client.get('/api/admin/customers', headers=admin_h)
    assert r_custs.status_code == 200
    assert len(r_custs.get_json()['data']) >= 2

    # Reports
    r_summary = client.get('/api/reports/summary', headers=admin_h)
    assert r_summary.status_code == 200

    r_prop_rep = client.get('/api/reports/properties', headers=admin_h)
    assert r_prop_rep.status_code == 200

    r_cust_rep = client.get('/api/reports/customers', headers=admin_h)
    assert r_cust_rep.status_code == 200

    # CSV Export
    r_csv = client.get('/api/reports/export-csv?type=properties', headers=admin_h)
    assert r_csv.status_code == 200
    assert r_csv.content_type.startswith('text/csv')
    assert b"Property ID" in r_csv.data

# =====================================================================


# 7. IMAGE UPLOAD & PROFILE UPDATE TESTS
# =====================================================================


def test_image_upload_and_property_linking(client, auth_tokens):
    import io
    seller_h = auth_tokens['seller_headers']

    # Upload an image
    file_data = (io.BytesIO(b"fake image data"), "test_house.jpg")
    r_upload = client.post(
        '/api/properties/upload-image',
        data={'image': file_data},
        content_type='multipart/form-data',
        headers=seller_h
    )
    assert r_upload.status_code == 201
    upload_res = r_upload.get_json()['data']
    assert 'image_path' in upload_res
    assert upload_res['image_path'].startswith('assets/images/uploads/')

    # Create property using the returned uploaded image path
    r_create = client.post('/api/properties', json={
        'property_name': 'Uploaded Image Villa',
        'category_id': 1,
        'property_type': 'Villa',
        'address': 'Satellite, Ahmedabad',
        'area': 2100,
        'bedrooms': 3,
        'bathrooms': 3,
        'listed_price': 11000000,
        'image_path': upload_res['image_path']
    }, headers=seller_h)
    assert r_create.status_code == 201
    assert r_create.get_json()['data']['image_path'] == upload_res['image_path']


def test_profile_update(client, auth_tokens):
    buyer_h = auth_tokens['buyer_headers']

    r_update = client.put('/api/auth/profile', json={
        'name': 'Updated Test Buyer Name',
        'phone': '+91 9123456789',
        'address': 'Navrangpura, Ahmedabad'
    }, headers=buyer_h)
    assert r_update.status_code == 200
    data = r_update.get_json()['data']
    assert data['name'] == 'Updated Test Buyer Name'
    assert data['phone'] == '+91 9123456789'
    assert data['address'] == 'Navrangpura, Ahmedabad'

# =====================================================================


# 8. ENQUIRIES GRACEFUL DEACTIVATION WORKFLOW TESTS
# =====================================================================


def test_enquiry_lifecycle_graceful(client, auth_tokens):
    """
    Verify that property inquiries are handled gracefully without requiring an ENQUIRY table.
    Validates target property and returns seller contact details cleanly.
    """
    seller_h = auth_tokens['seller_headers']
    buyer_h = auth_tokens['buyer_headers']

    # 1. Create a property
    r_p = client.post('/api/properties', json={
        'property_name': 'Enquiry Test Home',
        'category_id': 1,
        'property_type': 'Apartment',
        'address': 'Bodakdev, Ahmedabad',
        'area': 1400,
        'bedrooms': 3,
        'bathrooms': 2,
        'listed_price': 7500000
    }, headers=seller_h)
    prop_id = r_p.get_json()['data']['property_id']

    # 2. Buyer submits enquiry -> Acknowledged with seller contact information
    r_enq = client.post('/api/enquiries', json={
        'property_id': prop_id,
        'subject': 'Inquiry about availability',
        'message': 'Is this property ready to move?',
        'phone': '+91 9876500000'
    }, headers=buyer_h)
    assert r_enq.status_code == 201
    enq_data = r_enq.get_json()['data']
    assert enq_data['status'] == 'Acknowledged'
    assert 'seller' in enq_data
    assert enq_data['seller']['seller_name'] == 'Test Seller'

    # 3. GET /api/enquiries returns empty list gracefully
    r_seller_enqs = client.get('/api/enquiries', headers=seller_h)
    assert r_seller_enqs.status_code == 200
    assert isinstance(r_seller_enqs.get_json()['data'], list)

    # 4. Status and Delete routes return acknowledgment stubs
    r_status = client.put('/api/enquiries/1/status', json={'status': 'Contacted'}, headers=seller_h)
    assert r_status.status_code == 200

    r_del = client.delete('/api/enquiries/1', headers=seller_h)
    assert r_del.status_code == 200

# =====================================================================
# 9. 404 & SAFE ERROR HANDLING TESTS
# =====================================================================


def test_missing_property_returns_404(client):
    res = client.get('/api/properties/999999')
    assert res.status_code == 404
    assert res.get_json()['success'] is False

# =====================================================================
# 10. COMPREHENSIVE DATA ISOLATION & ALL 9 TABLES VERIFICATION TEST
# =====================================================================


def test_all_9_tables_data_operations_and_isolation(client, app):
    """
    End-to-end verification covering actual data storage, updates, deletion,
    and user data isolation across all 9 documented tables:
    1. CUSTOMER
    2. ADMIN
    3. CATEGORY
    4. PROPERTY
    5. PREDICTION
    6. SHORTLIST
    7. PAYMENT
    8. REVIEW
    9. ML_MODEL
    """
    # --- 1. CUSTOMER TABLE (Registration & Profile Update) ---
    r_b1 = client.post('/api/auth/register', json={
        'name': 'Buyer One',
        'email': 'buyer1@example.com',
        'phone': '+91 9800000001',
        'password': 'Password123',
        'role': 'Buyer'
    })
    assert r_b1.status_code == 201
    b1_id = r_b1.get_json()['data']['customer_id']
    b1_token = r_b1.get_json()['token']
    b1_h = {'Authorization': f'Bearer {b1_token}'}

    r_b2 = client.post('/api/auth/register', json={
        'name': 'Buyer Two',
        'email': 'buyer2@example.com',
        'phone': '+91 9800000002',
        'password': 'Password123',
        'role': 'Buyer'
    })
    assert r_b2.status_code == 201
    b2_id = r_b2.get_json()['data']['customer_id']
    assert b2_id > 0
    b2_token = r_b2.get_json()['token']
    b2_h = {'Authorization': f'Bearer {b2_token}'}

    r_s1 = client.post('/api/auth/register', json={
        'name': 'Seller One',
        'email': 'seller1@example.com',
        'phone': '+91 9800000003',
        'password': 'Password123',
        'role': 'Seller'
    })
    assert r_s1.status_code == 201
    s1_id = r_s1.get_json()['data']['customer_id']
    assert s1_id > 0
    s1_token = r_s1.get_json()['token']
    s1_h = {'Authorization': f'Bearer {s1_token}'}

    r_s2 = client.post('/api/auth/register', json={
        'name': 'Seller Two',
        'email': 'seller2@example.com',
        'phone': '+91 9800000004',
        'password': 'Password123',
        'role': 'Seller'
    })
    assert r_s2.status_code == 201
    s2_id = r_s2.get_json()['data']['customer_id']
    assert s2_id > 0
    s2_token = r_s2.get_json()['token']
    s2_h = {'Authorization': f'Bearer {s2_token}'}

    # Verify Profile Update persists into CUSTOMER table
    r_prof = client.put('/api/auth/profile', json={
        'name': 'Buyer One Updated',
        'phone': '+91 9800009999',
        'address': 'Bodakdev, Ahmedabad'
    }, headers=b1_h)
    assert r_prof.status_code == 200
    assert r_prof.get_json()['data']['name'] == 'Buyer One Updated'

    with app.app_context():
        c1 = db.session.get(Customer, b1_id)
        assert c1.Name == 'Buyer One Updated'
        assert c1.Phone == '+91 9800009999'

    # --- 2. ADMIN TABLE (Admin Login & Auth) ---
    with app.app_context():
        adm = Admin(Name='Sys Admin', Email='admin@housepredict.internal', Status='Active')
        adm.set_password('AdminPass2026')
        db.session.add(adm)
        db.session.commit()
        adm_id = adm.Admin_ID
        assert adm_id > 0

    r_adm_login = client.post('/api/auth/login', json={
        'email': 'admin@housepredict.internal',
        'password': 'AdminPass2026',
        'role': 'Admin'
    })
    assert r_adm_login.status_code == 200
    adm_token = r_adm_login.get_json()['token']
    adm_h = {'Authorization': f'Bearer {adm_token}'}

    # --- 3. CATEGORY TABLE (Admin Add, Update, Delete) ---
    r_cat = client.post('/api/categories', json={
        'category_name': 'Eco Penthouse',
        'description': 'Green certified sky residences',
        'status': 'Active'
    }, headers=adm_h)
    assert r_cat.status_code == 201
    new_cat_id = r_cat.get_json()['data']['category_id']

    r_cat_up = client.put(f'/api/categories/{new_cat_id}', json={
        'description': 'Updated eco description'
    }, headers=adm_h)
    assert r_cat_up.status_code == 200
    assert r_cat_up.get_json()['data']['description'] == 'Updated eco description'

    with app.app_context():
        cat_rec = db.session.get(Category, new_cat_id)
        assert cat_rec.Category_Name == 'Eco Penthouse'

    # --- 4. PROPERTY TABLE (Seller Add, Edit, Ownership Check) ---
    r_p1 = client.post('/api/properties', json={
        'property_name': 'Seller1 Penthouse',
        'category_id': new_cat_id,
        'property_type': 'Penthouse',
        'address': 'Bodakdev, Ahmedabad',
        'area': 2200,
        'bedrooms': 3,
        'bathrooms': 3,
        'listed_price': 14000000
    }, headers=s1_h)
    assert r_p1.status_code == 201
    prop1_id = r_p1.get_json()['data']['property_id']

    # Seller 2 attempts to edit Seller 1's property -> Forbidden (403) Data Isolation!
    r_hack_edit = client.put(f'/api/properties/{prop1_id}', json={
        'property_name': 'Hacked by Seller 2'
    }, headers=s2_h)
    assert r_hack_edit.status_code == 403

    # Seller 1 updates own property -> Success
    r_s1_edit = client.put(f'/api/properties/{prop1_id}', json={
        'property_name': 'Seller1 Penthouse Verified'
    }, headers=s1_h)
    assert r_s1_edit.status_code == 200

    with app.app_context():
        prop_rec = db.session.get(Property, prop1_id)
        assert prop_rec.Property_Name == 'Seller1 Penthouse Verified'
        assert User is Customer

    # --- 5. PREDICTION TABLE (Buyer Generates Prediction & History Isolation) ---
    r_pred_b1 = client.post('/api/predictions', json={
        'property_id': prop1_id,
        'location': 'Bodakdev, Ahmedabad',
        'area': 2200,
        'bedrooms': 3,
        'bathrooms': 3,
        'property_type': 'Penthouse',
        'save_history': True
    }, headers=b1_h)
    assert r_pred_b1.status_code == 200
    assert r_pred_b1.get_json()['data']['saved_to_history'] is True
    pred1_id = r_pred_b1.get_json()['data']['prediction_id']

    # Buyer 1 sees their prediction history
    r_hist_b1 = client.get('/api/predictions/history', headers=b1_h)
    assert any(p['prediction_id'] == pred1_id for p in r_hist_b1.get_json()['data'])

    # Buyer 2 CANNOT see Buyer 1's prediction history -> Data Isolation Verified!
    r_hist_b2 = client.get('/api/predictions/history', headers=b2_h)
    assert not any(p['prediction_id'] == pred1_id for p in r_hist_b2.get_json()['data'])

    with app.app_context():
        pred_rec = Prediction.query.filter_by(Prediction_ID=pred1_id).first()
        assert pred_rec is not None
        assert pred_rec.Customer_ID == b1_id

    # --- 6. SHORTLIST TABLE (Buyer Shortlist & Removal) ---
    r_sl = client.post('/api/shortlist', json={'property_id': prop1_id}, headers=b1_h)
    assert r_sl.status_code in [200, 201]

    # Buyer 2 has empty shortlist (Data Isolation!)
    r_sl_b2 = client.get('/api/shortlist', headers=b2_h)
    assert len(r_sl_b2.get_json()['data']) == 0

    # Buyer 1 removes from shortlist -> Deleted from SHORTLIST table
    r_sl_del = client.delete(f'/api/shortlist/{prop1_id}', headers=b1_h)
    assert r_sl_del.status_code == 200

    with app.app_context():
        sl_item = Shortlist.query.filter_by(Customer_ID=b1_id, Property_ID=prop1_id).first()
        assert sl_item is None

    # --- 7. PAYMENT TABLE (Simulated Demo Token Payment ₹8,200) ---
    r_pay = client.post('/api/payments/demo', json={
        'property_id': prop1_id,
        'amount': 8200,
        'payment_method': 'UPI (Demo)',
        'scenario': 'success'
    }, headers=b1_h)
    assert r_pay.status_code == 201
    pay_data = r_pay.get_json()['data']
    assert pay_data['amount'] == 8200.0
    pay_id = pay_data['payment_id']

    # Buyer 2 cannot view Buyer 1's receipt -> Data Isolation Verified!
    r_rcpt_b2 = client.get(f'/api/payments/{pay_id}', headers=b2_h)
    assert r_rcpt_b2.status_code == 403

    # Buyer 1 views own receipt
    r_rcpt_b1 = client.get(f'/api/payments/{pay_id}', headers=b1_h)
    assert r_rcpt_b1.status_code == 200

    with app.app_context():
        pay_rec = db.session.get(Payment, pay_id)
        assert pay_rec is not None
        assert pay_rec.Amount == 8200.0

    # --- 8. REVIEW TABLE (Submitted Review Saved in REVIEW Table) ---
    r_rev = client.post('/api/reviews', json={
        'property_id': prop1_id,
        'rating': 5,
        'comment': 'Exceptional architecture and daylighting in Bodakdev.'
    }, headers=b1_h)
    assert r_rev.status_code == 201
    rev_id = r_rev.get_json()['data']['review_id']

    with app.app_context():
        rev_rec = db.session.get(Review, rev_id)
        assert rev_rec.Customer_ID == b1_id
        assert rev_rec.Property_ID == prop1_id
        assert rev_rec.Rating == 5
        assert rev_rec.Comment == 'Exceptional architecture and daylighting in Bodakdev.'

    # --- 9. ML_MODEL TABLE (ML Model Retrieval) ---
    with app.app_context():
        ml_rec = MLModel(
            Model_Name='Random Forest Regressor',
            Version='v2.0',
            Accuracy=91.80,
            R2_Score=0.9180,
            RMSE=385000.00,
            Artifact_Path='ml/artifacts/rf_model_v2.joblib',
            Status='Active'
        )
        db.session.add(ml_rec)
        db.session.commit()

    r_ml = client.get('/api/admin/ml-models', headers=adm_h)
    assert r_ml.status_code == 200
    models = r_ml.get_json()['data']
    assert any(m['version'] == 'v2.0' and m['model_name'] == 'Random Forest Regressor' for m in models)


if __name__ == '__main__':
    # Allows running tests directly via `python backend/tests/test_backend.py` or editor Run button
    exit_code = pytest.main([__file__, '-v'])
    sys.exit(exit_code)
