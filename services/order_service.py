"""
Order Service - Core business logic for pizza orders
Focus on delivery business operations
"""
from datetime import date, datetime, timedelta
from sqlalchemy import and_
from database import get_session
from models import Order, OrderItem, User, Pizza, OrderStatus
from services.validation_service import (
    daily_limit_validator,
    order_validator,
    ValidationError
)
from config import Config


class OrderService:
    """
    Service for managing pizza orders with delivery.
    Implements business logic including the 2-pizza daily limit.
    """
    
    def __init__(self):
        self.daily_limit = Config.MAX_PIZZAS_PER_USER_PER_DAY
    
    def get_user_info(self, user_id, session=None):
        """Get user by ID"""
        should_close_session = session is None
        if session is None:
            session = get_session()
        
        try:
            user = session.query(User).filter(User.id == user_id).first()
            if not user:
                raise ValidationError(f"User not found: {user_id}", error_code="USER_NOT_FOUND")
            return user
        finally:
            if should_close_session:
                session.close()
    
    def create_order(self, user_id, delivery_address, pizza_items, 
                    delivery_phone=None, delivery_instructions=None,
                    requested_delivery_time=None):
        """
        Create a new pizza order with delivery.
        
        Args:
            user_id: The ordering user's ID
            delivery_address: Full delivery address (required for delivery business)
            pizza_items: List of dicts with 'pizza_id' and 'quantity'
            delivery_phone: Phone number for delivery contact
            delivery_instructions: Special instructions (gate code, etc.)
            requested_delivery_time: Optional requested delivery time
            
        Returns:
            Order: The created order object
            
        Raises:
            ValidationError: If validation fails (including daily limit)
        """
        session = get_session()
        
        try:
            # Verify user exists
            user = self.get_user_info(user_id, session)
            
            # Validate delivery address
            delivery_address = order_validator.validate_delivery_address(delivery_address)
            
            # Validate delivery time if provided
            if requested_delivery_time:
                requested_delivery_time = order_validator.validate_delivery_time(
                    requested_delivery_time, session
                )
            
            # Validate pizza items
            validated_items = order_validator.validate_pizza_items(pizza_items, session)
            
            # CRITICAL: Validate against 2-pizza daily limit
            daily_limit_validator.validate_order_quantity(user_id, pizza_items, session)
            
            # Calculate totals
            subtotal = sum(item['unit_price'] * item['quantity'] for item in validated_items)
            delivery_fee = self._calculate_delivery_fee(subtotal, delivery_address)
            total = subtotal + delivery_fee
            
            # Create the order
            order = Order(
                user_id=user_id,
                status=OrderStatus.PENDING.value,
                delivery_address=delivery_address,
                delivery_phone=delivery_phone or user.phone,
                delivery_instructions=delivery_instructions,
                requested_delivery_time=requested_delivery_time,
                subtotal=subtotal,
                delivery_fee=delivery_fee,
                total_amount=total,
                order_date=date.today()
            )
            session.add(order)
            session.flush()  # Get the order ID
            
            # Create order items
            for item in validated_items:
                order_item = OrderItem(
                    order_id=order.id,
                    pizza_id=item['pizza_id'],
                    quantity=item['quantity'],
                    unit_price=item['unit_price'],
                    notes=item.get('notes', '')
                )
                session.add(order_item)
            
            session.commit()
            session.refresh(order)
            
            return order
            
        except Exception as e:
            session.rollback()
            raise
        finally:
            session.close()
    
    def get_order(self, order_id, user_id=None):
        """
        Get an order by ID, optionally filtered by user.
        
        Args:
            order_id: The order ID
            user_id: Optional user ID for authorization
            
        Returns:
            Order: The order object
        """
        session = get_session()
        
        try:
            query = session.query(Order).filter(Order.id == order_id)
            
            if user_id:
                query = query.filter(Order.user_id == user_id)
            
            order = query.first()
            
            if not order:
                raise ValidationError(f"Order not found: {order_id}", error_code="ORDER_NOT_FOUND")
            
            return order
            
        finally:
            session.close()
    
    def get_user_orders(self, user_id, include_cancelled=False):
        """
        Get all orders for a user.
        
        Args:
            user_id: The user's ID
            include_cancelled: Whether to include cancelled orders
            
        Returns:
            list: List of Order objects
        """
        session = get_session()
        
        try:
            query = session.query(Order).filter(Order.user_id == user_id)
            
            if not include_cancelled:
                query = query.filter(Order.status != OrderStatus.CANCELLED.value)
            
            orders = query.order_by(Order.created_at.desc()).all()
            return orders
            
        finally:
            session.close()
    
    def get_user_daily_summary(self, user_id):
        """
        Get a summary of the user's pizza orders for today.
        Useful for checking remaining limit before ordering.
        
        Args:
            user_id: The user's ID
            
        Returns:
            dict: Summary with counts and remaining pizzas
        """
        session = get_session()
        
        try:
            current_count = daily_limit_validator.get_user_pizza_count_today(user_id, session)
            
            return {
                'user_id': user_id,
                'date': date.today().isoformat(),
                'pizzas_ordered_today': current_count,
                'pizzas_remaining': self.daily_limit - current_count,
                'daily_limit': self.daily_limit,
                'can_order': current_count < self.daily_limit
            }
            
        finally:
            session.close()
    
    def cancel_order(self, order_id, user_id):
        """
        Cancel an order.
        Only pending orders can be cancelled.
        
        Args:
            order_id: The order ID
            user_id: The user's ID (for authorization)
            
        Returns:
            Order: The cancelled order
        """
        session = get_session()
        
        try:
            order = self.get_order(order_id, user_id)
            
            if order.status != OrderStatus.PENDING.value:
                raise ValidationError(
                    f"Cannot cancel order with status: {order.status}",
                    error_code="INVALID_STATUS"
                )
            
            order.status = OrderStatus.CANCELLED.value
            session.commit()
            session.refresh(order)
            
            return order
            
        except Exception as e:
            session.rollback()
            raise
        finally:
            session.close()
    
    def update_order_status(self, order_id, new_status):
        """
        Update order status (for admin/delivery staff use).
        
        Args:
            order_id: The order ID
            new_status: The new status
            
        Returns:
            Order: The updated order
        """
        session = get_session()
        
        try:
            # Validate status
            try:
                new_status = OrderStatus(new_status)
            except ValueError:
                raise ValidationError(
                    f"Invalid status: {new_status}",
                    error_code="INVALID_STATUS"
                )
            
            order = session.query(Order).filter(Order.id == order_id).first()
            
            if not order:
                raise ValidationError(f"Order not found: {order_id}", error_code="ORDER_NOT_FOUND")
            
            order.status = new_status.value
            session.commit()
            session.refresh(order)
            
            return order
            
        except Exception as e:
            session.rollback()
            raise
        finally:
            session.close()
    
    def _calculate_delivery_fee(self, subtotal, delivery_address):
        """
        Calculate delivery fee based on order and address.
        Free delivery for orders over $50.
        
        Args:
            subtotal: Order subtotal
            delivery_address: Delivery address (for distance calculation if needed)
            
        Returns:
            float: Delivery fee
        """
        # Free delivery for orders over $50
        if subtotal >= 50.00:
            return 0.00
        
        # Standard delivery fee for smaller orders
        return 5.00
    
    def estimate_delivery_time(self, order_id):
        """
        Estimate when an order will be delivered.
        
        Args:
            order_id: The order ID
            
        Returns:
            dict: Estimated times
        """
        order = self.get_order(order_id)
        
        now = datetime.utcnow()
        prep_time = Config.DELIVERY_PREPARATION_TIME_MINUTES
        
        # If a specific time was requested
        if order.requested_delivery_time:
            estimated_delivery = order.requested_delivery_time
        else:
            # Calculate based on preparation time
            estimated_delivery = now + timedelta(minutes=prep_time + 15)  # +15 for delivery
        
        return {
            'order_id': order_id,
            'status': order.status,
            'requested_time': order.requested_delivery_time.isoformat() if order.requested_delivery_time else None,
            'estimated_delivery': estimated_delivery.isoformat(),
            'estimated_minutes': int((estimated_delivery - now).total_seconds() / 60)
        }


# Create singleton instance
order_service = OrderService()
