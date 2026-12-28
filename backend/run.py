import os
import sys
from pathlib import Path

# Add backend directory to sys.path
BASE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE_DIR))

from app import create_app
from app.extensions import db
from app.models import Customer, Admin, Category, Property, MLModel

app = create_app(os.environ.get('FLASK_ENV', 'development'))

def init_db_if_needed():
    """Ensure database tables and initial seed data exist."""
    with app.app_context():
        try:
            db.create_all()
            
            # Seed default admin if missing
            if not Admin.query.first():
                admin = Admin(
                    Name="System Administrator",
                    Email="admin@housepredict.internal",
                    Status="Active"
                )
                admin.set_password("AdminPass2026")
                db.session.add(admin)

            # Seed demo buyer if missing
            if not Customer.query.filter_by(Email="buyer@example.com").first():
                buyer = Customer(
                    Name="Rahul Patel",
                    Email="buyer@example.com",
                    Phone="+91 9876543210",
                    Address="Bodakdev, Ahmedabad",
                    Role="Buyer",
                    Status="Active"
                )
                buyer.set_password("BuyerPass2026")
                db.session.add(buyer)

            # Seed demo seller if missing
            if not Customer.query.filter_by(Email="seller@example.com").first():
                seller = Customer(
                    Name="Aarav Patel",
                    Email="seller@example.com",
                    Phone="+91 9898012345",
                    Address="Satellite, Ahmedabad",
                    Role="Seller",
                    Status="Active"
                )
                seller.set_password("SellerPass2026")
                db.session.add(seller)

            # Seed categories if missing
            if not Category.query.first():
                cats = [
                    Category(Category_Name="Residential Apartment", Description="Modern multi-family apartments"),
                    Category(Category_Name="Luxury Villa", Description="Private garden villas"),
                    Category(Category_Name="Penthouse", Description="Top-floor sky residences"),
                    Category(Category_Name="Premium Independent House", Description="Standalone gated houses"),
                    Category(Category_Name="Commercial Office Space", Description="Corporate business spaces")
                ]
                db.session.add_all(cats)
                db.session.commit()

            # Seed sample properties if missing
            if not Property.query.first():
                seller = Customer.query.filter_by(Role="Seller").first()
                cat = Category.query.first()
                if seller and cat:
                    props = [
                        Property(
                            Seller_ID=seller.Customer_ID,
                            Category_ID=cat.Category_ID,
                            Property_Name="Skyline Premium Residence",
                            Property_Type="Apartment",
                            Address="Bodakdev, Ahmedabad",
                            Area=1450.00,
                            Bedrooms=3,
                            Bathrooms=2,
                            Listed_Price=8200000.00,
                            Description="Skyline Premium Residence is a modern 3BHK apartment in Bodakdev, Ahmedabad.",
                            Image_Path="assets/images/properties/architectural_photograph_of_a_luxury_modern_apartment_building_exterior_in.png",
                            Status="Available"
                        ),
                        Property(
                            Seller_ID=seller.Customer_ID,
                            Category_ID=cat.Category_ID,
                            Property_Name="Tranquil Garden Villa",
                            Property_Type="Villa",
                            Address="Prahlad Nagar, Ahmedabad",
                            Area=2800.00,
                            Bedrooms=4,
                            Bathrooms=4,
                            Listed_Price=18500000.00,
                            Description="Tranquil Garden Villa offers unmatched luxury living nestled in lush greenery.",
                            Image_Path="assets/images/properties/architectural_photograph_of_a_tranquil_luxury_modern_garden_villa_in_prahlad.png",
                            Status="Available"
                        ),
                        Property(
                            Seller_ID=seller.Customer_ID,
                            Category_ID=cat.Category_ID,
                            Property_Name="The Crown Sky Penthouse",
                            Property_Type="Penthouse",
                            Address="SG Highway, Ahmedabad",
                            Area=3500.00,
                            Bedrooms=4,
                            Bathrooms=5,
                            Listed_Price=27500000.00,
                            Description="Panoramic city skyline vistas with exclusive private elevator access.",
                            Image_Path="assets/images/properties/architectural_photography_of_a_luxury_penthouse_rooftop_terrace_apartment_with.png",
                            Status="Available"
                        )
                    ]
                    db.session.add_all(props)

            # Seed active ML Model record if missing
            if not MLModel.query.first():
                ml_model = MLModel(
                    Model_Name="Random Forest Regressor",
                    Version="v2.0",
                    Accuracy=91.80,
                    R2_Score=0.9180,
                    RMSE=385000.00,
                    Artifact_Path="ml/artifacts/rf_model_v2.joblib",
                    Status="Active"
                )
                db.session.add(ml_model)

            db.session.commit()
            print("[INFO] Database initialization checked and ready (9 documented tables).")
        except Exception as e:
            db.session.rollback()
            print(f"[WARN] Database automatic setup deferred or error: {e}")

if __name__ == '__main__':
    init_db_if_needed()
    port = int(os.environ.get('PORT', 5000))
    print(f"\n=======================================================")
    print(f"  HOUSEPREDICT 2.0 Backend Server")
    print(f"  Running on: http://127.0.0.1:{port}")
    print(f"  API Health: http://127.0.0.1:{port}/api/health")
    print(f"=======================================================\n")
    app.run(host='0.0.0.0', port=port, debug=True)
