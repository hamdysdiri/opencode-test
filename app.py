"""
Main Flask Application for Pizza Ordering System
"""
from flask import Flask, jsonify
from database import init_db
from routes import api_bp


def create_app():
    """Create and configure the Flask application"""
    app = Flask(__name__)
    
    # Register blueprints
    app.register_blueprint(api_bp)
    
    # Error handlers
    @app.errorhandler(404)
    def not_found(error):
        return jsonify({'error': 'Resource not found'}), 404
    
    @app.errorhandler(500)
    def internal_error(error):
        return jsonify({'error': 'Internal server error'}), 500
    
    # Root endpoint
    @app.route('/')
    def index():
        return jsonify({
            'service': 'Pizza Ordering API',
            'version': '1.0.0',
            'endpoints': {
                'health': '/api/health',
                'users': '/api/users',
                'pizzas': '/api/pizzas',
                'orders': '/api/orders',
                'daily_summary': '/api/users/<user_id>/daily-summary'
            },
            'business_rules': {
                'max_pizzas_per_day': 2,
                'delivery_hours': '10:00 - 22:00',
                'free_delivery_threshold': 50.00
            }
        })
    
    return app


def main():
    """Main entry point"""
    # Initialize database
    print("Initializing database...")
    init_db()
    print("Database initialized successfully!")
    
    # Create app
    app = create_app()
    
    # Run server
    print("\nStarting Pizza Ordering API...")
    print("Available endpoints:")
    print("  GET  /api/health")
    print("  POST /api/users")
    print("  GET  /api/users/<id>")
    print("  GET  /api/pizzas")
    print("  POST /api/orders")
    print("  GET  /api/orders/<id>")
    print("  GET  /api/users/<id>/orders")
    print("  GET  /api/users/<id>/daily-summary")
    print("\nServer running on http://localhost:5000\n")
    
    app.run(debug=True, host='0.0.0.0', port=5000)


if __name__ == '__main__':
    main()
