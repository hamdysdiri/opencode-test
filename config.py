"""
Pizza Ordering System Configuration
"""
import os

class Config:
    """Base configuration"""
    BASE_DIR = os.path.abspath(os.path.dirname(__file__))
    DATABASE_PATH = os.path.join(BASE_DIR, 'pizza_orders.db')
    SQLALCHEMY_DATABASE_URI = f'sqlite:///{DATABASE_PATH}'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    # Pizza ordering business rules
    MAX_PIZZAS_PER_USER_PER_DAY = 3
    ORDER_MINIMUM_AMOUNT = 10.00
    
    # Delivery settings
    DELIVERY_AVAILABLE_HOURS = (10, 22)  # 10 AM to 10 PM
    DELIVERY_PREPARATION_TIME_MINUTES = 30
