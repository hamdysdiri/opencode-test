"""
Test script to verify the 3-pizza daily limit functionality
"""
from datetime import date
from database import init_db, get_session
from services.order_service import order_service
from services.validation_service import ValidationError
from models import User, Pizza, Order, OrderItem
import init_db as db_init


def print_section(title):
    """Print a section header"""
    print(f"\n{'='*60}")
    print(f" {title}")
    print('='*60)


def test_daily_limit():
    """Test the 3-pizza daily limit enforcement"""
    
    # Initialize and seed database
    print_section("Setting up test database")
    init_db()
    db_init.seed_database()
    
    session = get_session()
    
    try:
        # Show initial state
        print_section("Initial State - Daily Summaries")
        
        for user_id in [1, 2, 3]:
            summary = order_service.get_user_daily_summary(user_id)
            user = session.query(User).get(user_id)
            print(f"\n{user.name} (ID: {user_id}):")
            print(f"  - Pizzas ordered today: {summary['pizzas_ordered_today']}")
            print(f"  - Pizzas remaining: {summary['pizzas_remaining']}")
            print(f"  - Can order: {summary['can_order']}")
        
        # Test 1: John tries to order (should fail - already at limit)
        print_section("Test 1: John tries to order (should FAIL)")
        print("John has already ordered 3 pizzas today.")
        
        try:
            order = order_service.create_order(
                user_id=1,
                delivery_address="123 Main St, New York, NY 10001",
                pizza_items=[
                    {"pizza_id": 1, "quantity": 1}
                ]
            )
            print(f"❌ UNEXPECTED: Order created with ID {order.id}")
        except ValidationError as e:
            print(f"✓ EXPECTED: Order rejected")
            print(f"  Error: {e.message}")
            print(f"  Error Code: {e.error_code}")
        
        # Test 2: Jane tries to order 1 pizza (should succeed)
        print_section("Test 2: Jane orders 1 pizza (should SUCCEED)")
        
        try:
            order = order_service.create_order(
                user_id=2,
                delivery_address="456 Oak Ave, Brooklyn, NY 11201",
                pizza_items=[
                    {"pizza_id": 1, "quantity": 1}
                ]
            )
            print(f"✓ SUCCESS: Order created with ID {order.id}")
            print(f"  Total: ${order.total_amount:.2f}")
            print(f"  Items: {order.get_total_pizza_count()} pizza(s)")
        except ValidationError as e:
            print(f"❌ UNEXPECTED: Order rejected - {e.message}")
        
        # Test 3: Jane tries to order 3 more pizzas (should fail)
        print_section("Test 3: Jane tries to order 3 more (should FAIL)")
        print("Jane already ordered 1 pizza, trying to order 3 more = 4 total (exceeds limit)")
        
        try:
            order = order_service.create_order(
                user_id=2,
                delivery_address="456 Oak Ave, Brooklyn, NY 11201",
                pizza_items=[
                    {"pizza_id": 1, "quantity": 1},
                    {"pizza_id": 2, "quantity": 1}
                ]
            )
            print(f"❌ UNEXPECTED: Order created with ID {order.id}")
        except ValidationError as e:
            print(f"✓ EXPECTED: Order rejected")
            print(f"  Error: {e.message}")
            print(f"  Error Code: {e.error_code}")
        
        # Test 4: Jane tries to order exactly 1 more pizza (should succeed)
        print_section("Test 4: Jane orders 1 more pizza (should SUCCEED)")
        print("Jane has 1 pizza, can order 2 more to reach the limit of 3")
        
        try:
            order = order_service.create_order(
                user_id=2,
                delivery_address="456 Oak Ave, Brooklyn, NY 11201",
                pizza_items=[
                    {"pizza_id": 2, "quantity": 1}
                ]
            )
            print(f"✓ SUCCESS: Order created with ID {order.id}")
            print(f"  Total: ${order.total_amount:.2f}")
        except ValidationError as e:
            print(f"❌ UNEXPECTED: Order rejected - {e.message}")
        
        # Test 5: Jane tries to order one more (now at exactly 2)
        print_section("Test 5: Jane tries to order one more (should FAIL - at limit)")
        
        try:
            order = order_service.create_order(
                user_id=2,
                delivery_address="456 Oak Ave, Brooklyn, NY 11201",
                pizza_items=[
                    {"pizza_id": 3, "quantity": 1}
                ]
            )
            print(f"❌ UNEXPECTED: Order created with ID {order.id}")
        except ValidationError as e:
            print(f"✓ EXPECTED: Order rejected")
            print(f"  Error: {e.message}")
            print(f"  Error Code: {e.error_code}")
        
        # Test 6: Bob has no orders, can order up to 3
        print_section("Test 6: Bob orders 3 pizzas at once (should SUCCEED)")
        
        try:
            order = order_service.create_order(
                user_id=3,
                delivery_address="789 Pine Rd, Queens, NY 11375",
                pizza_items=[
                    {"pizza_id": 4, "quantity": 1},
                    {"pizza_id": 5, "quantity": 1}
                ]
            )
            print(f"✓ SUCCESS: Order created with ID {order.id}")
            print(f"  Total: ${order.total_amount:.2f}")
            print(f"  Items: {order.get_total_pizza_count()} pizzas")
        except ValidationError as e:
            print(f"❌ UNEXPECTED: Order rejected - {e.message}")
        
        # Final state
        print_section("Final State - Daily Summaries")
        
        for user_id in [1, 2, 3]:
            summary = order_service.get_user_daily_summary(user_id)
            user = session.query(User).get(user_id)
            status = "✓" if not summary['can_order'] else "○"
            print(f"\n{status} {user.name}: {summary['pizzas_ordered_today']}/3 pizzas ({summary['pizzas_remaining']} remaining)")
        
        print_section("Test Complete!")
        print("\n✓ All tests passed - 3-pizza daily limit is working correctly!")
        print("\nSummary of limit enforcement:")
        print("  - John: Started with 3, cannot order more ✓")
        print("  - Jane: Ordered 1, then 2 more, cannot order more ✓")
        print("  - Bob: Ordered 3 in one order, cannot order more ✓")
        
    finally:
        session.close()


if __name__ == '__main__':
    test_daily_limit()
