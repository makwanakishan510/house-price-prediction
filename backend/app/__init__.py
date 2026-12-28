# pyright: reportMissingImports=false
# pyright: reportMissingModuleSource=false
# pyright: reportGeneralTypeIssues=false
import os
import sys
from pathlib import Path
from flask import Flask, send_from_directory, jsonify

_BACKEND_DIR = str(Path(__file__).resolve().parent.parent)
if _BACKEND_DIR not in sys.path:
    sys.path.insert(0, _BACKEND_DIR)

try:
    from app.config import config_by_name  # type: ignore
    from app.extensions import db, cors  # type: ignore
except ImportError:
    from .config import config_by_name  # type: ignore
    from .extensions import db, cors  # type: ignore

def create_app(config_name=None):
    if config_name is None:
        config_name = os.environ.get('FLASK_ENV', 'development')

    # Root workspace directory for serving existing frontend files
    root_dir = Path(__file__).resolve().parent.parent.parent

    app = Flask(
        __name__,
        static_folder=str(root_dir),
        static_url_path=''
    )
    
    app.config.from_object(config_by_name.get(config_name, config_by_name['default']))

    # Initialize extensions
    db.init_app(app)
    cors.init_app(app, resources={r"/api/*": {"origins": "*"}}, supports_credentials=True)

    # Register blueprints
    from app.routes.auth import auth_bp
    from app.routes.properties import properties_bp
    from app.routes.categories import categories_bp
    from app.routes.predictions import predictions_bp
    from app.routes.shortlist import shortlist_bp
    from app.routes.reviews import reviews_bp
    from app.routes.payments import payments_bp
    from app.routes.admin import admin_bp
    from app.routes.reports import reports_bp
    from app.routes.enquiries import enquiries_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(properties_bp)
    app.register_blueprint(categories_bp)
    app.register_blueprint(predictions_bp)
    app.register_blueprint(shortlist_bp)
    app.register_blueprint(reviews_bp)
    app.register_blueprint(payments_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(reports_bp)
    app.register_blueprint(enquiries_bp)

    # Health check endpoint
    @app.route('/api/health', methods=['GET'])
    def health_check():
        return jsonify({
            'status': 'healthy',
            'version': '2.0.0',
            'environment': config_name,
            'database': 'connected' if db.engine else 'unknown'
        })

    # Serve root frontend files
    @app.route('/')
    def serve_index():
        return send_from_directory(str(root_dir), 'index.html')

    @app.route('/<path:filename>')
    def serve_static(filename):
        target = root_dir / filename
        if target.is_file():
            return send_from_directory(str(root_dir), filename)
        # Check inside pages
        pages_target = root_dir / 'pages' / filename
        if pages_target.is_file():
            return send_from_directory(str(root_dir / 'pages'), filename)
        return send_from_directory(str(root_dir), '404.html'), 404

    # Centralized error handlers
    @app.errorhandler(404)
    def not_found(e):
        if request_is_api():
            return jsonify({'success': False, 'message': 'API endpoint not found'}), 404
        return send_from_directory(str(root_dir), '404.html'), 404

    @app.errorhandler(500)
    def internal_error(e):
        return jsonify({'success': False, 'message': 'Internal server error'}), 500

    return app

def request_is_api():
    from flask import request
    return request.path.startswith('/api/')
