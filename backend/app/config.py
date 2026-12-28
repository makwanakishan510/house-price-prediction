import os
import socket
from pathlib import Path
from dotenv import load_dotenv

# Base backend directory
BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / '.env')

def is_mysql_available(host, port):
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.settimeout(0.6)
        s.connect((host, int(port)))
        s.close()
        return True
    except Exception:
        return False

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY', 'default-housepredict-dev-key-999')
    DEBUG = False
    TESTING = False
    
    # Session and Cookie security
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = 'Lax'
    
    # Database Settings
    DB_USER = os.environ.get('DB_USER', 'root')
    DB_PASSWORD = os.environ.get('DB_PASSWORD', '')
    DB_HOST = os.environ.get('DB_HOST', '127.0.0.1')
    DB_PORT = os.environ.get('DB_PORT', '3306')
    DB_NAME = os.environ.get('DB_NAME', 'house_price_prediction')
    
    # Resilient Database detection: check if MySQL is listening on DB_PORT
    if is_mysql_available(DB_HOST, DB_PORT):
        pwd_part = f":{DB_PASSWORD}" if DB_PASSWORD else ""
        SQLALCHEMY_DATABASE_URI = (
            f"mysql+pymysql://{DB_USER}{pwd_part}@{DB_HOST}:{DB_PORT}/{DB_NAME}?charset=utf8mb4"
        )
    else:
        # Resilient SQLite fallback when XAMPP/MySQL service is not running
        dev_db_path = BASE_DIR / 'house_price_dev.db'
        SQLALCHEMY_DATABASE_URI = f"sqlite:///{dev_db_path}"

    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    # ML Artifacts
    ML_MODEL_PATH = os.environ.get('ML_MODEL_PATH', str(BASE_DIR / 'ml' / 'artifacts' / 'rf_model_v2.joblib'))
    
    # Razorpay Payment Gateway Settings
    RAZORPAY_KEY_ID = os.environ.get('RAZORPAY_KEY_ID', 'rzp_test_51AbcDefGh1234')
    RAZORPAY_KEY_SECRET = os.environ.get('RAZORPAY_KEY_SECRET', 'mock_razorpay_secret_demo_2026')

class DevelopmentConfig(Config):
    DEBUG = True

class TestingConfig(Config):
    TESTING = True
    DEBUG = True
    # Isolated in-memory SQLite for high-speed, non-destructive automated testing
    SQLALCHEMY_DATABASE_URI = 'sqlite:///:memory:'

class ProductionConfig(Config):
    DEBUG = False
    SESSION_COOKIE_SECURE = True

config_by_name = {
    'development': DevelopmentConfig,
    'testing': TestingConfig,
    'production': ProductionConfig,
    'default': DevelopmentConfig
}
