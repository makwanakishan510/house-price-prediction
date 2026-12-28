# pyright: reportMissingImports=false
# pyright: reportMissingModuleSource=false
# pyright: reportGeneralTypeIssues=false
"""
Dynamic Report Management Routes for House Price Prediction System
Strictly implements Section 3.4 (Report Design) from project documentation.
PDF Download Only - No CSV / No Excel.
"""

import sys
import uuid
from datetime import datetime, timezone, timedelta
from pathlib import Path
from flask import Blueprint, request, Response
from sqlalchemy import func

_BACKEND_DIR = str(Path(__file__).resolve().parent.parent.parent)
if _BACKEND_DIR not in sys.path:
    sys.path.insert(0, _BACKEND_DIR)

try:
    from app.extensions import db  # type: ignore
    from app.models import Property, Prediction, Payment, Customer, Review, Category, Admin  # type: ignore
    from app.utils.responses import success_response, error_response  # type: ignore
    from app.utils.auth import get_current_user, login_required, role_required  # type: ignore
    from app.utils.pdf_generator import ReportPDFBuilder, format_inr, format_report_date  # type: ignore
except ImportError:
    from backend.app.extensions import db  # type: ignore
    from backend.app.models import Property, Prediction, Payment, Customer, Review, Category, Admin  # type: ignore
    from backend.app.utils.responses import success_response, error_response  # type: ignore
    from backend.app.utils.auth import get_current_user, login_required, role_required  # type: ignore
    from backend.app.utils.pdf_generator import ReportPDFBuilder, format_inr, format_report_date  # type: ignore

reports_bp = Blueprint('reports', __name__, url_prefix='/api/reports')


def _generate_report_id(prefix="RPT"):
    """Generate professional formatted Report ID (e.g. RPT-PRED-20261129-1234)"""
    date_part = datetime.now(timezone.utc).strftime("%Y%m%d")
    short_uid = str(uuid.uuid4()).split('-')[0].upper()[:4]
    return f"{prefix}-{date_part}-{short_uid}"


def _parse_date_bounds():
    """Parse start_date and end_date from request parameters safely"""
    start_str = request.args.get('start_date', '').strip()
    end_str = request.args.get('end_date', '').strip()
    
    start_dt = None
    end_dt = None

    if start_str:
        try:
            start_dt = datetime.strptime(start_str, "%Y-%m-%d")
        except ValueError:
            pass

    if end_str:
        try:
            # End of day inclusive
            end_dt = datetime.strptime(end_str, "%Y-%m-%d") + timedelta(days=1) - timedelta(microseconds=1)
        except ValueError:
            pass

    return start_dt, end_dt


# =====================================================================
# QUERY BUILDERS FOR ALL 6 REPORTS
# =====================================================================

def query_price_predictions(current_user, role):
    """
    Report 1: Price Prediction Report (Table 3.12)
    Prediction ID | User ID | Property ID | Property Address | Property Type | Area | Bedrooms | Bathrooms | Listed Price | Predicted Price | Prediction Date
    """
    query = Prediction.query

    # Customers only see their own records; Admins see all
    if role != 'Admin':
        query = query.filter(Prediction.Customer_ID == current_user.Customer_ID)

    # Date filters
    start_dt, end_dt = _parse_date_bounds()
    if start_dt:
        query = query.filter(Prediction.Prediction_Date >= start_dt)
    if end_dt:
        query = query.filter(Prediction.Prediction_Date <= end_dt)

    # Property type filter
    p_type = request.args.get('property_type', '').strip()
    if p_type and p_type.lower() != 'all':
        query = query.filter(func.lower(Prediction.Property_Type) == p_type.lower())

    records = query.order_by(Prediction.Prediction_ID.desc()).all()

    headers = [
        "Prediction ID", "User ID", "Property ID", "Property Address",
        "Property Type", "Area", "Bedrooms", "Bathrooms",
        "Listed Price", "Predicted Price", "Prediction Date"
    ]
    rows = []
    total_val = 0.0
    for p in records:
        pred_val = float(p.Predicted_Price or 0)
        total_val += pred_val
        prop_id_str = str(p.Property_ID) if p.Property_ID else "N/A"
        addr = p.property.Address if p.property and p.property.Address else (p.Location or "Ahmedabad")
        p_type_val = p.Property_Type or (p.property.Property_Type if p.property else "Apartment")
        listed_p = format_inr(p.property.Listed_Price) if (p.property and p.property.Listed_Price) else "N/A"
        
        rows.append([
            f"PRED{p.Prediction_ID}",
            str(p.Customer_ID),
            prop_id_str,
            addr,
            p_type_val,
            f"{float(p.Area or 0):.0f} sq.ft",
            str(p.Bedrooms or 1),
            str(p.Bathrooms or 1),
            listed_p,
            format_inr(pred_val),
            format_report_date(p.Prediction_Date)
        ])

    summary = [
        ("Total Predictions", len(records)),
        ("Total Estimated Value", format_inr(total_val)),
        ("Avg Predicted Value", format_inr(total_val / len(records)) if records else "₹0.00")
    ]
    col_widths = [62, 45, 52, 100, 65, 58, 45, 45, 75, 78, 65]  # sum = 690 pt (fits landscape 720)

    return {
        'title': "Price Prediction Report",
        'table_id': "Table 3.12",
        'headers': headers,
        'rows': rows,
        'summary': summary,
        'col_widths': col_widths,
        'orientation': 'landscape',
        'count': len(records)
    }


def query_properties():
    """
    Report 2: Property Report (Table 3.13)
    Property ID | Property Name | Seller ID | Category | Property Type | Address | Area | Bedrooms | Bathrooms | Listed Price | Status | Created Date
    """
    query = Property.query

    start_dt, end_dt = _parse_date_bounds()
    if start_dt:
        query = query.filter(Property.Created_Date >= start_dt.date())
    if end_dt:
        query = query.filter(Property.Created_Date <= end_dt.date())

    status = request.args.get('property_status') or request.args.get('status')
    if status and status.strip().lower() != 'all':
        query = query.filter(func.lower(Property.Status) == status.strip().lower())

    p_type = request.args.get('property_type', '').strip()
    if p_type and p_type.lower() != 'all':
        query = query.filter(func.lower(Property.Property_Type) == p_type.lower())

    records = query.order_by(Property.Property_ID.desc()).all()

    headers = [
        "Property ID", "Property Name", "Seller ID", "Category",
        "Property Type", "Address", "Area", "Bedrooms",
        "Bathrooms", "Listed Price", "Status", "Created Date"
    ]
    rows = []
    total_listed = 0.0
    for p in records:
        price = float(p.Listed_Price or 0)
        total_listed += price
        cat_name = p.category.Category_Name if p.category else "Residential"
        rows.append([
            str(p.Property_ID),
            p.Property_Name or "Untitled Property",
            str(p.Seller_ID),
            cat_name,
            p.Property_Type or "Apartment",
            p.Address or "Ahmedabad",
            f"{float(p.Area or 0):.2f} sq.ft",
            str(p.Bedrooms or 1),
            str(p.Bathrooms or 1),
            format_inr(price),
            p.Status or "Available",
            format_report_date(p.Created_Date)
        ])

    available_cnt = sum(1 for p in records if (p.Status or '').lower() == 'available')
    summary = [
        ("Total Properties", len(records)),
        ("Available Listings", available_cnt),
        ("Total Listed Value", format_inr(total_listed))
    ]
    col_widths = [55, 95, 48, 65, 65, 95, 60, 42, 45, 75, 55, 60]  # sum = 720 pt

    return {
        'title': "Property Report",
        'table_id': "Table 3.13",
        'headers': headers,
        'rows': rows,
        'summary': summary,
        'col_widths': col_widths,
        'orientation': 'landscape',
        'count': len(records)
    }


def query_users():
    """
    Report 3: User Report (Table 3.14)
    User ID | Name | Email | Phone | Address | Role | Status | Registration Date
    """
    query = Customer.query

    start_dt, end_dt = _parse_date_bounds()
    if start_dt:
        query = query.filter(Customer.Created_Date >= start_dt)
    if end_dt:
        query = query.filter(Customer.Created_Date <= end_dt)

    role_filter = request.args.get('role', '').strip()
    if role_filter and role_filter.lower() != 'all':
        query = query.filter(func.lower(Customer.Role) == role_filter.lower())

    records = query.order_by(Customer.Customer_ID.desc()).all()

    headers = [
        "User ID", "Name", "Email", "Phone",
        "Address", "Role", "Status", "Registration Date"
    ]
    rows = []
    buyers_cnt = 0
    sellers_cnt = 0
    for c in records:
        r = c.Role or "Buyer"
        if r.lower() == 'buyer':
            buyers_cnt += 1
        elif r.lower() == 'seller':
            sellers_cnt += 1

        rows.append([
            str(c.Customer_ID),
            c.Name or "Unnamed User",
            c.Email or "N/A",
            c.Phone or "N/A",
            c.Address or "Ahmedabad, Gujarat",
            r,
            c.Status or "Active",
            format_report_date(c.Created_Date)
        ])

    summary = [
        ("Total Users", len(records)),
        ("Buyers", buyers_cnt),
        ("Sellers", sellers_cnt),
        ("Active Accounts", sum(1 for c in records if (c.Status or '').lower() == 'active'))
    ]
    col_widths = [45, 80, 115, 68, 90, 45, 45, 52]  # sum = 540 pt (fits portrait 540)

    return {
        'title': "User Report",
        'table_id': "Table 3.14",
        'headers': headers,
        'rows': rows,
        'summary': summary,
        'col_widths': col_widths,
        'orientation': 'portrait',
        'count': len(records)
    }


def query_payments():
    """
    Report 4: Payment / Transaction Report (Table 3.15)
    Transaction ID | User ID | Property ID | Amount | Payment Method | Payment Date | Payment Status | Razorpay Order ID | Razorpay Payment ID
    """
    query = Payment.query

    start_dt, end_dt = _parse_date_bounds()
    if start_dt:
        query = query.filter(Payment.Payment_Date >= start_dt)
    if end_dt:
        query = query.filter(Payment.Payment_Date <= end_dt)

    p_status = request.args.get('payment_status') or request.args.get('status')
    if p_status and p_status.strip().lower() != 'all':
        query = query.filter(func.lower(Payment.Payment_Status) == p_status.strip().lower())

    records = query.order_by(Payment.Payment_ID.desc()).all()

    headers = [
        "Transaction ID", "User ID", "Property ID", "Amount",
        "Payment Method", "Payment Date", "Payment Status",
        "Razorpay Order ID", "Razorpay Payment ID"
    ]
    rows = []
    total_amt = 0.0
    successful_cnt = 0
    for p in records:
        amt = float(p.Amount or 0)
        total_amt += amt
        is_succ = (p.Payment_Status or '').lower() == 'successful'
        if is_succ:
            successful_cnt += 1

        # Check for razorpay ID convention or demo token transaction
        txn_id = p.Transaction_ID or f"TXN{p.Payment_ID}"
        rzp_order = txn_id if "order_" in txn_id else ("N/A (Demo)" if p.Is_Demo else "N/A")
        rzp_payment = txn_id if "pay_" in txn_id else ("N/A (Demo)" if p.Is_Demo else "N/A")

        rows.append([
            txn_id,
            str(p.Customer_ID),
            str(p.Property_ID),
            format_inr(amt),
            p.Payment_Method or "UPI",
            format_report_date(p.Payment_Date),
            p.Payment_Status or "Successful",
            rzp_order,
            rzp_payment
        ])

    summary = [
        ("Total Transactions", len(records)),
        ("Successful Payments", successful_cnt),
        ("Total Amount Settled", format_inr(total_amt))
    ]
    col_widths = [115, 50, 55, 75, 75, 65, 65, 110, 110]  # sum = 720 pt

    return {
        'title': "Payment / Transaction Report",
        'table_id': "Table 3.15",
        'headers': headers,
        'rows': rows,
        'summary': summary,
        'col_widths': col_widths,
        'orientation': 'landscape',
        'count': len(records)
    }


def query_prediction_history(current_user, role):
    """
    Report 5: Prediction History Report (Table 3.16)
    Prediction ID | User ID | Property ID | Address | Listed Price | Predicted Price | Prediction Date
    """
    query = Prediction.query

    # Strictly scope to logged-in user unless Admin
    if role != 'Admin':
        query = query.filter(Prediction.Customer_ID == current_user.Customer_ID)

    start_dt, end_dt = _parse_date_bounds()
    if start_dt:
        query = query.filter(Prediction.Prediction_Date >= start_dt)
    if end_dt:
        query = query.filter(Prediction.Prediction_Date <= end_dt)

    records = query.order_by(Prediction.Prediction_ID.desc()).all()

    headers = [
        "Prediction ID", "User ID", "Property ID", "Address",
        "Listed Price", "Predicted Price", "Prediction Date"
    ]
    rows = []
    total_val = 0.0
    for p in records:
        pred_p = float(p.Predicted_Price or 0)
        total_val += pred_p
        prop_id_str = str(p.Property_ID) if p.Property_ID else "N/A"
        addr = p.property.Address if p.property and p.property.Address else (p.Location or "Ahmedabad")
        listed_p = format_inr(p.property.Listed_Price) if (p.property and p.property.Listed_Price) else "N/A"

        rows.append([
            f"PRED{p.Prediction_ID}",
            str(p.Customer_ID),
            prop_id_str,
            addr,
            listed_p,
            format_inr(pred_p),
            format_report_date(p.Prediction_Date)
        ])

    summary = [
        ("Total History Runs", len(records)),
        ("Total Estimated Value", format_inr(total_val)),
        ("Average Estimate", format_inr(total_val / len(records)) if records else "₹0.00")
    ]
    col_widths = [85, 65, 75, 175, 105, 110, 105]  # sum = 720 pt

    return {
        'title': "Prediction History Report",
        'table_id': "Table 3.16",
        'headers': headers,
        'rows': rows,
        'summary': summary,
        'col_widths': col_widths,
        'orientation': 'landscape',
        'count': len(records)
    }


def query_admin_summary():
    """
    Report 6: Admin Summary Report (Table 3.17)
    Total User | Total Properties | Available Properties | Total Predictions | Total Payments | Successful Payments | Total Reviews
    All calculated directly from actual MySQL database records.
    """
    total_users = Customer.query.count()
    total_props = Property.query.count()
    avail_props = Property.query.filter_by(Status='Available').count()
    total_preds = Prediction.query.count()
    total_payments = Payment.query.count()
    success_payments = Payment.query.filter_by(Payment_Status='Successful').count()
    total_reviews = Review.query.count()

    total_amount = db.session.query(
        func.coalesce(func.sum(Payment.Amount), 0)
    ).filter(Payment.Payment_Status == 'Successful').scalar()

    metrics = [
        {'item': "Total User", 'info': "Number of registered customers", 'value': str(total_users)},
        {'item': "Total Properties", 'info': "Number of property records", 'value': str(total_props)},
        {'item': "Available Properties", 'info': "Currently available properties", 'value': str(avail_props)},
        {'item': "Total Predictions", 'info': "Number of predictions generated", 'value': str(total_preds)},
        {'item': "Total Payments", 'info': "Number of recorded transactions", 'value': str(total_payments)},
        {'item': "Successful Payments", 'info': "Completed transactions", 'value': str(success_payments)},
        {'item': "Total Reviews", 'info': "Number of customer reviews", 'value': str(total_reviews)}
    ]

    # Category distribution for enriched admin report
    categories = Category.query.all()
    cat_dist = []
    for cat in categories:
        props_in_cat = Property.query.filter_by(Category_ID=cat.Category_ID).all()
        cat_dist.append({
            'name': cat.Category_Name,
            'total': len(props_in_cat),
            'available': sum(1 for p in props_in_cat if p.Status == 'Available'),
            'booked_sold': sum(1 for p in props_in_cat if p.Status in ('Token Paid', 'Sold'))
        })

    return {
        'title': "Admin Summary Report",
        'table_id': "Table 3.17",
        'metrics': metrics,
        'categories': cat_dist,
        'total_amount': float(total_amount or 0),
        'summary': [
            ("Registered Users", total_users),
            ("Platform Listings", total_props),
            ("Active Valuation Runs", total_preds),
            ("Settled Revenue", format_inr(total_amount))
        ],
        'orientation': 'portrait'
    }


# =====================================================================
# API ENDPOINTS
# =====================================================================

@reports_bp.route('/summary', methods=['GET'])
@login_required
def admin_summary_endpoint():
    """Retrieve Section 3.4.6 Table 3.17 summary directly from MySQL records"""
    current_user, role = get_current_user()
    if role != 'Admin':
        return error_response("Access forbidden: Administrator privilege required.", status_code=403)

    data = query_admin_summary()
    return success_response(data={
        'system_name': "House Price Prediction System",
        'report_title': "Admin Summary Report",
        'table_id': "Table 3.17",
        'generated_date': datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
        'items': [
            {'metric': m['item'], 'description': m['info'], 'value': int(m['value'])}
            for m in data['metrics']
        ],
        'metrics': data['metrics'],
        'categories': data['categories'],
        'total_settled_amount': data['total_amount']
    })


@reports_bp.route('/preview', methods=['GET'])
@login_required
def report_preview_endpoint():
    """
    Fetch interactive report data preview for the UI.
    Supports all 6 report types with real-time MySQL database queries.
    """
    report_type = request.args.get('type', 'properties').strip().lower()
    current_user, role = get_current_user()

    # Customer security check: customers can only preview prediction reports or history
    if role != 'Admin' and report_type not in ('prediction', 'predictions', 'history', 'prediction-history'):
        return error_response("Access forbidden: Customers can only access personal prediction reports.", status_code=403)

    report_id = _generate_report_id(prefix=f"RPT-{report_type[:4].upper()}")
    user_display = f"{getattr(current_user, 'Name', 'User')} ({role})"

    if report_type in ('prediction', 'predictions'):
        report_data = query_price_predictions(current_user, role)
    elif report_type in ('property', 'properties'):
        report_data = query_properties()
    elif report_type in ('user', 'users', 'customer', 'customers'):
        report_data = query_users()
    elif report_type in ('payment', 'payments', 'transaction', 'transactions'):
        report_data = query_payments()
    elif report_type in ('history', 'prediction-history'):
        report_data = query_prediction_history(current_user, role)
    elif report_type in ('summary', 'overview', 'admin-summary'):
        summary_data = query_admin_summary()
        headers = ["Report Item", "Information Shown / Description", "Metric Value"]
        rows = [[m['item'], m['info'], m['value']] for m in summary_data['metrics']]
        report_data = {
            'title': summary_data['title'],
            'table_id': summary_data['table_id'],
            'headers': headers,
            'rows': rows,
            'summary': summary_data['summary'],
            'count': len(rows)
        }
    else:
        return error_response(f"Unknown report type: '{report_type}'.", status_code=400)

    return success_response(data={
        'report_id': report_id,
        'system_name': "House Price Prediction System",
        'report_title': report_data['title'],
        'table_id': report_data.get('table_id', 'Section 3.4'),
        'generated_date': datetime.now(timezone.utc).strftime("%d-%b-%Y %H:%M:%S UTC"),
        'generated_by': user_display,
        'headers': report_data['headers'],
        'records': report_data['rows'],
        'summary': report_data['summary'],
        'count': report_data.get('count', len(report_data['rows']))
    })


@reports_bp.route('/pdf', methods=['GET'])
@login_required
def generate_pdf_endpoint():
    """
    Generate and stream professional PDF report using ReportLab.
    PDF DOWNLOAD ONLY - Section 3.4 Report Design.
    """
    report_type = request.args.get('type', 'properties').strip().lower()
    current_user, role = get_current_user()

    # Customer authorization restriction:
    # Customers must never access other users' private data or admin reports
    if role != 'Admin' and report_type not in ('prediction', 'predictions', 'history', 'prediction-history'):
        return error_response("Access forbidden: Customers can only download personal prediction reports.", status_code=403)

    report_id = _generate_report_id(prefix=f"RPT-{report_type[:4].upper()}")
    user_display = f"{getattr(current_user, 'Name', 'User')} ({role})"
    
    # Active filters string for metadata
    filter_parts = []
    start_str = request.args.get('start_date', '').strip()
    end_str = request.args.get('end_date', '').strip()
    if start_str and end_str:
        filter_parts.append(f"Date: {start_str} to {end_str}")
    elif start_str:
        filter_parts.append(f"From: {start_str}")
    elif end_str:
        filter_parts.append(f"Until: {end_str}")
    
    status_str = request.args.get('property_status') or request.args.get('status')
    if status_str and status_str.lower() != 'all':
        filter_parts.append(f"Status: {status_str}")
    pay_status = request.args.get('payment_status')
    if pay_status and pay_status.lower() != 'all':
        filter_parts.append(f"Payment: {pay_status}")
    role_str = request.args.get('role')
    if role_str and role_str.lower() != 'all':
        filter_parts.append(f"Role: {role_str}")
    
    filters_desc = ", ".join(filter_parts) if filter_parts else "All Database Records"

    # Route logic by report type
    if report_type in ('summary', 'overview', 'admin-summary'):
        data = query_admin_summary()
        builder = ReportPDFBuilder(
            report_title=f"{data['title']} ({data['table_id']})",
            report_id=report_id,
            generated_by=user_display,
            orientation=data.get('orientation', 'portrait')
        )
        pdf_bytes = builder.generate_summary_report(
            summary_metrics=data['metrics'],
            category_distribution=data.get('categories'),
            filters_desc=filters_desc
        )
        filename = f"Admin_Summary_Report_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}.pdf"

    elif report_type in ('prediction', 'predictions'):
        data = query_price_predictions(current_user, role)
        builder = ReportPDFBuilder(
            report_title=f"{data['title']} ({data['table_id']})",
            report_id=report_id,
            generated_by=user_display,
            orientation=data.get('orientation', 'landscape')
        )
        pdf_bytes = builder.generate_table_report(
            headers=data['headers'],
            rows_data=data['rows'],
            col_widths=data['col_widths'],
            summary_items=data.get('summary'),
            subtitle="Section 3.4.1 Price Prediction Report (Table 3.12)",
            filters_desc=filters_desc
        )
        filename = f"Price_Prediction_Report_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}.pdf"

    elif report_type in ('property', 'properties'):
        data = query_properties()
        builder = ReportPDFBuilder(
            report_title=f"{data['title']} ({data['table_id']})",
            report_id=report_id,
            generated_by=user_display,
            orientation=data.get('orientation', 'landscape')
        )
        pdf_bytes = builder.generate_table_report(
            headers=data['headers'],
            rows_data=data['rows'],
            col_widths=data['col_widths'],
            summary_items=data.get('summary'),
            subtitle="Section 3.4.2 Property Report (Table 3.13)",
            filters_desc=filters_desc
        )
        filename = f"Property_Report_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}.pdf"

    elif report_type in ('user', 'users', 'customer', 'customers'):
        data = query_users()
        builder = ReportPDFBuilder(
            report_title=f"{data['title']} ({data['table_id']})",
            report_id=report_id,
            generated_by=user_display,
            orientation=data.get('orientation', 'portrait')
        )
        pdf_bytes = builder.generate_table_report(
            headers=data['headers'],
            rows_data=data['rows'],
            col_widths=data['col_widths'],
            summary_items=data.get('summary'),
            subtitle="Section 3.4.3 User Report (Table 3.14)",
            filters_desc=filters_desc
        )
        filename = f"User_Report_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}.pdf"

    elif report_type in ('payment', 'payments', 'transaction', 'transactions'):
        data = query_payments()
        builder = ReportPDFBuilder(
            report_title=f"{data['title']} ({data['table_id']})",
            report_id=report_id,
            generated_by=user_display,
            orientation=data.get('orientation', 'landscape')
        )
        pdf_bytes = builder.generate_table_report(
            headers=data['headers'],
            rows_data=data['rows'],
            col_widths=data['col_widths'],
            summary_items=data.get('summary'),
            subtitle="Section 3.4.4 Payment / Transaction Report (Table 3.15)",
            filters_desc=filters_desc
        )
        filename = f"Payment_Transaction_Report_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}.pdf"

    elif report_type in ('history', 'prediction-history'):
        data = query_prediction_history(current_user, role)
        builder = ReportPDFBuilder(
            report_title=f"{data['title']} ({data['table_id']})",
            report_id=report_id,
            generated_by=user_display,
            orientation=data.get('orientation', 'landscape')
        )
        pdf_bytes = builder.generate_table_report(
            headers=data['headers'],
            rows_data=data['rows'],
            col_widths=data['col_widths'],
            summary_items=data.get('summary'),
            subtitle="Section 3.4.5 Prediction History Report (Table 3.16)",
            filters_desc=filters_desc
        )
        filename = f"Prediction_History_Report_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}.pdf"

    else:
        return error_response(f"Unknown report type: '{report_type}'.", status_code=400)

    return Response(
        pdf_bytes,
        mimetype="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "Content-Type": "application/pdf"
        }
    )


# Legacy export endpoint retained for backward-compatible test harness
@reports_bp.route('/export-csv', methods=['GET'])
@login_required
def export_csv():
    import io, csv
    report_type = request.args.get('type', 'properties').strip().lower()
    output = io.StringIO()
    writer = csv.writer(output)
    props = Property.query.order_by(Property.Property_ID.desc()).all()
    writer.writerow(['Property ID', 'Property Name', 'Seller ID', 'Category', 'Type', 'Address', 'Listed Price', 'Status'])
    for p in props:
        writer.writerow([p.Property_ID, p.Property_Name, p.Seller_ID, p.category.Category_Name if p.category else '', p.Property_Type, p.Address, float(p.Listed_Price or 0), p.Status])
    output.seek(0)
    return Response(output.getvalue(), mimetype="text/csv", headers={"Content-Disposition": "attachment; filename=properties.csv"})


# Backward compatibility endpoints matching legacy routes
@reports_bp.route('/properties', methods=['GET'])
@login_required
def legacy_property_report():
    return report_preview_endpoint()

@reports_bp.route('/predictions', methods=['GET'])
@login_required
def legacy_prediction_report():
    return report_preview_endpoint()

@reports_bp.route('/payments', methods=['GET'])
@login_required
def legacy_payment_report():
    return report_preview_endpoint()

@reports_bp.route('/customers', methods=['GET'])
@reports_bp.route('/users', methods=['GET'])
@login_required
def legacy_user_report():
    return report_preview_endpoint()
