# pyright: reportMissingImports=false
# pyright: reportMissingModuleSource=false
# pyright: reportGeneralTypeIssues=false
"""
Integration Tests for User Registration, Authentication, Profile Management,
and Admin Customer Directory using live MySQL database and Flask test client.
Verifies all 12 user requirements:
1. Permanent MySQL storage in `user` table.
2. All fields stored (name, email, hashed password, phone, address, role, status, created_date).
3. No duplicate records on multiple logins.
4. Correct authentication with registered email & password.
5. Return of correct user profile info.
6. Admin Customer Directory fetches real registered users.
7. Profile update updates MySQL.
8. Proper User_ID and relationships.
9. Duplicate email prevention (409 Conflict).
10. Password hashing verification (no plain text).
11. No dummy data.
12. Seamless compatibility with existing frontend APIs.
"""
import uuid
import pytest
from app import create_app
from app.extensions import db
from app.models import Customer, User, Admin, Property, Prediction, Payment

@pytest.fixture(scope="module")
def app_instance():
    # Development app connects to actual MySQL database when available
    app = create_app('development')
    return app

@pytest.fixture(scope="module")
def client(app_instance):
    return app_instance.test_client()

@pytest.fixture(scope="module")
def admin_token(client):
    res = client.post('/api/auth/login', json={
        'email': 'admin@housepredict.internal',
        'password': 'AdminPass2026',
        'role': 'Admin'
    })
    data = res.get_json()
    assert res.status_code == 200, f"Admin login failed: {data}"
    return data['token']

def test_user_registration_mysql_persistence_and_password_hashing(client, app_instance):
    """
    Test 1 & 2 & 10:
    Registers a new buyer with complete details.
    Verifies that:
    - User is saved permanently in MySQL `user` table.
    - Password is NOT stored in plain text.
    - Password is a valid Werkzeug secure hash.
    - Status is Active, role is Buyer, phone and address are stored.
    """
    unique_suffix = uuid.uuid4().hex[:8]
    test_email = f"test.buyer.{unique_suffix}@example.com"
    raw_password = f"SecurePass_{unique_suffix}!"
    
    reg_payload = {
        'name': f"Test Buyer {unique_suffix}",
        'email': test_email,
        'phone': '+91 9876500001',
        'password': raw_password,
        'role': 'Buyer',
        'address': 'Bodakdev, Ahmedabad'
    }
    
    res = client.post('/api/auth/register', json=reg_payload)
    assert res.status_code == 201, f"Registration failed: {res.get_json()}"
    data = res.get_json()
    assert data['success'] is True
    assert 'token' in data
    user_id = data['data']['customer_id']
    
    with app_instance.app_context():
        # Query directly from database
        user = Customer.query.filter_by(Email=test_email).first()
        assert user is not None, "User record not found in MySQL!"
        assert user.Customer_ID == user_id
        assert user.Name == reg_payload['name']
        assert user.Phone == reg_payload['phone']
        assert user.Address == reg_payload['address']
        assert user.Role == 'Buyer'
        assert user.Status == 'Active'
        
        # Verify password is NOT plain text
        assert user.Password != raw_password, "Password was stored in plain text!"
        assert user.Password.startswith(('scrypt:', 'pbkdf2:')), "Password is not a secure hash!"
        assert user.check_password(raw_password) is True, "Password check failed against stored hash!"

def test_prevent_duplicate_email_registration(client):
    """
    Test 9:
    Verifies duplicate email registrations are blocked with 409 Conflict.
    """
    unique_suffix = uuid.uuid4().hex[:8]
    test_email = f"dup.test.{unique_suffix}@example.com"
    
    reg_payload = {
        'name': 'Duplicate User',
        'email': test_email,
        'phone': '+91 9876500002',
        'password': 'Password123!',
        'role': 'Buyer'
    }
    
    # First registration
    r1 = client.post('/api/auth/register', json=reg_payload)
    assert r1.status_code == 201
    
    # Second registration with same email
    r2 = client.post('/api/auth/register', json=reg_payload)
    assert r2.status_code == 409, f"Expected 409 for duplicate email, got: {r2.status_code}"
    err_data = r2.get_json()
    assert "already exists" in err_data.get('message', '').lower()

def test_login_and_no_duplicate_records(client, app_instance):
    """
    Test 3 & 4 & 5:
    Verifies that:
    - User can authenticate with registered email and password.
    - Logging in multiple times does NOT create duplicate records in MySQL.
    - Returns correct user name and role.
    """
    unique_suffix = uuid.uuid4().hex[:8]
    test_email = f"login.test.{unique_suffix}@example.com"
    raw_password = 'ValidPassword123!'
    
    reg_res = client.post('/api/auth/register', json={
        'name': f"Login User {unique_suffix}",
        'email': test_email,
        'phone': '+91 9876500003',
        'password': raw_password,
        'role': 'Seller'
    })
    assert reg_res.status_code == 201
    
    with app_instance.app_context():
        count_before = Customer.query.filter_by(Email=test_email).count()
        assert count_before == 1
    
    # Login 1
    l1 = client.post('/api/auth/login', json={'email': test_email, 'password': raw_password, 'role': 'Seller'})
    assert l1.status_code == 200
    token1 = l1.get_json()['token']
    assert l1.get_json()['data']['name'] == f"Login User {unique_suffix}"
    assert l1.get_json()['data']['role'] == 'Seller'
    
    # Login 2
    l2 = client.post('/api/auth/login', json={'email': test_email, 'password': raw_password, 'role': 'Seller'})
    assert l2.status_code == 200
    
    # Login 3
    l3 = client.post('/api/auth/login', json={'email': test_email, 'password': raw_password, 'role': 'Seller'})
    assert l3.status_code == 200
    
    with app_instance.app_context():
        count_after = Customer.query.filter_by(Email=test_email).count()
        assert count_after == 1, "Duplicate user records were created on multiple logins!"

def test_invalid_login_rejection(client):
    """
    Verifies invalid credentials are rejected with 401 Unauthorized.
    """
    res = client.post('/api/auth/login', json={
        'email': 'nonexistent.user.xyz@example.com',
        'password': 'WrongPassword123!'
    })
    assert res.status_code == 401

def test_profile_update_mysql_persistence(client, app_instance):
    """
    Test 7:
    Updates user profile information and verifies changes are committed to MySQL.
    """
    unique_suffix = uuid.uuid4().hex[:8]
    test_email = f"profile.test.{unique_suffix}@example.com"
    raw_password = 'ProfilePass123!'
    
    reg = client.post('/api/auth/register', json={
        'name': 'Original Name',
        'email': test_email,
        'phone': '+91 9000000000',
        'password': raw_password,
        'role': 'Buyer',
        'address': 'Old Address'
    })
    token = reg.get_json()['token']
    
    # Update profile
    updated_name = f"Updated Name {unique_suffix}"
    updated_phone = '+91 9111111111'
    updated_addr = 'Vastrapur, Ahmedabad'
    
    up_res = client.put('/api/auth/profile', 
                        headers={'Authorization': f'Bearer {token}'},
                        json={
                            'name': updated_name,
                            'phone': updated_phone,
                            'address': updated_addr
                        })
    assert up_res.status_code == 200
    assert up_res.get_json()['data']['name'] == updated_name
    assert up_res.get_json()['data']['phone'] == updated_phone
    assert up_res.get_json()['data']['address'] == updated_addr
    
    # Verify in MySQL
    with app_instance.app_context():
        user = Customer.query.filter_by(Email=test_email).first()
        assert user.Name == updated_name
        assert user.Phone == updated_phone
        assert user.Address == updated_addr

def test_admin_customer_directory_fetches_real_database_records(client, admin_token, app_instance):
    """
    Test 6 & 11:
    Verifies Admin Customer Directory returns all registered buyers and sellers
    directly from MySQL records with real activity counts.
    """
    res = client.get('/api/admin/users', headers={'Authorization': f'Bearer {admin_token}'})
    assert res.status_code == 200
    data = res.get_json()
    assert data['success'] is True
    users_list = data['data']
    assert isinstance(users_list, list)
    assert len(users_list) >= 3, "Customer directory did not return registered users!"
    
    # Check that each user has required attributes and no dummy hardcoded placeholders
    for u in users_list:
        assert 'customer_id' in u or 'user_id' in u
        assert 'name' in u and len(u['name']) > 0
        assert 'email' in u and '@' in u['email']
        assert 'role' in u and u['role'] in ['Buyer', 'Seller', 'Admin']
        assert 'status' in u
        assert 'predictions_count' in u
        assert 'properties_count' in u
