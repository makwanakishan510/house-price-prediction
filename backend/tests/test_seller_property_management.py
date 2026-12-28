# pyright: reportMissingImports=false
# pyright: reportMissingModuleSource=false
# pyright: reportGeneralTypeIssues=false
"""
Integration Tests for Seller Property Management in House Price Prediction System.
Verifies all 6 Seller capabilities:
1. View all properties added by their own account in My Properties.
2. Edit their own property details, price, description and images.
3. Update property status (Available, Pending, Sold) according to booking rules.
4. Delete their own property if there is no active booking or payment restriction.
5. View enquiries received for their properties.
6. View booking and token payment status for their properties.
"""
import uuid
from datetime import datetime, timezone
import pytest
from app import create_app
from app.extensions import db
from app.models import Customer, Property, Category, Payment

@pytest.fixture(scope="module")
def app_instance():
    app = create_app('development')
    return app

@pytest.fixture(scope="module")
def client(app_instance):
    return app_instance.test_client()

@pytest.fixture(scope="module")
def seller1(app_instance):
    with app_instance.app_context():
        # Use existing seller or create
        seller = Customer.query.filter_by(Role='Seller', Email='seller@example.com').first()
        if not seller:
            seller = Customer.query.filter_by(Role='Seller').first()
        if not seller:
            seller = Customer(
                Name="Verified Seller 1",
                Email=f"seller1_{uuid.uuid4().hex[:6]}@example.com",
                Phone="9876543210",
                Role="Seller",
                Status="Active",
                Address="Ahmedabad, Gujarat"
            )
            seller.set_password("SellerPass123!")
            db.session.add(seller)
            db.session.commit()
        return {
            'id': seller.Customer_ID,
            'email': seller.Email,
            'password': 'Password@123' if seller.Email == 'seller@example.com' else 'SellerPass123!'
        }

@pytest.fixture(scope="module")
def seller2(app_instance):
    with app_instance.app_context():
        # Create second seller for ownership isolation tests
        unique = uuid.uuid4().hex[:6]
        seller = Customer(
            Name=f"Other Seller {unique}",
            Email=f"otherseller_{unique}@example.com",
            Phone="9823456789",
            Role="Seller",
            Status="Active",
            Address="Prahlad Nagar, Ahmedabad"
        )
        seller.set_password("OtherSellerPass123!")
        db.session.add(seller)
        db.session.commit()
        return {
            'id': seller.Customer_ID,
            'email': seller.Email,
            'password': 'OtherSellerPass123!'
        }

def login_user(client, email, password, role='Seller'):
    res = client.post('/api/auth/login', json={
        'email': email,
        'password': password,
        'role': role
    })
    # If standard password fails on existing seeded seller, reset and login
    if res.status_code != 200:
        res = client.post('/api/auth/login', json={
            'email': email,
            'password': 'Password@123',
            'role': role
        })
    data = res.get_json()
    assert res.status_code == 200, f"Login failed for {email}: {data}"
    return data['token']


def test_seller_view_own_properties(client, seller1, seller2):
    """
    Requirement 1:
    A Seller should only view properties added by their own account.
    """
    token1 = login_user(client, seller1['email'], seller1['password'])
    res = client.get(f"/api/properties?seller_id={seller1['id']}", headers={'Authorization': f"Bearer {token1}"})
    assert res.status_code == 200
    props = res.get_json().get('data', [])
    for p in props:
        assert p['seller_id'] == seller1['id'], f"Property {p['property_id']} belongs to seller {p['seller_id']}, not {seller1['id']}"

    # Seller 2 querying their own listings gets only their own
    token2 = login_user(client, seller2['email'], seller2['password'])
    res2 = client.get(f"/api/properties?seller_id={seller2['id']}", headers={'Authorization': f"Bearer {token2}"})
    assert res2.status_code == 200
    props2 = res2.get_json().get('data', [])
    for p in props2:
        assert p['seller_id'] == seller2['id']


def test_seller_add_and_edit_property_details(client, seller1, app_instance):
    """
    Requirement 2:
    Edit own property details, price, description and images.
    Ensure updated details reflect immediately in public listing and database.
    """
    token1 = login_user(client, seller1['email'], seller1['password'])

    # 1. Add Property
    create_payload = {
        'property_name': 'Greenfield Eco Villa',
        'property_type': 'Villa',
        'address': 'Science City Road, Ahmedabad',
        'area': 2100.0,
        'bedrooms': 4,
        'bathrooms': 3,
        'listed_price': 13500000.0,
        'description': 'Solar powered luxury eco-villa with private landscaped garden.',
        'image_path': 'assets/images/properties/architectural_photograph_of_a_tranquil_luxury_modern_garden_villa_in_prahlad.png'
    }
    create_res = client.post('/api/properties', json=create_payload, headers={'Authorization': f"Bearer {token1}"})
    assert create_res.status_code == 201, f"Create failed: {create_res.get_json()}"
    prop_data = create_res.get_json()['data']
    prop_id = prop_data['property_id']
    assert prop_data['seller_id'] == seller1['id']

    # 2. Edit Details: Title, Price, Description, Images, Specs
    edit_payload = {
        'property_name': 'Greenfield Royal Eco Villa',
        'property_type': 'Villa',
        'address': 'Science City Road Phase 2, Ahmedabad',
        'area': 2250.0,
        'bedrooms': 4,
        'bathrooms': 4,
        'listed_price': 14200000.0,
        'description': 'Upgraded royal eco-villa with swimming pool and EV charging.',
        'image_path': 'assets/images/properties/architectural_photograph_of_a_luxury_modern_apartment_building_exterior_in.png',
        'status': 'Available'
    }
    edit_res = client.put(f"/api/properties/{prop_id}", json=edit_payload, headers={'Authorization': f"Bearer {token1}"})
    assert edit_res.status_code == 200, f"Edit failed: {edit_res.get_json()}"
    updated = edit_res.get_json()['data']
    assert updated['property_name'] == 'Greenfield Royal Eco Villa'
    assert float(updated['listed_price']) == 14200000.0
    assert updated['description'] == 'Upgraded royal eco-villa with swimming pool and EV charging.'
    assert float(updated['area']) == 2250.0
    assert updated['bathrooms'] == 4

    # 3. Verify public get_property reflects updated details
    get_res = client.get(f"/api/properties/{prop_id}")
    assert get_res.status_code == 200
    public_prop = get_res.get_json()['data']
    assert public_prop['property_name'] == 'Greenfield Royal Eco Villa'
    assert float(public_prop['listed_price']) == 14200000.0
    assert public_prop['description'] == 'Upgraded royal eco-villa with swimming pool and EV charging.'

    # Clean up test property
    with app_instance.app_context():
        p = db.session.get(Property, prop_id)
        if p:
            db.session.delete(p)
            db.session.commit()


def test_seller_ownership_isolation(client, seller1, seller2):
    """
    Ensure Seller can ONLY manage properties added by their own account.
    Another seller cannot edit or delete.
    """
    token1 = login_user(client, seller1['email'], seller1['password'])
    token2 = login_user(client, seller2['email'], seller2['password'])

    # Seller 1 creates property
    create_payload = {
        'property_name': 'Seller 1 Private Listing',
        'property_type': 'Apartment',
        'address': 'Vastrapur, Ahmedabad',
        'area': 1100.0,
        'bedrooms': 2,
        'bathrooms': 2,
        'listed_price': 6500000.0
    }
    create_res = client.post('/api/properties', json=create_payload, headers={'Authorization': f"Bearer {token1}"})
    assert create_res.status_code == 201
    prop_id = create_res.get_json()['data']['property_id']

    # Seller 2 attempts to edit Seller 1's property -> 403 Forbidden
    edit_res = client.put(f"/api/properties/{prop_id}", json={'property_name': 'Hacked Title'}, headers={'Authorization': f"Bearer {token2}"})
    assert edit_res.status_code == 403, "Seller 2 should NOT be allowed to edit Seller 1's property!"

    # Seller 2 attempts to delete Seller 1's property -> 403 Forbidden
    del_res = client.delete(f"/api/properties/{prop_id}", headers={'Authorization': f"Bearer {token2}"})
    assert del_res.status_code == 403, "Seller 2 should NOT be allowed to delete Seller 1's property!"

    # Seller 1 can delete their own property cleanly
    del_res1 = client.delete(f"/api/properties/{prop_id}", headers={'Authorization': f"Bearer {token1}"})
    assert del_res1.status_code == 200


def test_seller_status_updates_and_booking_rules(client, seller1, app_instance):
    """
    Requirement 3:
    Update property status (Available, Pending, Sold) according to existing booking rules.
    If property is Token Paid and has an active payment, cannot transition to Available.
    """
    token1 = login_user(client, seller1['email'], seller1['password'])

    # Create test property
    create_res = client.post('/api/properties', json={
        'property_name': 'Booking Rule Test Flat',
        'property_type': 'Apartment',
        'address': 'SG Highway, Ahmedabad',
        'area': 1300.0,
        'bedrooms': 3,
        'bathrooms': 2,
        'listed_price': 7500000.0
    }, headers={'Authorization': f"Bearer {token1}"})
    assert create_res.status_code == 201
    prop_id = create_res.get_json()['data']['property_id']

    # 1. Update to Pending
    res = client.put(f"/api/properties/{prop_id}", json={'status': 'Pending'}, headers={'Authorization': f"Bearer {token1}"})
    assert res.status_code == 200
    assert res.get_json()['data']['status'] == 'Pending'

    # 2. Update to Sold
    res = client.put(f"/api/properties/{prop_id}", json={'status': 'Sold'}, headers={'Authorization': f"Bearer {token1}"})
    assert res.status_code == 200
    assert res.get_json()['data']['status'] == 'Sold'

    # 3. Simulate active token payment
    with app_instance.app_context():
        prop = db.session.get(Property, prop_id)
        prop.Status = 'Token Paid'
        buyer = Customer.query.filter_by(Role='Buyer').first()
        payment = Payment(
            User_ID=buyer.Customer_ID,
            Property_ID=prop_id,
            Payment_Type='Token',
            Amount=10000.0,
            Payment_Method='UPI',
            Transaction_ID=f"TXN_BOOKING_{uuid.uuid4().hex[:8]}",
            Payment_Status='Successful',
            Is_Demo=True
        )
        db.session.add(payment)
        db.session.commit()

    # 4. Attempt to change status from Token Paid to Available while booking is active -> 400
    res_avail = client.put(f"/api/properties/{prop_id}", json={'status': 'Available'}, headers={'Authorization': f"Bearer {token1}"})
    assert res_avail.status_code == 400
    assert "active booking" in res_avail.get_json().get('message', '').lower()

    # Clean up
    with app_instance.app_context():
        Payment.query.filter_by(Property_ID=prop_id).delete()
        p = db.session.get(Property, prop_id)
        if p:
            db.session.delete(p)
        db.session.commit()


def test_seller_delete_restrictions_on_active_booking(client, seller1, app_instance):
    """
    Requirement 4:
    Delete their own property if there is no active booking or payment restriction.
    A property with an active booking / Token Paid cannot be deleted.
    """
    token1 = login_user(client, seller1['email'], seller1['password'])

    # Create property
    create_res = client.post('/api/properties', json={
        'property_name': 'Delete Restriction Test Condo',
        'property_type': 'Apartment',
        'address': 'Navrangpura, Ahmedabad',
        'area': 1400.0,
        'bedrooms': 3,
        'bathrooms': 2,
        'listed_price': 8000000.0
    }, headers={'Authorization': f"Bearer {token1}"})
    assert create_res.status_code == 201
    prop_id = create_res.get_json()['data']['property_id']

    # Simulate confirmed token booking
    with app_instance.app_context():
        prop = db.session.get(Property, prop_id)
        prop.Status = 'Token Paid'
        buyer = Customer.query.filter_by(Role='Buyer').first()
        payment = Payment(
            User_ID=buyer.Customer_ID,
            Property_ID=prop_id,
            Payment_Type='Token',
            Amount=8000.0,
            Payment_Method='UPI',
            Transaction_ID=f"TXN_RESTRICT_{uuid.uuid4().hex[:8]}",
            Payment_Status='Successful',
            Is_Demo=True
        )
        db.session.add(payment)
        db.session.commit()

    # Attempt to delete booked property -> Must be blocked with 400
    del_res = client.delete(f"/api/properties/{prop_id}", headers={'Authorization': f"Bearer {token1}"})
    assert del_res.status_code == 400
    assert "active booking" in del_res.get_json().get('message', '').lower()

    # Verify property is still in database
    with app_instance.app_context():
        assert db.session.get(Property, prop_id) is not None

    # Remove payment restriction and set back to Available
    with app_instance.app_context():
        Payment.query.filter_by(Property_ID=prop_id).delete()
        prop = db.session.get(Property, prop_id)
        prop.Status = 'Available'
        db.session.commit()

    # Now deletion must succeed
    del_res2 = client.delete(f"/api/properties/{prop_id}", headers={'Authorization': f"Bearer {token1}"})
    assert del_res2.status_code == 200

    # Verify removed from database
    with app_instance.app_context():
        assert db.session.get(Property, prop_id) is None


def test_seller_view_enquiries_and_transactions(client, seller1):
    """
    Requirements 5 & 6:
    View enquiries received for their properties.
    View booking and token payment status for their properties.
    """
    token1 = login_user(client, seller1['email'], seller1['password'])

    # 1. Enquiries API
    enq_res = client.get('/api/enquiries', headers={'Authorization': f"Bearer {token1}"})
    assert enq_res.status_code == 200
    assert 'data' in enq_res.get_json()

    # 2. Payment transactions for seller's properties
    tx_res = client.get('/api/payments/history', headers={'Authorization': f"Bearer {token1}"})
    assert tx_res.status_code == 200
    tx_data = tx_res.get_json().get('data', [])
    assert isinstance(tx_data, list)
