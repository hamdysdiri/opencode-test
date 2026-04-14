# Pizza Ordering System - Focus on Delivery Business

## Overview
A Python Flask API for pizza ordering with delivery, featuring a **2-pizza daily limit per user**.

## Quick Start

```bash
# Install dependencies
pip install -r requirements.txt

# Initialize database with sample data
python init_db.py

# Run the server
python app.py
```

## API Endpoints

### Health Check
```
GET /api/health
```

### Users
```
POST /api/users           - Create user
GET  /api/users/<id>     - Get user
PUT  /api/users/<id>      - Update user
```

### Pizzas
```
GET  /api/pizzas          - List available pizzas
POST /api/pizzas          - Create pizza (admin)
GET  /api/pizzas/<id>     - Get pizza
```

### Orders
```
POST /api/orders                    - Create order (enforces 2-pizza limit)
GET  /api/orders/<id>              - Get order
GET  /api/users/<id>/orders         - Get user's orders
GET  /api/users/<id>/daily-summary  - Check remaining daily limit
POST /api/orders/<id>/cancel        - Cancel order
```

## Key Feature: 2-Pizza Daily Limit

The system enforces a maximum of **2 pizzas per user per day** for delivery orders.

### Example: Create Order
```json
POST /api/orders
{
    "user_id": 1,
    "delivery_address": "123 Main St, City, ST 12345",
    "pizza_items": [
        {"pizza_id": 1, "quantity": 1},
        {"pizza_id": 2, "quantity": 1}
    ],
    "delivery_phone": "555-1234",
    "delivery_instructions": "Gate code: 1234"
}
```

**Response if under limit:**
```json
{
    "id": 5,
    "status": "pending",
    "total_amount": 27.98,
    ...
}
```

**Response if over limit:**
```json
{
    "error": "Order would exceed daily limit. Current: 2, Requested: 1, Limit: 2 pizzas/day. You can order 0 more pizza(s) today.",
    "error_code": "DAILY_LIMIT_EXCEEDED"
}
```

### Check Daily Limit
```json
GET /api/users/1/daily-summary

Response:
{
    "user_id": 1,
    "date": "2024-01-15",
    "pizzas_ordered_today": 1,
    "pizzas_remaining": 1,
    "daily_limit": 2,
    "can_order": true
}
```

## Database Models

- **User**: Customer information with delivery addresses
- **Pizza**: Menu items with pricing and availability
- **Order**: Delivery orders with address, time, and status
- **OrderItem**: Individual pizza items within an order

## Business Rules

1. **Daily Pizza Limit**: Maximum 2 pizzas per user per day
2. **Delivery Hours**: 10:00 AM to 10:00 PM
3. **Minimum Order**: None (but delivery fee applies for orders under $50)
4. **Free Delivery**: Orders over $50 get free delivery

## Testing the Daily Limit

Sample data includes:
- **John**: Has ordered 2 pizzas today (at limit)
- **Jane**: 0 pizzas ordered today (can order)
- **Bob**: 0 pizzas ordered today (can order)

Try creating an order for John - it will be rejected with the daily limit error!
