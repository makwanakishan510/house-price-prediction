import os
import sys

# Ensure backend directory is in sys.path
backend_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

from app import create_app
from app.extensions import db
from app.models import Property, Customer, Category

def run_e2e_property_workflow():
    print("=== Starting E2E Dynamic Property Listing Verification ===")
    app = create_app('testing')
    
    with app.app_context():
        # Ensure tables exist
        db.create_all()
        
        # Ensure a Seller customer exists
        seller = Customer.query.filter_by(Role='Seller').first()
        if not seller:
            seller = Customer(
                Name="Test Seller Aarav",
                Email="testseller@example.com",
                Role="Seller",
                Status="Active",
                Phone="+91 9898012345",
                Address="Ahmedabad"
            )
            seller.set_password("SellerPass2026")
            db.session.add(seller)
            db.session.commit()
            print(f"Created Test Seller: ID={seller.Customer_ID}")
        else:
            print(f"Using Existing Seller: ID={seller.Customer_ID}, Name={seller.Name}")

        # Ensure a Category exists
        category = Category.query.first()
        if not category:
            category = Category(
                Category_ID=1,
                Category_Name="Residential Apartment",
                Description="Apartments",
                Status="Active"
            )
            db.session.add(category)
            db.session.commit()
            print("Created Category 1")

        client = app.test_client()

        # Step 1: Add new property via POST /api/properties as seller
        print("\n--- Step 1: Submitting New Property via Add Property Form API ---")
        new_prop_payload = {
            'seller_id': seller.Customer_ID,
            'category_id': category.Category_ID,
            'property_name': 'E2E Luxury Lakeview Villa',
            'property_type': 'Villa',
            'address': 'Sindhu Bhavan Road, Ahmedabad',
            'area': 3200,
            'bedrooms': 4,
            'bathrooms': 4,
            'listed_price': 22500000,
            'description': 'Stunning 4BHK luxury villa with personal lap pool and home automation.',
            'image_path': 'assets/images/properties/architectural_photograph_of_a_tranquil_luxury_modern_garden_villa_in_prahlad.png'
        }

        # Use X-Demo-Role or Authorization Bearer header
        headers = {'X-Demo-Role': 'Seller'}
        resp = client.post('/api/properties', json=new_prop_payload, headers=headers)
        print(f"POST /api/properties Status: {resp.status_code}")
        data = resp.get_json()
        assert resp.status_code == 201, f"Expected 201 Created, got {resp.status_code}: {data}"
        assert data.get('success') is True, "Expected success: True"
        created = data.get('data')
        new_id = created.get('property_id')
        print(f"Property successfully created in database with ID: {new_id}")
        assert new_id is not None, "Missing property_id"

        # Step 2: Verify in Database table PROPERTY
        print("\n--- Step 2: Verifying Direct Database Storage in PROPERTY Table ---")
        db_prop = db.session.get(Property, new_id)
        assert db_prop is not None, f"Property ID {new_id} not found in PROPERTY table!"
        assert db_prop.Property_Name == 'E2E Luxury Lakeview Villa'
        assert float(db_prop.Listed_Price) == 22500000.0
        assert db_prop.Seller_ID == seller.Customer_ID
        assert db_prop.Status == 'Available'
        print(f"Database Check Passed: Table='PROPERTY', ID={db_prop.Property_ID}, Name='{db_prop.Property_Name}', Status='{db_prop.Status}'")

        # Step 3: Verify Property Appears in GET /api/properties (Home & Properties listing API)
        print("\n--- Step 3: Verifying Property in GET /api/properties (Home Page & Properties Page) ---")
        resp_list = client.get('/api/properties')
        assert resp_list.status_code == 200
        list_data = resp_list.get_json()
        all_props = list_data.get('data', [])
        found_in_list = any(p.get('property_id') == new_id for p in all_props)
        assert found_in_list, f"New property {new_id} did not appear in GET /api/properties list!"
        print(f"List API Verification Passed: Total properties returned = {len(all_props)}; New property {new_id} is present.")

        # Step 4: Verify Property Details API (GET /api/properties/<id>)
        print(f"\n--- Step 4: Verifying Property Details for ID {new_id} ---")
        resp_detail = client.get(f'/api/properties/{new_id}')
        assert resp_detail.status_code == 200
        detail_data = resp_detail.get_json().get('data', {})
        assert detail_data.get('property_name') == 'E2E Luxury Lakeview Villa'
        assert detail_data.get('bedrooms') == 4
        assert detail_data.get('bathrooms') == 4
        assert detail_data.get('is_available') is True
        assert detail_data.get('is_token_paid') is False
        assert 'ai_estimate' in detail_data or 'Listed_Price' in detail_data
        print(f"Details API Passed: Name='{detail_data.get('property_name')}', Price={detail_data.get('listed_price')}, Seller='{detail_data.get('seller_name')}'")

        # Step 5: Edit / Update Property (PUT /api/properties/<id>)
        print(f"\n--- Step 5: Updating Property via PUT /api/properties/{new_id} ---")
        update_payload = {
            'property_name': 'E2E Luxury Lakeview Villa (Renovated)',
            'listed_price': 24000000,
            'status': 'Available'
        }
        resp_update = client.put(f'/api/properties/{new_id}', json=update_payload, headers=headers)
        assert resp_update.status_code == 200, f"Update failed: {resp_update.get_json()}"
        print("Update API responded 200 OK.")

        # Verify DB after update
        db.session.expire_all()
        db_updated = db.session.get(Property, new_id)
        assert db_updated.Property_Name == 'E2E Luxury Lakeview Villa (Renovated)'
        assert float(db_updated.Listed_Price) == 24000000.0
        print(f"Database Updated Verified: Name='{db_updated.Property_Name}', Listed_Price={db_updated.Listed_Price}")

        # Step 6: Delete Property (DELETE /api/properties/<id>)
        print(f"\n--- Step 6: Deleting Property via DELETE /api/properties/{new_id} ---")
        resp_del = client.delete(f'/api/properties/{new_id}', headers=headers)
        assert resp_del.status_code == 200, f"Delete failed: {resp_del.get_json()}"
        print("Delete API responded 200 OK.")

        # Verify DB after deletion
        db.session.expire_all()
        db_deleted = db.session.get(Property, new_id)
        assert db_deleted is None, "Property should be deleted from database PROPERTY table!"
        print("Database Deletion Verified: Property successfully removed from database.")

        # Step 7: Verify 404 after deletion
        resp_404 = client.get(f'/api/properties/{new_id}')
        assert resp_404.status_code == 404
        print("404 Verification Passed: Deleted property can no longer be accessed.")

        print("\n=== All E2E Dynamic Property Listing Verification Steps PASSED! ===")

if __name__ == '__main__':
    run_e2e_property_workflow()
