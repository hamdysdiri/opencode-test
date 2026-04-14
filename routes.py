"""
API Routes for Pizza Ordering System
"""
from flask import Blueprint, request, jsonify
from services.order_service import order_service
from services.validation_service import ValidationError
from database import get_session
from models import User, Pizza

# Create blueprints
api_bp = Blueprint('api', __name__, url_prefix='/api')


# ==================== User Routes ====================

@api_bp.route('/users', methods=['POST'])
def create_user():
    """Create a new user"""
    data = request.get_json()
    
    required_fields = ['email', 'name', 'phone']
    for field in required_fields:
        if field not in data:
            return jsonify({'error': f'Missing required field: {field}'}), 400
    
    session = get_session()
    
    try:
        # Check if email already exists
        existing = session.query(User).filter(User.email == data['email']).first()
        if existing:
            return jsonify({'error': 'Email already registered'}), 409
        
        user = User(
            email=data['email'],
            name=data['name'],
            phone=data['phone'],
            default_delivery_address=data.get('default_delivery_address')
        )
        session.add(user)
        session.commit()
        session.refresh(user)
        
        return jsonify(user.to_dict()), 201
        
    except Exception as e:
        session.rollback()
        return jsonify({'error': str(e)}), 500
    finally:
        session.close()


@api_bp.route('/users/<int:user_id>', methods=['GET'])
def get_user(user_id):
    """Get user by ID"""
    session = get_session()
    
    try:
        user = session.query(User).filter(User.id == user_id).first()
        if not user:
            return jsonify({'error': 'User not found'}), 404
        
        return jsonify(user.to_dict())
        
    finally:
        session.close()


@api_bp.route('/users/<int:user_id>', methods=['PUT'])
def update_user(user_id):
    """Update user information"""
    data = request.get_json()
    session = get_session()
    
    try:
        user = session.query(User).filter(User.id == user_id).first()
        if not user:
            return jsonify({'error': 'User not found'}), 404
        
        # Update fields if provided
        if 'name' in data:
            user.name = data['name']
        if 'phone' in data:
            user.phone = data['phone']
        if 'default_delivery_address' in data:
            user.default_delivery_address = data['default_delivery_address']
        
        session.commit()
        session.refresh(user)
        
        return jsonify(user.to_dict())
        
    except Exception as e:
        session.rollback()
        return jsonify({'error': str(e)}), 500
    finally:
        session.close()


# ==================== Pizza/Menu Routes ====================

@api_bp.route('/pizzas', methods=['GET'])
def list_pizzas():
    """List all available pizzas"""
    session = get_session()
    
    try:
        pizzas = session.query(Pizza).filter(Pizza.is_available == 1).all()
        return jsonify([p.to_dict() for p in pizzas])
        
    finally:
        session.close()


@api_bp.route('/pizzas', methods=['POST'])
def create_pizza():
    """Create a new pizza (admin)"""
    data = request.get_json()
    
    required_fields = ['name', 'price']
    for field in required_fields:
        if field not in data:
            return jsonify({'error': f'Missing required field: {field}'}), 400
    
    session = get_session()
    
    try:
        pizza = Pizza(
            name=data['name'],
            description=data.get('description', ''),
            price=data['price'],
            image_url=data.get('image_url')
        )
        session.add(pizza)
        session.commit()
        session.refresh(pizza)
        
        return jsonify(pizza.to_dict()), 201
        
    except Exception as e:
        session.rollback()
        return jsonify({'error': str(e)}), 500
    finally:
        session.close()


@api_bp.route('/pizzas/<int:pizza_id>', methods=['GET'])
def get_pizza(pizza_id):
    """Get pizza by ID"""
    session = get_session()
    
    try:
        pizza = session.query(Pizza).filter(Pizza.id == pizza_id).first()
        if not pizza:
            return jsonify({'error': 'Pizza not found'}), 404
        
        return jsonify(pizza.to_dict())
        
    finally:
        session.close()


# ==================== Order Routes ====================

@api_bp.route('/orders', methods=['POST'])
def create_order():
    """
    Create a new pizza order.
    This endpoint enforces the 2-pizza daily limit per user.
    
    Request body:
    {
        "user_id": 1,
        "delivery_address": "123 Main St, City, State 12345",
        "pizza_items": [
            {"pizza_id": 1, "quantity": 1},
            {"pizza_id": 2, "quantity": 1}
        ],
        "delivery_phone": "555-1234",
        "delivery_instructions": "Gate code: 1234",
        "requested_delivery_time": "2024-01-15T18:30:00"
    }
    """
    data = request.get_json()
    
    required_fields = ['user_id', 'delivery_address', 'pizza_items']
    for field in required_fields:
        if field not in data:
            return jsonify({'error': f'Missing required field: {field}'}), 400
    
    try:
        order = order_service.create_order(
            user_id=data['user_id'],
            delivery_address=data['delivery_address'],
            pizza_items=data['pizza_items'],
            delivery_phone=data.get('delivery_phone'),
            delivery_instructions=data.get('delivery_instructions'),
            requested_delivery_time=data.get('requested_delivery_time')
        )
        
        return jsonify(order.to_dict()), 201
        
    except ValidationError as e:
        return jsonify({
            'error': e.message,
            'error_code': e.error_code
        }), 400
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@api_bp.route('/orders/<int:order_id>', methods=['GET'])
def get_order(order_id):
    """Get order by ID"""
    user_id = request.args.get('user_id', type=int)
    
    try:
        order = order_service.get_order(order_id, user_id)
        return jsonify(order.to_dict())
        
    except ValidationError as e:
        return jsonify({'error': e.message}), 404
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@api_bp.route('/users/<int:user_id>/orders', methods=['GET'])
def get_user_orders(user_id):
    """Get all orders for a user"""
    include_cancelled = request.args.get('include_cancelled', 'false').lower() == 'true'
    
    try:
        orders = order_service.get_user_orders(user_id, include_cancelled)
        return jsonify([o.to_dict() for o in orders])
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@api_bp.route('/users/<int:user_id>/daily-summary', methods=['GET'])
def get_user_daily_summary(user_id):
    """
    Get daily pizza order summary for a user.
    Shows how many pizzas they've ordered today and how many they can still order.
    
    This is the endpoint to call before showing the order form,
    to display remaining pizza allowance.
    """
    try:
        summary = order_service.get_user_daily_summary(user_id)
        return jsonify(summary)
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@api_bp.route('/orders/<int:order_id>/cancel', methods=['POST'])
def cancel_order(order_id):
    """Cancel an order"""
    data = request.get_json()
    user_id = data.get('user_id')
    
    if not user_id:
        return jsonify({'error': 'user_id is required'}), 400
    
    try:
        order = order_service.cancel_order(order_id, user_id)
        return jsonify(order.to_dict())
        
    except ValidationError as e:
        return jsonify({'error': e.message, 'error_code': e.error_code}), 400
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@api_bp.route('/orders/<int:order_id>/delivery-estimate', methods=['GET'])
def get_delivery_estimate(order_id):
    """Get estimated delivery time for an order"""
    try:
        estimate = order_service.estimate_delivery_time(order_id)
        return jsonify(estimate)
        
    except ValidationError as e:
        return jsonify({'error': e.message}), 404
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


# ==================== Health Check ====================

@api_bp.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'service': 'pizza-ordering-api',
        'version': '1.0.0'
    })
