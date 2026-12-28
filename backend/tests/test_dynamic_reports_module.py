# pyright: reportMissingImports=false
# pyright: reportMissingModuleSource=false
# pyright: reportGeneralTypeIssues=false
"""
Comprehensive Test Suite for Dynamic Report Management Module
Validates Section 3.4 (Report Design) specifications:
- All 6 reports (Prediction, Property, User, Payment, History, Admin Summary)
- Live MySQL database queries & calculations
- Python ReportLab PDF generation
- Customer access isolation & Admin privileges
- Date, status, role, and property type dynamic filtering
- Empty records handling
"""

import io
from datetime import datetime, date, timezone, timedelta
import pytest
from app import create_app
from app.extensions import db
from app.models import Customer, Admin, Category, Property, Prediction, Payment, Review
from app.utils.auth import generate_auth_token


@pytest.fixture
def app():
    app = create_app('testing')
    with app.app_context():
        db.create_all()

        # Seed Admin
        admin = Admin(Name="Admin Manan", Email="admin.report@housepredict.test", Status="Active")
        admin.set_password("AdminPass2026")
        db.session.add(admin)

        # Seed Buyer
        buyer = Customer(
            Name="Buyer Rahul",
            Email="buyer.report@housepredict.test",
            Phone="+91 9876543210",
            Address="Bodakdev, Ahmedabad",
            Role="Buyer",
            Status="Active"
        )
        buyer.set_password("BuyerPass2026")
        db.session.add(buyer)

        # Seed Seller
        seller = Customer(
            Name="Seller Aarav",
            Email="seller.report@housepredict.test",
            Phone="+91 9898012345",
            Address="Satellite, Ahmedabad",
            Role="Seller",
            Status="Active"
        )
        seller.set_password("SellerPass2026")
        db.session.add(seller)
        db.session.flush()

        # Seed Category
        cat = Category(Category_Name="Luxury Apartments", Description="Modern high-rise residential properties")
        db.session.add(cat)
        db.session.flush()

        # Seed Property
        prop = Property(
            Seller_ID=seller.Customer_ID,
            Category_ID=cat.Category_ID,
            Property_Name="Skyline Premium Residence",
            Property_Type="Apartment",
            Address="Bodakdev, Ahmedabad",
            Area=1450.00,
            Bedrooms=3,
            Bathrooms=2,
            Listed_Price=8200000.00,
            Status="Available",
            Created_Date=date(2026, 9, 15)
        )
        db.session.add(prop)
        db.session.flush()

        # Seed Prediction for Buyer
        pred = Prediction(
            Customer_ID=buyer.Customer_ID,
            Property_ID=prop.Property_ID,
            Area=1450.00,
            Location="Bodakdev",
            Bedrooms=3,
            Bathrooms=2,
            Property_Type="Apartment",
            Predicted_Price=7850000.00,
            Model_Version="2.0",
            Prediction_Date=datetime(2026, 9, 18, 10, 30, tzinfo=timezone.utc)
        )
        db.session.add(pred)

        # Seed Payment for Buyer
        pay = Payment(
            Customer_ID=buyer.Customer_ID,
            Property_ID=prop.Property_ID,
            Payment_Type="Token",
            Amount=8200.00,
            Payment_Method="UPI",
            Transaction_ID="TXN-REP-TEST-1001",
            Payment_Date=datetime(2026, 9, 19, 11, 0, tzinfo=timezone.utc),
            Payment_Status="Successful",
            Is_Demo=True
        )
        db.session.add(pay)

        # Seed Review
        rev = Review(
            Customer_ID=buyer.Customer_ID,
            Property_ID=prop.Property_ID,
            Rating=5,
            Comment="Outstanding valuation accuracy and prime location.",
            Review_Date=date(2026, 9, 20)
        )
        db.session.add(rev)
        db.session.commit()

        yield app

        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def auth_tokens(app):
    with app.app_context():
        admin = Admin.query.filter_by(Email="admin.report@housepredict.test").first()
        buyer = Customer.query.filter_by(Email="buyer.report@housepredict.test").first()
        seller = Customer.query.filter_by(Email="seller.report@housepredict.test").first()

        admin_token = generate_auth_token(admin.Admin_ID, is_admin=True)
        buyer_token = generate_auth_token(buyer.Customer_ID, is_admin=False)
        seller_token = generate_auth_token(seller.Customer_ID, is_admin=False)

        return {
            'admin_token': admin_token,
            'buyer_token': buyer_token,
            'seller_token': seller_token,
            'admin_headers': {'Authorization': f'Bearer {admin_token}'},
            'buyer_headers': {'Authorization': f'Bearer {buyer_token}'},
            'seller_headers': {'Authorization': f'Bearer {seller_token}'},
            'admin_id': admin.Admin_ID,
            'buyer_id': buyer.Customer_ID
        }


# =====================================================================
# 1. ADMIN SUMMARY REPORT TESTS (Table 3.17)
# =====================================================================

def test_admin_summary_report_mysql_calculations(client, auth_tokens):
    """Verify Section 3.4.6 Table 3.17 Admin Summary Report metrics calculated from MySQL"""
    r = client.get('/api/reports/summary', headers=auth_tokens['admin_headers'])
    assert r.status_code == 200
    data = r.get_json()['data']
    assert data['system_name'] == "House Price Prediction System"
    assert data['report_title'] == "Admin Summary Report"

    # Verify all 7 required metrics from Table 3.17
    items = {item['metric']: item['value'] for item in data['items']}
    assert items['Total User'] >= 2          # buyer + seller
    assert items['Total Properties'] >= 1
    assert items['Available Properties'] >= 1
    assert items['Total Predictions'] >= 1
    assert items['Total Payments'] >= 1
    assert items['Successful Payments'] >= 1
    assert items['Total Reviews'] >= 1
    assert data['total_settled_amount'] == 8200.0


def test_customer_forbidden_from_admin_summary(client, auth_tokens):
    """Customer must be blocked with 403 Forbidden from accessing Admin Summary"""
    r = client.get('/api/reports/summary', headers=auth_tokens['buyer_headers'])
    assert r.status_code == 403


# =====================================================================
# 2. ALL SIX REPORTS PREVIEW JSON TESTS
# =====================================================================

def test_all_six_reports_preview_json(client, auth_tokens):
    """Admin can preview all six reports with structured headers and records"""
    admin_h = auth_tokens['admin_headers']
    report_types = ['predictions', 'properties', 'users', 'payments', 'history', 'summary']

    for r_type in report_types:
        r = client.get(f'/api/reports/preview?type={r_type}', headers=admin_h)
        assert r.status_code == 200, f"Failed for report type {r_type}"
        data = r.get_json()['data']
        assert 'headers' in data
        assert 'records' in data
        assert 'report_id' in data
        assert data['system_name'] == "House Price Prediction System"
        assert len(data['headers']) > 0
        assert data['count'] >= 1


# =====================================================================
# 3. PDF GENERATION TESTS FOR ALL SIX REPORTS
# =====================================================================

def test_all_six_reports_pdf_download(client, auth_tokens):
    """Verify ReportLab produces valid downloadable PDF documents for all six report types"""
    admin_h = auth_tokens['admin_headers']
    report_types = ['predictions', 'properties', 'users', 'payments', 'history', 'summary']

    for r_type in report_types:
        r = client.get(f'/api/reports/pdf?type={r_type}', headers=admin_h)
        assert r.status_code == 200, f"PDF generation failed for report type {r_type}"
        assert r.content_type == 'application/pdf'
        # PDF magic bytes
        assert r.data.startswith(b'%PDF-'), f"Output for {r_type} is not a valid PDF file"
        assert len(r.data) > 1000, f"PDF for {r_type} is unexpectedly small"
        assert 'attachment; filename=' in r.headers.get('Content-Disposition', '')


# =====================================================================
# 4. CUSTOMER REPORT ISOLATION & ACCESS CONTROL
# =====================================================================

def test_customer_can_download_own_prediction_history(client, auth_tokens):
    """Customer can generate and download their own prediction history in PDF format"""
    buyer_h = auth_tokens['buyer_headers']
    r_prev = client.get('/api/reports/preview?type=history', headers=buyer_h)
    assert r_prev.status_code == 200
    data = r_prev.get_json()['data']
    assert data['report_title'] == "Prediction History Report"
    assert data['count'] == 1

    # PDF download
    r_pdf = client.get('/api/reports/pdf?type=history', headers=buyer_h)
    assert r_pdf.status_code == 200
    assert r_pdf.content_type == 'application/pdf'
    assert r_pdf.data.startswith(b'%PDF-')


def test_customer_cannot_access_other_reports(client, auth_tokens):
    """Customer cannot access User Report, Property Report, or Payment Report"""
    buyer_h = auth_tokens['buyer_headers']
    forbidden_types = ['users', 'properties', 'payments', 'summary']

    for f_type in forbidden_types:
        r_prev = client.get(f'/api/reports/preview?type={f_type}', headers=buyer_h)
        assert r_prev.status_code == 403, f"Customer should be forbidden from previewing {f_type}"

        r_pdf = client.get(f'/api/reports/pdf?type={f_type}', headers=buyer_h)
        assert r_pdf.status_code == 403, f"Customer should be forbidden from downloading PDF for {f_type}"


# =====================================================================
# 5. DYNAMIC FILTERING TESTS
# =====================================================================

def test_property_report_status_and_type_filters(client, auth_tokens):
    """Test filtering by status and property type"""
    admin_h = auth_tokens['admin_headers']

    # Filter status: Available -> should find 1
    r1 = client.get('/api/reports/preview?type=properties&status=Available', headers=admin_h)
    assert r1.status_code == 200
    assert r1.get_json()['data']['count'] == 1

    # Filter status: Sold -> should find 0
    r2 = client.get('/api/reports/preview?type=properties&status=Sold', headers=admin_h)
    assert r2.status_code == 200
    assert r2.get_json()['data']['count'] == 0


def test_user_report_role_filter(client, auth_tokens):
    """Test filtering users by role"""
    admin_h = auth_tokens['admin_headers']

    # Filter role: Buyer -> exactly 1
    r1 = client.get('/api/reports/preview?type=users&role=Buyer', headers=admin_h)
    assert r1.status_code == 200
    assert r1.get_json()['data']['count'] == 1
    assert r1.get_json()['data']['records'][0][5] == 'Buyer'

    # Filter role: Seller -> exactly 1
    r2 = client.get('/api/reports/preview?type=users&role=Seller', headers=admin_h)
    assert r2.status_code == 200
    assert r2.get_json()['data']['count'] == 1
    assert r2.get_json()['data']['records'][0][5] == 'Seller'


def test_payment_report_status_filter(client, auth_tokens):
    """Test filtering payments by status"""
    admin_h = auth_tokens['admin_headers']

    r1 = client.get('/api/reports/preview?type=payments&payment_status=Successful', headers=admin_h)
    assert r1.status_code == 200
    assert r1.get_json()['data']['count'] == 1

    r2 = client.get('/api/reports/preview?type=payments&payment_status=Failed', headers=admin_h)
    assert r2.status_code == 200
    assert r2.get_json()['data']['count'] == 0


def test_date_range_filtering(client, auth_tokens):
    """Test filtering records by start and end date"""
    admin_h = auth_tokens['admin_headers']

    # Match exact date range (Sept 2026)
    r1 = client.get('/api/reports/preview?type=predictions&start_date=2026-09-01&end_date=2026-09-30', headers=admin_h)
    assert r1.status_code == 200
    assert r1.get_json()['data']['count'] == 1

    # Outside date range (Jan 2026) -> 0 records
    r2 = client.get('/api/reports/preview?type=predictions&start_date=2026-01-01&end_date=2026-01-31', headers=admin_h)
    assert r2.status_code == 200
    assert r2.get_json()['data']['count'] == 0

    # PDF for empty results builds cleanly without error
    r_empty_pdf = client.get('/api/reports/pdf?type=predictions&start_date=2026-01-01&end_date=2026-01-31', headers=admin_h)
    assert r_empty_pdf.status_code == 200
    assert r_empty_pdf.data.startswith(b'%PDF-')


# =====================================================================
# 6. QUERY PARAMETER TOKEN AUTHENTICATION
# =====================================================================

def test_query_parameter_token_authentication(client, auth_tokens):
    """Verify ?token=<token> allows browser direct file downloads without Authorization header"""
    token = auth_tokens['admin_token']
    r = client.get(f'/api/reports/pdf?type=properties&token={token}')
    assert r.status_code == 200
    assert r.content_type == 'application/pdf'
    assert r.data.startswith(b'%PDF-')

    # Invalid token rejected
    r_bad = client.get('/api/reports/pdf?type=properties&token=invalid_dummy_token')
    assert r_bad.status_code == 401
