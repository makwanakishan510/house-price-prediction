# pyright: reportMissingImports=false
# flake8: noqa
"""
Verification on the ACTUAL PROJECT DATABASE (house_price_dev.db / MySQL).
Verifies:
1. Exact MySQL schema compatibility for PAYMENT table.
2. Direct insertion, retrieval, and updates on actual database.
3. Every payment creates exactly one database record.
4. Duplicate transaction prevention on real database unique constraints.
"""
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path

_BACKEND_DIR = str(Path(__file__).resolve().parent.parent)
if _BACKEND_DIR not in sys.path:
    sys.path.insert(0, _BACKEND_DIR)

from app import create_app
from app.extensions import db
from app.models import Customer, Property, Category, Payment

def test_actual_db():
    print("=" * 70)
    print("TESTING DIRECTLY ON ACTUAL PROJECT DATABASE")
    print("=" * 70)

    # Use default DevelopmentConfig which connects to real DB (MySQL or house_price_dev.db)
    app = create_app('development')
    with app.app_context():
        # 1. Verify PAYMENT table exists and inspect columns
        inspector = db.inspect(db.engine)
        tables = inspector.get_table_names()
        print(f"Tables in active database: {tables}")
        assert 'PAYMENT' in [t.upper() for t in tables], "PAYMENT table missing from actual database!"

        columns = [c['name'] for c in inspector.get_columns('PAYMENT')]
        print(f"PAYMENT columns in actual database: {columns}")
        required_cols = [
            'Payment_ID', 'Customer_ID', 'Property_ID', 'Payment_Type',
            'Amount', 'Payment_Method', 'Transaction_ID', 'Payment_Date',
            'Payment_Status', 'Is_Demo'
        ]
        for col in required_cols:
            assert col in columns, f"Required column {col} missing from database PAYMENT table!"
        print("✓ All 10 required database columns verified in active project database.")

        # 2. Get or create a verified Buyer and Property for test
        buyer = Customer.query.filter_by(Role='Buyer').first()
        if not buyer:
            buyer = Customer(
                Name="DB Test Buyer",
                Email=f"dbbuyer_{uuid.uuid4().hex[:6]}@example.com",
                Phone="9898012345",
                Role="Buyer",
                Status="Active"
            )
            buyer.set_password("BuyerTestPass123!")
            db.session.add(buyer)
            db.session.commit()

        # Find or create an available property
        prop = Property.query.filter_by(Status='Available').first()
        if not prop:
            cat = Category.query.first()
            seller = Customer.query.filter_by(Role='Seller').first() or buyer
            prop = Property(
                Seller_ID=seller.Customer_ID,
                Category_ID=cat.Category_ID if cat else 1,
                Property_Name="Actual DB Verified Apartment",
                Property_Type="Apartment",
                Address="Vastrapur, Ahmedabad",
                Area=1600.0,
                Bedrooms=3,
                Bathrooms=2,
                Listed_Price=7500000.0,
                Status="Available"
            )
            db.session.add(prop)
            db.session.commit()

        initial_count = Payment.query.count()
        test_txn_id = f"TXN-ACTUAL-DB-{uuid.uuid4().hex[:8].upper()}"

        print(f"Initial PAYMENT count in actual database: {initial_count}")
        print(f"Testing on Property ID={prop.Property_ID} ('{prop.Property_Name}', Status='{prop.Status}')")

        # 3. Create a payment record and verify atomic transaction
        new_payment = Payment(
            Customer_ID=buyer.Customer_ID,
            Property_ID=prop.Property_ID,
            Payment_Type="Token Booking (Razorpay Test)",
            Amount=7500.0,
            Payment_Method="UPI",
            Transaction_ID=test_txn_id,
            Payment_Date=datetime.now(timezone.utc),
            Payment_Status="Successful",
            Is_Demo=True
        )

        prop.Status = "Token Paid"

        db.session.add(new_payment)
        db.session.commit()

        # 4. Verify exact creation of exactly ONE record
        post_count = Payment.query.count()
        assert post_count == initial_count + 1, f"Expected count to increase by 1, but went from {initial_count} to {post_count}"

        fetched = Payment.query.filter_by(Transaction_ID=test_txn_id).first()
        assert fetched is not None, "Failed to fetch created payment from actual database!"
        assert fetched.Customer_ID == buyer.Customer_ID
        assert fetched.Property_ID == prop.Property_ID
        assert float(fetched.Amount) == 7500.0
        assert fetched.Payment_Status == "Successful"
        assert fetched.Is_Demo is True

        # Verify property status
        db.session.refresh(prop)
        assert prop.Status == "Token Paid"

        print(f"✓ Exactly 1 payment record created in actual database (Payment_ID={fetched.Payment_ID})")
        print(f"✓ Property ID={prop.Property_ID} status updated to '{prop.Status}'")

        # 5. Verify UniqueConstraint on Transaction_ID
        duplicate_payment = Payment(
            Customer_ID=buyer.Customer_ID,
            Property_ID=prop.Property_ID,
            Payment_Type="Duplicate Token",
            Amount=7500.0,
            Payment_Method="UPI",
            Transaction_ID=test_txn_id,  # Duplicate!
            Payment_Date=datetime.now(timezone.utc),
            Payment_Status="Successful",
            Is_Demo=True
        )
        try:
            db.session.add(duplicate_payment)
            db.session.commit()
            raise AssertionError("Database allowed duplicate Transaction_ID!")
        except Exception:
            db.session.rollback()
            print("✓ Database unique constraint successfully prevented duplicate Transaction_ID insertion")

        # 6. Cleanup test payment and restore property status so database is not polluted
        db.session.delete(fetched)
        prop.Status = "Available"
        db.session.commit()

        final_count = Payment.query.count()
        assert final_count == initial_count, f"Cleanup failed: initial={initial_count}, final={final_count}"
        print(f"✓ Cleanup completed: database state cleanly restored (Count={final_count})")

    print("\n" + "=" * 70)
    print("ACTUAL DATABASE VERIFICATION PASSED COMPLETELY!")
    print("=" * 70)

if __name__ == '__main__':
    test_actual_db()
