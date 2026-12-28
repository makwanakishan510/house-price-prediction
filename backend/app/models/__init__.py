# pyright: reportMissingImports=false
# pyright: reportMissingModuleSource=false
# pyright: reportGeneralTypeIssues=false
# pylint: disable=import-error,broad-exception-caught,unused-variable,no-member
# flake8: noqa
import sys
from typing import Any
from pathlib import Path
from datetime import datetime, date, timezone
from decimal import Decimal
from werkzeug.security import generate_password_hash, check_password_hash

_BACKEND_DIR = str(Path(__file__).resolve().parent.parent.parent)
if _BACKEND_DIR not in sys.path:
    sys.path.insert(0, _BACKEND_DIR)

try:
    from app.extensions import db  # type: ignore
except ImportError:
    from ..extensions import db  # type: ignore

def format_decimal(val):
    if val is None:
        return 0.0
    return float(val)

def format_date(val):
    if val is None:
        return None
    if isinstance(val, (datetime, date)):
        return val.isoformat()
    return str(val)

# =====================================================================
# 1. CUSTOMER TABLE MODEL (Documented 9-table schema)
# =====================================================================
class Customer(db.Model):
    __tablename__ = 'CUSTOMER'

    Customer_ID = db.Column(db.Integer, primary_key=True, autoincrement=True)
    Name = db.Column(db.String(100), nullable=False)
    Email = db.Column(db.String(100), unique=True, nullable=False)
    Password = db.Column(db.String(255), nullable=False)
    Phone = db.Column(db.String(15), nullable=False)
    Address = db.Column(db.String(255), nullable=True)
    Role = db.Column(db.String(20), nullable=False, default='Buyer')
    Status = db.Column(db.String(20), nullable=False, default='Active')
    Created_Date = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    # Compatibility properties for code referencing User_ID or user_id
    @property
    def User_ID(self):
        return self.Customer_ID

    @User_ID.setter
    def User_ID(self, val):
        self.Customer_ID = val

    @property
    def user_id(self):
        return self.Customer_ID

    @user_id.setter
    def user_id(self, val):
        self.Customer_ID = val

    @property
    def customer_id(self):
        return self.Customer_ID

    @customer_id.setter
    def customer_id(self, val):
        self.Customer_ID = val

    # Relationships
    properties = db.relationship('Property', backref='seller', lazy='dynamic', cascade='all, delete-orphan')
    predictions = db.relationship('Prediction', backref='customer', lazy='dynamic', cascade='all, delete-orphan')
    shortlists = db.relationship('Shortlist', backref='customer', lazy='dynamic', cascade='all, delete-orphan')
    payments = db.relationship('Payment', backref='customer', lazy='dynamic', cascade='all, delete-orphan')
    reviews = db.relationship('Review', backref='customer', lazy='dynamic', cascade='all, delete-orphan')

    def set_password(self, raw_password):
        self.Password = generate_password_hash(raw_password)

    def check_password(self, raw_password):
        return check_password_hash(self.Password, raw_password)

    def to_dict(self):
        return {
            'customer_id': self.Customer_ID,
            'user_id': self.Customer_ID,  # Backward compatibility
            'name': self.Name,
            'email': self.Email,
            'phone': self.Phone,
            'address': self.Address,
            'role': self.Role,
            'status': self.Status,
            'created_date': format_date(self.Created_Date)
        }

# User alias for seamless backward compatibility across backend and scripts
User = Customer


# =====================================================================
# 2. ADMIN TABLE MODEL
# =====================================================================
class Admin(db.Model):
    __tablename__ = 'ADMIN'

    Admin_ID = db.Column(db.Integer, primary_key=True, autoincrement=True)
    Name = db.Column(db.String(100), nullable=False)
    Email = db.Column(db.String(100), unique=True, nullable=False)
    Password = db.Column(db.String(255), nullable=False)
    Status = db.Column(db.String(20), nullable=False, default='Active')
    Created_Date = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    @property
    def User_ID(self):
        return self.Admin_ID

    @User_ID.setter
    def User_ID(self, val):
        self.Admin_ID = val

    @property
    def Customer_ID(self):
        return self.Admin_ID

    @Customer_ID.setter
    def Customer_ID(self, val):
        self.Admin_ID = val

    def set_password(self, raw_password):
        self.Password = generate_password_hash(raw_password)

    def check_password(self, raw_password):
        return check_password_hash(self.Password, raw_password)

    def to_dict(self):
        return {
            'admin_id': self.Admin_ID,
            'customer_id': self.Admin_ID,
            'user_id': self.Admin_ID,
            'name': self.Name,
            'email': self.Email,
            'role': 'Admin',
            'status': self.Status,
            'created_date': format_date(self.Created_Date)
        }


# =====================================================================
# 3. CATEGORY TABLE MODEL
# =====================================================================
class Category(db.Model):
    __tablename__ = 'CATEGORY'

    Category_ID = db.Column(db.Integer, primary_key=True, autoincrement=True)
    Category_Name = db.Column(db.String(100), unique=True, nullable=False)
    Description = db.Column(db.String(255), nullable=True)
    Status = db.Column(db.String(20), nullable=False, default='Active')
    Created_Date = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    properties = db.relationship('Property', backref='category', lazy='dynamic')

    def to_dict(self):
        return {
            'category_id': self.Category_ID,
            'category_name': self.Category_Name,
            'description': self.Description,
            'status': self.Status,
            'created_date': format_date(self.Created_Date),
            'property_count': self.properties.count() if hasattr(self, 'properties') else 0
        }


# =====================================================================
# 4. PROPERTY TABLE MODEL
# =====================================================================
class Property(db.Model):
    __tablename__ = 'PROPERTY'

    Property_ID = db.Column(db.Integer, primary_key=True, autoincrement=True)
    Seller_ID = db.Column(db.Integer, db.ForeignKey('CUSTOMER.Customer_ID', ondelete='CASCADE'), nullable=False)
    Category_ID = db.Column(db.Integer, db.ForeignKey('CATEGORY.Category_ID', ondelete='RESTRICT'), nullable=False)
    Property_Name = db.Column(db.String(150), nullable=False)
    Property_Type = db.Column(db.String(50), nullable=False, default='Apartment')
    Address = db.Column(db.String(150), nullable=False)
    Area = db.Column(db.Numeric(10, 2), nullable=False)
    Bedrooms = db.Column(db.Integer, nullable=False, default=1)
    Bathrooms = db.Column(db.Integer, nullable=True, default=1)
    Listed_Price = db.Column(db.Numeric(15, 2), nullable=False)
    Description = db.Column(db.Text, nullable=True)
    Image_Path = db.Column(db.String(255), nullable=True)
    Status = db.Column(db.String(20), nullable=False, default='Available')
    Created_Date = db.Column(db.Date, nullable=False, default=date.today)

    # Relationships
    predictions = db.relationship('Prediction', backref='property', lazy='dynamic')
    shortlists = db.relationship('Shortlist', backref='property', lazy='dynamic', cascade='all, delete-orphan')
    payments = db.relationship('Payment', backref='property', lazy='dynamic', cascade='all, delete-orphan')
    reviews = db.relationship('Review', backref='property', lazy='dynamic', cascade='all, delete-orphan')

    def to_dict(self, include_seller=True):
        data = {
            'property_id': self.Property_ID,
            'seller_id': self.Seller_ID,
            'category_id': self.Category_ID,
            'category_name': self.category.Category_Name if self.category else '',
            'property_name': self.Property_Name,
            'property_type': self.Property_Type,
            'address': self.Address,
            'area': format_decimal(self.Area),
            'bedrooms': self.Bedrooms,
            'bathrooms': self.Bathrooms or 1,
            'listed_price': format_decimal(self.Listed_Price),
            'description': self.Description,
            'image_path': self.Image_Path or 'assets/images/properties/architectural_photograph_of_a_luxury_modern_apartment_building_exterior_in.png',
            'status': self.Status,
            'created_date': format_date(self.Created_Date)
        }
        if include_seller and self.seller:
            data['seller_name'] = self.seller.Name
            data['seller_phone'] = self.seller.Phone
            data['seller_email'] = self.seller.Email
        return data


# =====================================================================
# 5. PREDICTION TABLE MODEL
# =====================================================================
class Prediction(db.Model):
    __tablename__ = 'PREDICTION'

    Prediction_ID = db.Column(db.Integer, primary_key=True, autoincrement=True)
    Customer_ID = db.Column('User_ID', db.Integer, db.ForeignKey('CUSTOMER.Customer_ID', ondelete='CASCADE'), nullable=False)
    Property_ID = db.Column(db.Integer, db.ForeignKey('PROPERTY.Property_ID', ondelete='SET NULL'), nullable=True)
    Area = db.Column(db.Numeric(10, 2), nullable=False)
    Location = db.Column(db.String(150), nullable=False)
    Bedrooms = db.Column(db.Integer, nullable=False, default=1)
    Bathrooms = db.Column(db.Integer, nullable=True, default=1)
    Property_Type = db.Column(db.String(50), nullable=True, default='Apartment')
    Predicted_Price = db.Column(db.Numeric(15, 2), nullable=False)
    Model_Version = db.Column(db.String(20), nullable=True, default='1.0')
    Prediction_Date = db.Column(db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))

    @property
    def User_ID(self):
        return self.Customer_ID

    @User_ID.setter
    def User_ID(self, val):
        self.Customer_ID = val

    @property
    def user_id(self):
        return self.Customer_ID

    @user_id.setter
    def user_id(self, val):
        self.Customer_ID = val

    @property
    def customer_id(self):
        return self.Customer_ID

    @customer_id.setter
    def customer_id(self, val):
        self.Customer_ID = val

    @property
    def user(self):
        return self.customer

    def to_dict(self):
        return {
            'prediction_id': self.Prediction_ID,
            'customer_id': self.Customer_ID,
            'user_id': self.Customer_ID,
            'property_id': self.Property_ID,
            'area': format_decimal(self.Area),
            'location': self.Location,
            'bedrooms': self.Bedrooms,
            'bathrooms': self.Bathrooms or 1,
            'property_type': self.Property_Type,
            'predicted_price': format_decimal(self.Predicted_Price),
            'model_version': self.Model_Version,
            'prediction_date': format_date(self.Prediction_Date),
            'property_name': self.property.Property_Name if self.property else None,
            'listed_price': format_decimal(self.property.Listed_Price) if self.property else None
        }


# =====================================================================
# 6. SHORTLIST TABLE MODEL
# =====================================================================
class Shortlist(db.Model):
    __tablename__ = 'SHORTLIST'

    Shortlist_ID = db.Column(db.Integer, primary_key=True, autoincrement=True)
    Customer_ID = db.Column('User_ID', db.Integer, db.ForeignKey('CUSTOMER.Customer_ID', ondelete='CASCADE'), nullable=False)
    Property_ID = db.Column(db.Integer, db.ForeignKey('PROPERTY.Property_ID', ondelete='CASCADE'), nullable=False)
    Added_Date = db.Column(db.Date, nullable=False, default=date.today)

    __table_args__ = (
        db.UniqueConstraint('User_ID', 'Property_ID', name='uq_customer_property_shortlist'),
    )

    @property
    def User_ID(self):
        return self.Customer_ID

    @User_ID.setter
    def User_ID(self, val):
        self.Customer_ID = val

    @property
    def user_id(self):
        return self.Customer_ID

    @user_id.setter
    def user_id(self, val):
        self.Customer_ID = val

    @property
    def customer_id(self):
        return self.Customer_ID

    @customer_id.setter
    def customer_id(self, val):
        self.Customer_ID = val

    @property
    def user(self):
        return self.customer

    def to_dict(self):
        return {
            'shortlist_id': self.Shortlist_ID,
            'customer_id': self.Customer_ID,
            'user_id': self.Customer_ID,
            'property_id': self.Property_ID,
            'added_date': format_date(self.Added_Date),
            'property': self.property.to_dict() if self.property else None
        }


# =====================================================================
# 7. PAYMENT TABLE MODEL
# =====================================================================
class Payment(db.Model):
    __tablename__ = 'PAYMENT'

    Payment_ID = db.Column(db.Integer, primary_key=True, autoincrement=True)
    Customer_ID = db.Column('User_ID', db.Integer, db.ForeignKey('CUSTOMER.Customer_ID', ondelete='CASCADE'), nullable=False)
    Property_ID = db.Column(db.Integer, db.ForeignKey('PROPERTY.Property_ID', ondelete='CASCADE'), nullable=False)
    Payment_Type = db.Column(db.String(30), nullable=False, default='Token')
    Amount = db.Column(db.Numeric(15, 2), nullable=False)
    Payment_Method = db.Column(db.String(30), nullable=False, default='UPI')
    Transaction_ID = db.Column(db.String(100), unique=True, nullable=False)
    Payment_Date = db.Column(db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))
    Payment_Status = db.Column(db.String(20), nullable=False, default='Successful')
    Is_Demo = db.Column(db.Boolean, nullable=False, default=True)

    @property
    def User_ID(self):
        return self.Customer_ID

    @User_ID.setter
    def User_ID(self, val):
        self.Customer_ID = val

    @property
    def user_id(self):
        return self.Customer_ID

    @user_id.setter
    def user_id(self, val):
        self.Customer_ID = val

    @property
    def customer_id(self):
        return self.Customer_ID

    @customer_id.setter
    def customer_id(self, val):
        self.Customer_ID = val

    @property
    def user(self):
        return self.customer

    def to_dict(self):
        return {
            'payment_id': self.Payment_ID,
            'customer_id': self.Customer_ID,
            'user_id': self.Customer_ID,
            'customer_name': self.customer.Name if self.customer else '',
            'user_name': self.customer.Name if self.customer else '',
            'property_id': self.Property_ID,
            'property_name': self.property.Property_Name if self.property else '',
            'payment_type': self.Payment_Type,
            'amount': format_decimal(self.Amount),
            'payment_method': self.Payment_Method,
            'transaction_id': self.Transaction_ID,
            'payment_date': format_date(self.Payment_Date),
            'payment_status': self.Payment_Status,
            'is_demo': bool(self.Is_Demo)
        }


# =====================================================================
# 8. REVIEW TABLE MODEL
# =====================================================================
class Review(db.Model):
    __tablename__ = 'REVIEW'

    Review_ID = db.Column(db.Integer, primary_key=True, autoincrement=True)
    Customer_ID = db.Column('User_ID', db.Integer, db.ForeignKey('CUSTOMER.Customer_ID', ondelete='CASCADE'), nullable=False)
    Property_ID = db.Column(db.Integer, db.ForeignKey('PROPERTY.Property_ID', ondelete='CASCADE'), nullable=False)
    Rating = db.Column(db.Integer, nullable=False)
    Comment = db.Column(db.Text, nullable=True)
    Review_Date = db.Column(db.Date, nullable=False, default=date.today)

    @property
    def User_ID(self):
        return self.Customer_ID

    @User_ID.setter
    def User_ID(self, val):
        self.Customer_ID = val

    @property
    def user_id(self):
        return self.Customer_ID

    @user_id.setter
    def user_id(self, val):
        self.Customer_ID = val

    @property
    def customer_id(self):
        return self.Customer_ID

    @customer_id.setter
    def customer_id(self, val):
        self.Customer_ID = val

    @property
    def user(self):
        return self.customer

    def to_dict(self):
        return {
            'review_id': self.Review_ID,
            'customer_id': self.Customer_ID,
            'user_id': self.Customer_ID,
            'customer_name': self.customer.Name if self.customer else 'Anonymous User',
            'user_name': self.customer.Name if self.customer else 'Anonymous User',
            'property_id': self.Property_ID,
            'property_name': self.property.Property_Name if self.property else '',
            'rating': self.Rating,
            'comment': self.Comment,
            'review_date': format_date(self.Review_Date)
        }


# =====================================================================
# 9. ML_MODEL TABLE MODEL
# =====================================================================
class MLModel(db.Model):
    __tablename__ = 'ML_MODEL'

    Model_ID = db.Column(db.Integer, primary_key=True, autoincrement=True)
    Model_Name = db.Column(db.String(100), nullable=False)
    Version = db.Column(db.String(20), nullable=False)
    Accuracy = db.Column(db.Numeric(5, 2), nullable=True)
    R2_Score = db.Column(db.Numeric(6, 4), nullable=True)
    RMSE = db.Column(db.Numeric(15, 2), nullable=True)
    Artifact_Path = db.Column(db.String(255), nullable=True)
    Training_Date = db.Column(db.Date, nullable=False, default=date.today)
    Status = db.Column(db.String(20), nullable=False, default='Active')

    def to_dict(self):
        return {
            'model_id': self.Model_ID,
            'model_name': self.Model_Name,
            'version': self.Version,
            'accuracy': format_decimal(self.Accuracy),
            'r2_score': format_decimal(self.R2_Score),
            'rmse': format_decimal(self.RMSE),
            'artifact_path': self.Artifact_Path,
            'training_date': format_date(self.Training_Date),
            'status': self.Status
        }


__all__ = [
    'Customer',
    'User',
    'Admin',
    'Category',
    'Property',
    'Prediction',
    'Shortlist',
    'Payment',
    'Review',
    'MLModel'
]
