"""
Database Models for Pizza Ordering System
"""
from datetime import datetime, date
from sqlalchemy import Column, Integer, String, Float, DateTime, Date, ForeignKey, Text, Enum
from sqlalchemy.orm import relationship
from database import Base
import enum


class OrderStatus(enum.Enum):
    """Order status enumeration"""
    PENDING = "pending"
    CONFIRMED = "confirmed"
    PREPARING = "preparing"
    OUT_FOR_DELIVERY = "out_for_delivery"
    DELIVERED = "delivered"
    CANCELLED = "cancelled"


class User(Base):
    """User model for customers"""
    __tablename__ = 'users'

    id = Column(Integer, primary_key=True)
    email = Column(String(255), unique=True, nullable=False, index=True)
    name = Column(String(255), nullable=False)
    phone = Column(String(20), nullable=False)
    default_delivery_address = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    orders = relationship("Order", back_populates="user", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<User {self.email}>"

    def to_dict(self):
        """Convert user to dictionary"""
        return {
            'id': self.id,
            'email': self.email,
            'name': self.name,
            'phone': self.phone,
            'default_delivery_address': self.default_delivery_address,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }


class Pizza(Base):
    """Pizza/menu item model"""
    __tablename__ = 'pizzas'

    id = Column(Integer, primary_key=True)
    name = Column(String(100), nullable=False)
    description = Column(Text, nullable=True)
    price = Column(Float, nullable=False)
    is_available = Column(Integer, default=1)  # 1 = available, 0 = unavailable
    image_url = Column(String(500), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    order_items = relationship("OrderItem", back_populates="pizza")

    def __repr__(self):
        return f"<Pizza {self.name} - ${self.price}>"

    def to_dict(self):
        """Convert pizza to dictionary"""
        return {
            'id': self.id,
            'name': self.name,
            'description': self.description,
            'price': self.price,
            'is_available': bool(self.is_available),
            'image_url': self.image_url
        }


class Order(Base):
    """Order model with delivery information"""
    __tablename__ = 'orders'

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey('users.id'), nullable=False, index=True)
    status = Column(String(20), default=OrderStatus.PENDING.value)
    
    # Delivery information
    delivery_address = Column(Text, nullable=False)
    delivery_phone = Column(String(20), nullable=True)
    delivery_instructions = Column(Text, nullable=True)  # Gate code, landmarks, etc.
    requested_delivery_time = Column(DateTime, nullable=True)
    
    # Order totals
    subtotal = Column(Float, nullable=False, default=0.0)
    delivery_fee = Column(Float, default=0.0)
    total_amount = Column(Float, nullable=False, default=0.0)
    
    # Timestamps
    order_date = Column(Date, default=date.today, index=True)  # For daily limit tracking
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    user = relationship("User", back_populates="orders")
    order_items = relationship("OrderItem", back_populates="order", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Order {self.id} - User {self.user_id} - {self.status}>"

    def to_dict(self, include_items=True):
        """Convert order to dictionary"""
        data = {
            'id': self.id,
            'user_id': self.user_id,
            'status': self.status,
            'delivery_address': self.delivery_address,
            'delivery_phone': self.delivery_phone,
            'delivery_instructions': self.delivery_instructions,
            'requested_delivery_time': self.requested_delivery_time.isoformat() if self.requested_delivery_time else None,
            'subtotal': self.subtotal,
            'delivery_fee': self.delivery_fee,
            'total_amount': self.total_amount,
            'order_date': self.order_date.isoformat() if self.order_date else None,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }
        
        if include_items:
            data['items'] = [item.to_dict() for item in self.order_items]
        
        return data

    def get_total_pizza_count(self):
        """Get total number of pizzas in this order"""
        return sum(item.quantity for item in self.order_items)


class OrderItem(Base):
    """Individual items within an order"""
    __tablename__ = 'order_items'

    id = Column(Integer, primary_key=True)
    order_id = Column(Integer, ForeignKey('orders.id'), nullable=False, index=True)
    pizza_id = Column(Integer, ForeignKey('pizzas.id'), nullable=False)
    quantity = Column(Integer, default=1)
    unit_price = Column(Float, nullable=False)  # Price at time of order
    notes = Column(Text, nullable=True)  # Special instructions for this item

    # Relationships
    order = relationship("Order", back_populates="order_items")
    pizza = relationship("Pizza", back_populates="order_items")

    def __repr__(self):
        return f"<OrderItem Pizza {self.pizza_id} x {self.quantity}>"

    def to_dict(self):
        """Convert order item to dictionary"""
        return {
            'id': self.id,
            'order_id': self.order_id,
            'pizza_id': self.pizza_id,
            'pizza_name': self.pizza.name if self.pizza else None,
            'quantity': self.quantity,
            'unit_price': self.unit_price,
            'subtotal': self.unit_price * self.quantity,
            'notes': self.notes
        }

    @property
    def subtotal(self):
        """Calculate subtotal for this item"""
        return self.unit_price * self.quantity
