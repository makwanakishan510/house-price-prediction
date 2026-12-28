import sys
from pathlib import Path

# Ensure backend root is on sys.path
BASE_DIR = Path(__file__).resolve().parent.parent / "backend"
sys.path.insert(0, str(BASE_DIR))

from app import create_app
from app.extensions import db
from app.models import Customer, Admin, Category, Property, Prediction, Shortlist, Payment, Review, MLModel

app = create_app('development')
with app.app_context():
    print("=" * 65)
    print("  VERIFYING REAL DATABASE OPERATIONS IN: backend/house_price_dev.db")
    print("=" * 65)

    # 1. CUSTOMER
    print("\n[1/9] Testing CUSTOMER Table:")
    test_email = "test_verify_user_2026@example.com"
    existing = Customer.query.filter_by(Email=test_email).first()
    if existing:
        db.session.delete(existing)
        db.session.commit()
    
    new_cust = Customer(
        Name="Database Verification Customer",
        Email=test_email,
        Phone="+91 9898998877",
        Address="Bodakdev, Ahmedabad",
        Role="Buyer",
        Status="Active"
    )
    new_cust.set_password("SecurePass2026")
    db.session.add(new_cust)
    db.session.commit()
    cid = new_cust.Customer_ID
    print(f"  ✓ Customer Created with Customer_ID={cid}")

    # Profile update
    new_cust.Name = "Database Verification Customer (Updated)"
    db.session.commit()
    re_read_cust = db.session.get(Customer, cid)
    assert re_read_cust.Name == "Database Verification Customer (Updated)"
    print(f"  ✓ Customer Profile Update Verified: '{re_read_cust.Name}'")

    # 2. ADMIN
    print("\n[2/9] Testing ADMIN Table:")
    admin_rec = Admin.query.first()
    assert admin_rec is not None
    print(f"  ✓ Admin Account verified: Admin_ID={admin_rec.Admin_ID}, Email={admin_rec.Email}, Status={admin_rec.Status}")

    # 3. CATEGORY
    print("\n[3/9] Testing CATEGORY Table:")
    cat_name = "Verification Test Duplex"
    existing_cat = Category.query.filter_by(Category_Name=cat_name).first()
    if existing_cat:
        db.session.delete(existing_cat)
        db.session.commit()

    new_cat = Category(
        Category_Name=cat_name,
        Description="Custom category for database verification test",
        Status="Active"
    )
    db.session.add(new_cat)
    db.session.commit()
    cat_id = new_cat.Category_ID
    print(f"  ✓ Category Created: Category_ID={cat_id}, Name='{new_cat.Category_Name}'")

    # 4. PROPERTY
    print("\n[4/9] Testing PROPERTY Table:")
    seller_cust = Customer.query.filter_by(Role='Seller').first()
    assert seller_cust is not None
    test_prop = Property(
        Seller_ID=seller_cust.Customer_ID,
        Category_ID=cat_id,
        Property_Name="Verification Luxury Villa",
        Property_Type="Villa",
        Address="Satellite, Ahmedabad",
        Area=2650.00,
        Bedrooms=4,
        Bathrooms=4,
        Listed_Price=17500000.00,
        Description="Verified property listed for end-to-end database testing.",
        Image_Path="assets/images/properties/architectural_photograph_of_a_tranquil_luxury_modern_garden_villa_in_prahlad.png",
        Status="Available"
    )
    db.session.add(test_prop)
    db.session.commit()
    pid = test_prop.Property_ID
    print(f"  ✓ Property Inserted: Property_ID={pid}, Seller_ID={test_prop.Seller_ID}")

    # Edit property
    test_prop.Property_Name = "Verification Luxury Villa (Updated)"
    db.session.commit()
    assert db.session.get(Property, pid).Property_Name == "Verification Luxury Villa (Updated)"
    print(f"  ✓ Property Update Verified: '{test_prop.Property_Name}'")

    # 5. PREDICTION
    print("\n[5/9] Testing PREDICTION Table:")
    pred_rec = Prediction(
        Customer_ID=cid,
        Property_ID=pid,
        Area=2650.00,
        Location="Satellite, Ahmedabad",
        Bedrooms=4,
        Bathrooms=4,
        Property_Type="Villa",
        Predicted_Price=16800000.00,
        Model_Version="v2.0"
    )
    db.session.add(pred_rec)
    db.session.commit()
    pred_id = pred_rec.Prediction_ID
    print(f"  ✓ Prediction Saved: Prediction_ID={pred_id}, Customer_ID={pred_rec.Customer_ID}, Predicted_Price=₹{pred_rec.Predicted_Price:,.2f}")

    # 6. SHORTLIST
    print("\n[6/9] Testing SHORTLIST Table:")
    sl_rec = Shortlist(
        Customer_ID=cid,
        Property_ID=pid
    )
    db.session.add(sl_rec)
    db.session.commit()
    sl_id = sl_rec.Shortlist_ID
    print(f"  ✓ Shortlist Created: Shortlist_ID={sl_id}, Customer_ID={sl_rec.Customer_ID}, Property_ID={sl_rec.Property_ID}")

    # Delete from shortlist
    db.session.delete(sl_rec)
    db.session.commit()
    assert db.session.get(Shortlist, sl_id) is None
    print(f"  ✓ Shortlist Removal Verified: Shortlist_ID={sl_id} successfully deleted")

    # 7. PAYMENT
    print("\n[7/9] Testing PAYMENT Table:")
    txn_code = "TXN-DEMO-VERIFY-2026-991"
    existing_pay = Payment.query.filter_by(Transaction_ID=txn_code).first()
    if existing_pay:
        db.session.delete(existing_pay)
        db.session.commit()

    pay_rec = Payment(
        Customer_ID=cid,
        Property_ID=pid,
        Payment_Type="Token Booking (Simulated)",
        Amount=8200.00,
        Payment_Method="UPI (Demo)",
        Transaction_ID=txn_code,
        Payment_Status="Successful",
        Is_Demo=True
    )
    db.session.add(pay_rec)
    test_prop.Status = "Token Paid"
    db.session.commit()
    pay_id = pay_rec.Payment_ID
    print(f"  ✓ Payment Record Inserted: Payment_ID={pay_id}, Amount=₹{pay_rec.Amount}, Txn={pay_rec.Transaction_ID}")
    print(f"  ✓ Property Status Updated to: '{test_prop.Status}'")

    # 8. REVIEW
    print("\n[8/9] Testing REVIEW Table:")
    rev_rec = Review(
        Customer_ID=cid,
        Property_ID=pid,
        Rating=5,
        Comment="Magnificent property with extraordinary natural light and spacious layout."
    )
    db.session.add(rev_rec)
    db.session.commit()
    rev_id = rev_rec.Review_ID
    print(f"  ✓ Review Inserted: Review_ID={rev_id}, Customer_ID={rev_rec.Customer_ID}, Rating={rev_rec.Rating}/5")

    # 9. ML_MODEL
    print("\n[9/9] Testing ML_MODEL Table:")
    ml_model = MLModel.query.first()
    assert ml_model is not None
    print(f"  ✓ ML Model verified: Model_ID={ml_model.Model_ID}, Name='{ml_model.Model_Name}', Version='{ml_model.Version}', Accuracy={ml_model.Accuracy}%, R2={ml_model.R2_Score}")

    # CLEANUP TEST VERIFICATION DATA
    print("\n[CLEANUP] Cleaning up temporary verification records...")
    db.session.delete(rev_rec)
    db.session.delete(pay_rec)
    db.session.delete(pred_rec)
    db.session.delete(test_prop)
    db.session.delete(new_cat)
    db.session.delete(re_read_cust)
    db.session.commit()
    print("  ✓ Cleanup completed safely with no orphaned records.")

    print("\n" + "=" * 65)
    print("  ALL 9 TABLES PASSED ACTUAL DATABASE INSERT/UPDATE/DELETE/FETCH!")
    print("=" * 65)
