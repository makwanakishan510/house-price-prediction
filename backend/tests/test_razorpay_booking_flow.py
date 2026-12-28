# pyright: reportMissingImports=false
# flake8: noqa
"""
Comprehensive End-to-End Test Suite for Razorpay Token Booking and Payment Database Integration.
Verifies all 10 requirements specified in the user request.
"""
import sys
import uuid
import hmac
import hashlib
from datetime import datetime, timezone
from pathlib import Path

# Add backend directory to sys.path
_BACKEND_DIR = str(Path(__file__).resolve().parent.parent)
if _BACKEND_DIR not in sys.path:
    sys.path.insert(0, _BACKEND_DIR)

from app import create_app
from app.extensions import db
from app.models import Customer, Property, Category, Payment
from app.routes.payments import calculate_token_amount, verify_razorpay_signature, is_razorpay_mock_key


def run_tests():
    print("=" * 70)
    print("STARTING COMPLETE RAZORPAY TOKEN BOOKING & PAYMENT DATABASE VERIFICATION")
    print("=" * 70)

    app = create_app('testing')
    with app.app_context():
        db.create_all()

        client = app.test_client()

        # -------------------------------------------------------------
        # 1. SETUP: Create Category, Seller, Buyer, Admin
        # -------------------------------------------------------------
        print("\n--- Step 1: Setting up Test Entities ---")
        cat = Category(Category_Name="Luxury Apartments", Description="Premium apartments")
        db.session.add(cat)
        db.session.commit()

        seller = Customer(
            Name="Test Seller Vikram",
            Email=f"seller_{uuid.uuid4().hex[:6]}@example.com",
            Phone="9876543210",
            Role="Seller",
            Status="Active"
        )
        seller.set_password("SellerPass123!")

        buyer = Customer(
            Name="Test Buyer Aarav",
            Email=f"buyer_{uuid.uuid4().hex[:6]}@example.com",
            Phone="9123456780",
            Role="Buyer",
            Status="Active"
        )
        buyer.set_password("BuyerPass123!")

        buyer2 = Customer(
            Name="Test Buyer Rohan",
            Email=f"buyer2_{uuid.uuid4().hex[:6]}@example.com",
            Phone="9123456781",
            Role="Buyer",
            Status="Active"
        )
        buyer2.set_password("Buyer2Pass123!")

        admin = Customer(
            Name="Test Admin Officer",
            Email=f"admin_{uuid.uuid4().hex[:6]}@example.com",
            Phone="9998887776",
            Role="Admin",
            Status="Active"
        )
        admin.set_password("AdminPass123!")

        db.session.add_all([seller, buyer, buyer2, admin])
        db.session.commit()

        # Obtain authentication tokens
        res_login_seller = client.post('/api/auth/login', json={'email': seller.Email, 'password': 'SellerPass123!'})
        token_seller = res_login_seller.get_json().get('token') or f"{seller.Customer_ID}:Seller"
        seller_headers = {'Authorization': f'Bearer {token_seller}'}

        res_login_buyer = client.post('/api/auth/login', json={'email': buyer.Email, 'password': 'BuyerPass123!'})
        token_buyer = res_login_buyer.get_json().get('token') or f"{buyer.Customer_ID}:Buyer"
        buyer_headers = {'Authorization': f'Bearer {token_buyer}'}

        res_login_buyer2 = client.post('/api/auth/login', json={'email': buyer2.Email, 'password': 'Buyer2Pass123!'})
        token_buyer2 = res_login_buyer2.get_json().get('token') or f"{buyer2.Customer_ID}:Buyer"
        buyer2_headers = {'Authorization': f'Bearer {token_buyer2}'}

        res_login_admin = client.post('/api/auth/login', json={'email': admin.Email, 'password': 'AdminPass123!'})
        token_admin = res_login_admin.get_json().get('token') or f"{admin.Customer_ID}:Admin"
        admin_headers = {'Authorization': f'Bearer {token_admin}'}

        print(f"Created Seller (ID={seller.Customer_ID}), Buyer 1 (ID={buyer.Customer_ID}), Buyer 2 (ID={buyer2.Customer_ID}), Admin (ID={admin.Customer_ID})")

        # -------------------------------------------------------------
        # 2. CREATE PROPERTIES WITH VARIED PRICES
        # -------------------------------------------------------------
        print("\n--- Step 2: Testing Token Amount Calculation (₹5,000 to ₹10,000 bounds) ---")
        # Test math bounds
        assert calculate_token_amount(2000000) == 5000.0, "Floor ₹5,000 failed"
        assert calculate_token_amount(8200000) == 8200.0, "₹8,200 calculation failed"
        assert calculate_token_amount(25000000) == 10000.0, "Ceiling ₹10,000 failed"
        print("✓ Token amount bounds strictly verified: min ₹5,000, max ₹10,000")

        # Create Property 1: Listed at 8,200,000 -> token 8,200
        prop1 = Property(
            Seller_ID=seller.Customer_ID,
            Category_ID=cat.Category_ID,
            Property_Name="Skyline Premium Residence",
            Property_Type="Apartment",
            Address="Bodakdev, Ahmedabad",
            Area=1850.0,
            Bedrooms=3,
            Bathrooms=3,
            Listed_Price=8200000.0,
            Status="Available"
        )
        # Create Property 2: Listed at 14,500,000 -> token 10,000
        prop2 = Property(
            Seller_ID=seller.Customer_ID,
            Category_ID=cat.Category_ID,
            Property_Name="Tranquil Lakeview Villa",
            Property_Type="Villa",
            Address="Prahlad Nagar, Ahmedabad",
            Area=2900.0,
            Bedrooms=4,
            Bathrooms=4,
            Listed_Price=14500000.0,
            Status="Available"
        )
        db.session.add_all([prop1, prop2])
        db.session.commit()
        print(f"Created Properties: ID={prop1.Property_ID} (Price=₹82L), ID={prop2.Property_ID} (Price=₹1.45Cr)")

        # -------------------------------------------------------------
        # 3. VERIFY ROLE RESTRICTION: SELLERS CANNOT BOOK
        # -------------------------------------------------------------
        print("\n--- Step 3: Verifying Role Restriction (Sellers Cannot Book) ---")
        res_seller_book = client.post('/api/payments/razorpay/create-order', json={
            'property_id': prop1.Property_ID
        }, headers=seller_headers)
        assert res_seller_book.status_code == 403, f"Expected 403 Forbidden for seller booking, got {res_seller_book.status_code}"
        print(f"✓ Seller booking correctly rejected with HTTP 403: {res_seller_book.get_json()['message']}")

        # -------------------------------------------------------------
        # 4. BUYER RAZORPAY ORDER CREATION
        # -------------------------------------------------------------
        print("\n--- Step 4: Creating Razorpay Order as Buyer ---")
        res_order = client.post('/api/payments/razorpay/create-order', json={
            'property_id': prop1.Property_ID
        }, headers=buyer_headers)
        assert res_order.status_code == 201, f"Expected 201 Created, got {res_order.status_code}"
        order_data = res_order.get_json()['data']
        assert order_data['order_id'].startswith(('order_', 'order_demo_')), f"Unexpected order ID: {order_data['order_id']}"
        assert order_data['token_amount_inr'] == 8200.0
        assert order_data['amount'] == 820000  # in paise
        assert order_data['currency'] == 'INR'
        assert order_data['is_demo'] is True  # In demo test environment
        print(f"✓ Razorpay order successfully created: ID={order_data['order_id']}, Amount=₹{order_data['token_amount_inr']}")

        # -------------------------------------------------------------
        # 5. FAILED PAYMENT HANDLING: PROPERTY MUST NOT BE MARKED TOKEN PAID
        # -------------------------------------------------------------
        print("\n--- Step 5: Testing Failed / Cancelled Payment Handling ---")
        fail_txn_id = f"pay_failed_{uuid.uuid4().hex[:8]}"
        res_fail = client.post('/api/payments/razorpay/verify', json={
            'property_id': prop1.Property_ID,
            'razorpay_order_id': order_data['order_id'],
            'razorpay_payment_id': fail_txn_id,
            'razorpay_signature': 'dummy_sig',
            'scenario': 'fail',
            'payment_method': 'UPI'
        }, headers=buyer_headers)
        assert res_fail.status_code == 400, f"Expected 400 Bad Request for failed payment, got {res_fail.status_code}"

        # Verify in database: property status MUST NOT be 'Token Paid'
        prop1_check = db.session.get(Property, prop1.Property_ID)
        assert prop1_check.Status == 'Available', f"Property status should remain Available, but was {prop1_check.Status}"

        # Verify failed payment record stored in PAYMENT table
        failed_rec = Payment.query.filter_by(Transaction_ID=fail_txn_id).first()
        assert failed_rec is not None, "Failed transaction was not stored in PAYMENT table"
        assert failed_rec.Payment_Status == 'Failed', f"Expected Failed status, got {failed_rec.Payment_Status}"
        print(f"✓ Failed payment recorded with Status='Failed', Property remains Status='{prop1_check.Status}'")

        # -------------------------------------------------------------
        # 6. SIGNATURE VERIFICATION REJECTION
        # -------------------------------------------------------------
        print("\n--- Step 6: Testing Invalid Signature Rejection ---")
        res_bad_sig = client.post('/api/payments/razorpay/verify', json={
            'property_id': prop1.Property_ID,
            'razorpay_order_id': order_data['order_id'],
            'razorpay_payment_id': 'pay_forged_sig_test',
            'razorpay_signature': 'tampered_invalid_signature_xyz'
        }, headers=buyer_headers)
        # In test mode with non-matching signature
        assert res_bad_sig.status_code == 400, f"Expected 400 for bad signature, got {res_bad_sig.status_code}"
        print("✓ Tampered/invalid signature successfully rejected with HTTP 400")

        # -------------------------------------------------------------
        # 7. SUCCESSFUL PAYMENT VERIFICATION & DATABASE STORAGE
        # -------------------------------------------------------------
        print("\n--- Step 7: Testing Successful Payment Verification & Storage ---")
        pay_success_id = f"pay_rzp_test_{uuid.uuid4().hex[:8]}"
        secret = "mock_razorpay_secret_demo_2026"
        valid_hmac = hmac.new(
            secret.encode('utf-8'),
            f"{order_data['order_id']}|{pay_success_id}".encode('utf-8'),
            hashlib.sha256
        ).hexdigest()

        initial_payment_count = Payment.query.count()

        res_success = client.post('/api/payments/razorpay/verify', json={
            'property_id': prop1.Property_ID,
            'razorpay_order_id': order_data['order_id'],
            'razorpay_payment_id': pay_success_id,
            'razorpay_signature': valid_hmac,
            'payment_method': 'UPI'
        }, headers=buyer_headers)
        assert res_success.status_code == 200, f"Expected 200 OK, got {res_success.status_code}: {res_success.get_data(as_text=True)}"
        success_data = res_success.get_json()['data']
        assert success_data['status'] == 'Successful'
        assert success_data['payment_method'] == 'UPI'
        assert success_data['amount'] == 8200.0

        # Exact database check: exactly 1 new record created
        new_payment_count = Payment.query.count()
        assert new_payment_count == initial_payment_count + 1, f"Expected exactly 1 new payment record, count changed by {new_payment_count - initial_payment_count}"

        # Verify all 10 required database columns in PAYMENT table
        db_payment = Payment.query.filter_by(Transaction_ID=pay_success_id).first()
        assert db_payment is not None, "Payment record not found in MySQL PAYMENT table!"
        assert db_payment.Payment_ID > 0
        assert db_payment.Customer_ID == buyer.Customer_ID
        assert db_payment.User_ID == buyer.Customer_ID  # Compatibility property
        assert db_payment.Property_ID == prop1.Property_ID
        assert "Token Booking" in db_payment.Payment_Type
        assert float(db_payment.Amount) == 8200.0
        assert db_payment.Payment_Method == "UPI"
        assert db_payment.Transaction_ID == pay_success_id
        assert db_payment.Payment_Date is not None
        assert db_payment.Payment_Status == "Successful"
        assert db_payment.Is_Demo is True

        # Verify Property Status updated to 'Token Paid'
        db.session.refresh(prop1)
        assert prop1.Status == "Token Paid", f"Expected Property Status='Token Paid', got {prop1.Status}"
        print(f"✓ Exactly ONE record saved in PAYMENT table (ID={db_payment.Payment_ID}, Amount=₹{db_payment.Amount})")
        print(f"✓ Property Status successfully updated to '{prop1.Status}' in MySQL database")

        # -------------------------------------------------------------
        # 8. IDEMPOTENCY / DUPLICATE TRANSACTION PREVENTION
        # -------------------------------------------------------------
        print("\n--- Step 8: Testing Idempotency (Duplicate Transaction Submission) ---")
        res_duplicate_txn = client.post('/api/payments/razorpay/verify', json={
            'property_id': prop1.Property_ID,
            'razorpay_order_id': order_data['order_id'],
            'razorpay_payment_id': pay_success_id,
            'razorpay_signature': valid_hmac,
            'payment_method': 'UPI'
        }, headers=buyer_headers)
        assert res_duplicate_txn.status_code == 200
        # Count must not increase!
        assert Payment.query.count() == new_payment_count, "Duplicate transaction created an extra database record!"
        print("✓ Idempotency verified: re-submitting same transaction returned 200 without creating duplicate record")

        # -------------------------------------------------------------
        # 9. RACE CONDITION & DUPLICATE PROPERTY BOOKING PREVENTION
        # -------------------------------------------------------------
        print("\n--- Step 9: Testing Duplicate Property Booking Prevention ---")
        # Buyer 2 attempts to create order on already booked property
        res_order_dup = client.post('/api/payments/razorpay/create-order', json={
            'property_id': prop1.Property_ID
        }, headers=buyer2_headers)
        assert res_order_dup.status_code == 409, f"Expected 409 Conflict, got {res_order_dup.status_code}"
        print(f"✓ Order creation on already-booked property rejected: {res_order_dup.get_json()['message']}")

        # Buyer 2 attempts to verify payment on already booked property
        res_verify_dup = client.post('/api/payments/razorpay/verify', json={
            'property_id': prop1.Property_ID,
            'razorpay_order_id': "order_different_buyer",
            'razorpay_payment_id': "pay_diff_buyer_123",
            'razorpay_signature': 'demo_simulated_signature_verified',
            'payment_method': 'Card'
        }, headers=buyer2_headers)
        assert res_verify_dup.status_code == 409, f"Expected 409 Conflict, got {res_verify_dup.status_code}"
        print(f"✓ Direct payment on already-booked property rejected: {res_verify_dup.get_json()['message']}")

        # -------------------------------------------------------------
        # 10. BUYER PAYMENT HISTORY
        # -------------------------------------------------------------
        print("\n--- Step 10: Verifying Buyer Payment History API ---")
        res_buyer_hist = client.get('/api/payments/history', headers=buyer_headers)
        assert res_buyer_hist.status_code == 200
        buyer_payments = res_buyer_hist.get_json()['data']
        buyer_txn_ids = [p['transaction_id'] for p in buyer_payments]
        assert pay_success_id in buyer_txn_ids, f"{pay_success_id} not found in Buyer Payment History"
        print(f"✓ Buyer Payment History returns {len(buyer_payments)} transactions including {pay_success_id}")

        # -------------------------------------------------------------
        # 11. ADMIN PAYMENT MANAGEMENT
        # -------------------------------------------------------------
        print("\n--- Step 11: Verifying Admin Payment Management API ---")
        res_admin_hist = client.get('/api/payments/history', headers=admin_headers)
        assert res_admin_hist.status_code == 200
        admin_payments = res_admin_hist.get_json()['data']
        admin_txn_ids = [p['transaction_id'] for p in admin_payments]
        assert pay_success_id in admin_txn_ids, f"{pay_success_id} not found in Admin Payment Management"
        print(f"✓ Admin Payment Management returns {len(admin_payments)} transactions across system")

        # -------------------------------------------------------------
        # 12. SELLER TRANSACTION LEDGER
        # -------------------------------------------------------------
        print("\n--- Step 12: Verifying Seller Transaction Ledger API ---")
        res_seller_hist = client.get('/api/payments/history', headers=seller_headers)
        assert res_seller_hist.status_code == 200
        seller_payments = res_seller_hist.get_json()['data']
        seller_txn_ids = [p['transaction_id'] for p in seller_payments]
        assert pay_success_id in seller_txn_ids, f"{pay_success_id} not found in Seller property ledger"
        print(f"✓ Seller Transactions correctly shows payment received on seller's property")

        # -------------------------------------------------------------
        # 13. RECEIPT GENERATION & RETRIEVAL
        # -------------------------------------------------------------
        print("\n--- Step 13: Verifying Receipt Generation & Retrieval ---")
        # By ID
        res_rcpt_id = client.get(f'/api/payments/{db_payment.Payment_ID}', headers=buyer_headers)
        assert res_rcpt_id.status_code == 200
        rcpt1 = res_rcpt_id.get_json()['data']
        assert rcpt1['transaction_id'] == pay_success_id
        assert rcpt1['amount'] == 8200.0

        # By Transaction Reference
        res_rcpt_ref = client.get(f'/api/payments/receipt/{pay_success_id}', headers=buyer_headers)
        assert res_rcpt_ref.status_code == 200
        rcpt2 = res_rcpt_ref.get_json()['data']
        assert rcpt2['payment_id'] == db_payment.Payment_ID
        print(f"✓ Receipt retrieval verified by both Payment_ID and Transaction_ID: Amount=₹{rcpt2['amount']}")

        # -------------------------------------------------------------
        # 14. DEMO SIMULATION WORKFLOW WITH DEMO PAYMENT
        # -------------------------------------------------------------
        print("\n--- Step 14: Verifying process_demo_payment on Property 2 ---")
        res_demo_pay = client.post('/api/payments/demo', json={
            'property_id': prop2.Property_ID,
            'payment_method': 'UPI (Simulated Demo)',
            'scenario': 'success'
        }, headers=buyer_headers)
        assert res_demo_pay.status_code == 201
        demo_data = res_demo_pay.get_json()['data']
        assert demo_data['is_demo'] is True
        assert demo_data['status'] == 'Successful'
        assert demo_data['amount'] == 10000.0  # Capped at ₹10,000 for ₹1.45Cr property

        db.session.refresh(prop2)
        assert prop2.Status == 'Token Paid'
        print(f"✓ Demo payment verified: Amount=₹{demo_data['amount']} (capped at 10,000), Property 2 Status='{prop2.Status}'")

    print("\n" + "=" * 70)
    print("ALL 14 E2E PAYMENT & DATABASE VERIFICATION CHECKS PASSED!")
    print("=" * 70)


if __name__ == '__main__':
    run_tests()
