"""
Validation Service for Pizza Ordering Business Rules
Focus on the 3-pizza daily limit per user
"""
from datetime import date, datetime, timedelta
from sqlalchemy import func, and_
from database import get_session
from models import Order, OrderItem, Pizza, OrderStatus
from config import Config


class ValidationError(Exception):
    """Custom exception for validation errors"""
    def __init__(self, message, error_code=None):
        self.message = message
        self.error_code = error_code
        super().__init__(self.message)


class DailyLimitValidator:
    """
    Validates the 3-pizza daily limit per user.
    This is the KEY business rule for your delivery business.
    """
    
    def __init__(self):
        self.max_pizzas_per_day = Config.MAX_PIZZAS_PER_USER_PER_DAY
    
    def get_user_pizza_count_today(self, user_id, session=None):
        """
        Get the total number of pizzas a user has ordered today.
        
        Args:
            user_id: The user's ID
            session: Optional database session
            
        Returns:
            int: Total pizzas ordered today
        """
        should_close_session = session is None
        if session is None:
            session = get_session()
        
        try:
            today = date.today()
            
            # Query to get total pizzas ordered today by this user
            # We sum the quantities of all order items from today's orders
            result = session.query(
                func.coalesce(func.sum(OrderItem.quantity), 0)
            ).join(
                Order, Order.id == OrderItem.order_id
            ).filter(
                and_(
                    Order.user_id == user_id,
                    Order.order_date == today,
                    Order.status.notin_([OrderStatus.CANCELLED.value])
                )
            ).scalar()
            
            return int(result) if result else 0
            
        finally:
            if should_close_session:
                session.close()
    
    def can_user_order_pizzas(self, user_id, requested_quantity, session=None):
        """
        Check if a user can order the specified quantity of pizzas.
        
        Args:
            user_id: The user's ID
            requested_quantity: Number of pizzas they want to order
            session: Optional database session
            
        Returns:
            tuple: (can_order: bool, current_count: int, remaining: int, message: str)
        """
        current_count = self.get_user_pizza_count_today(user_id, session)
        remaining = max(0, self.max_pizzas_per_day - current_count)
        
        if requested_quantity <= remaining:
            return True, current_count, remaining, f"You can order up to {remaining} more pizza(s) today."
        else:
            return False, current_count, remaining, (
                f"Daily limit exceeded. You have {remaining} pizza(s) remaining today. "
                f"Requested: {requested_quantity}, Limit: {self.max_pizzas_per_day} pizzas per day."
            )
    
    def validate_order_quantity(self, user_id, pizza_items, session=None):
        """
        Validate an entire order's pizza quantity against the daily limit.
        This is the main validation method to call before creating an order.
        
        Args:
            user_id: The user's ID
            pizza_items: List of dicts with 'pizza_id' and 'quantity'
            session: Optional database session
            
        Returns:
            dict: Validation result with details
            
        Raises:
            ValidationError: If validation fails
        """
        should_close_session = session is None
        if session is None:
            session = get_session()
        
        try:
            # Calculate total pizzas requested
            total_requested = sum(item.get('quantity', 1) for item in pizza_items)
            
            # Get current count
            current_count = self.get_user_pizza_count_today(user_id, session)
            new_total = current_count + total_requested
            remaining = max(0, self.max_pizzas_per_day - current_count)
            
            # Check if this would exceed the limit
            if new_total > self.max_pizzas_per_day:
                raise ValidationError(
                    f"Order would exceed daily limit. "
                    f"Current: {current_count}, Requested: {total_requested}, "
                    f"Limit: {self.max_pizzas_per_day} pizzas/day. "
                    f"You can order {remaining} more pizza(s) today.",
                    error_code="DAILY_LIMIT_EXCEEDED"
                )
            
            # Validation passed
            return {
                'valid': True,
                'current_count': current_count,
                'requested': total_requested,
                'new_total': new_total,
                'remaining_after': self.max_pizzas_per_day - new_total,
                'message': f"Order valid. You will have {self.max_pizzas_per_day - new_total} pizza(s) remaining today."
            }
            
        finally:
            if should_close_session:
                session.close()


class OrderValidator:
    """Validates order-related data"""
    
    @staticmethod
    def validate_delivery_address(address):
        """Validate delivery address"""
        if not address or not address.strip():
            raise ValidationError("Delivery address is required", error_code="MISSING_ADDRESS")
        
        if len(address) < 10:
            raise ValidationError(
                "Please provide a complete delivery address",
                error_code="INCOMPLETE_ADDRESS"
            )
        
        return address.strip()
    
    @staticmethod
    def validate_delivery_time(requested_time, session=None):
        """Validate requested delivery time"""
        if not requested_time:
            return None  # No specific time requested
        
        # Parse the datetime if it's a string
        if isinstance(requested_time, str):
            try:
                requested_time = datetime.fromisoformat(requested_time.replace('Z', '+00:00'))
            except ValueError:
                raise ValidationError(
                    "Invalid datetime format. Use ISO format (YYYY-MM-DDTHH:MM:SS)",
                    error_code="INVALID_DATETIME"
                )
        
        # Check if time is in the future
        min_time = datetime.utcnow() + timedelta(minutes=Config.DELIVERY_PREPARATION_TIME_MINUTES)
        if requested_time < min_time:
            raise ValidationError(
                f"Delivery time must be at least {Config.DELIVERY_PREPARATION_TIME_MINUTES} minutes from now",
                error_code="TIME_TOO_SOON"
            )
        
        # Check if within delivery hours
        hour = requested_time.hour
        min_hour, max_hour = Config.DELIVERY_AVAILABLE_HOURS
        if hour < min_hour or hour >= max_hour:
            raise ValidationError(
                f"Delivery is only available between {min_hour}:00 and {max_hour}:00",
                error_code="OUTSIDE_DELIVERY_HOURS"
            )
        
        return requested_time
    
    @staticmethod
    def validate_pizza_items(items, session=None):
        """Validate pizza items in an order"""
        should_close_session = session is None
        if session is None:
            session = get_session()
        
        try:
            if not items or len(items) == 0:
                raise ValidationError("Order must contain at least one pizza", error_code="EMPTY_ORDER")
            
            validated_items = []
            for idx, item in enumerate(items):
                # Validate structure
                if 'pizza_id' not in item:
                    raise ValidationError(
                        f"Item {idx + 1}: Missing pizza_id",
                        error_code="MISSING_PIZZA_ID"
                    )
                
                quantity = item.get('quantity', 1)
                if not isinstance(quantity, int) or quantity < 1:
                    raise ValidationError(
                        f"Item {idx + 1}: Quantity must be a positive integer",
                        error_code="INVALID_QUANTITY"
                    )
                
                # Check pizza exists and is available
                pizza = session.query(Pizza).filter(
                    Pizza.id == item['pizza_id']
                ).first()
                
                if not pizza:
                    raise ValidationError(
                        f"Item {idx + 1}: Pizza ID {item['pizza_id']} not found",
                        error_code="PIZZA_NOT_FOUND"
                    )
                
                if not pizza.is_available:
                    raise ValidationError(
                        f"Item {idx + 1}: {pizza.name} is currently unavailable",
                        error_code="PIZZA_UNAVAILABLE"
                    )
                
                validated_items.append({
                    'pizza_id': item['pizza_id'],
                    'quantity': quantity,
                    'unit_price': pizza.price,
                    'notes': item.get('notes', ''),
                    'pizza_name': pizza.name
                })
            
            return validated_items
            
        finally:
            if should_close_session:
                session.close()


# Create singleton instances
daily_limit_validator = DailyLimitValidator()
order_validator = OrderValidator()
