"""
Database Initialization Script
Seeds the database with sample data for testing
"""
from datetime import datetime, date
from database import get_session, init_db
from models import User, Pizza, Order, OrderItem, OrderStatus


def seed_database():
    """Seed the database with sample data"""
    session = get_session()
    
    try:
        # Check if already seeded
        existing_pizzas = session.query(Pizza).count()
        if existing_pizzas > 0:
            print("Database already seeded. Skipping...")
            return
        
        print("Seeding database with sample data...")
        
        # Create sample pizzas
        pizzas = [
            Pizza(
                name="Margherita Classic",
                description="Fresh tomatoes, mozzarella, basil, olive oil",
                price=12.99,
                is_available=1
            ),
            Pizza(
                name="Pepperoni Supreme",
                description="Classic pepperoni, mozzarella, tomato sauce",
                price=14.99,
                is_available=1
            ),
            Pizza(
                name="Veggie Delight",
                description="Bell peppers, mushrooms, onions, olives, tomatoes",
                price=13.99,
                is_available=1
            ),
            Pizza(
                name="Meat Lovers",
                description="Pepperoni, Italian sausage, bacon, ham",
                price=16.99,
                is_available=1
            ),
            Pizza(
                name="BBQ Chicken",
                description="Grilled chicken, BBQ sauce, red onions, cilantro",
                price=15.99,
                is_available=1
            ),
            Pizza(
                name="Hawaiian Paradise",
                description="Ham, pineapple, mozzarella, tomato sauce",
                price=14.99,
                is_available=1
            ),
            Pizza(
                name="Four Cheese",
                description="Mozzarella, parmesan, gorgonzola, ricotta",
                price=15.99,
                is_available=1
            ),
            Pizza(
                name="Buffalo Chicken",
                description="Spicy buffalo chicken, blue cheese, celery",
                price=15.99,
                is_available=0  # Temporarily unavailable
            ),
        ]
        
        for pizza in pizzas:
            session.add(pizza)
        
        # Create sample users
        users = [
            User(
                email="john@example.com",
                name="John Doe",
                phone="555-0101",
                default_delivery_address="123 Main St, Apt 4B, New York, NY 10001"
            ),
            User(
                email="jane@example.com",
                name="Jane Smith",
                phone="555-0102",
                default_delivery_address="456 Oak Ave, Suite 100, Brooklyn, NY 11201"
            ),
            User(
                email="bob@example.com",
                name="Bob Wilson",
                phone="555-0103",
                default_delivery_address="789 Pine Rd, Queens, NY 11375"
            ),
        ]
        
        for user in users:
            session.add(user)
        
        session.commit()
        
        print(f"✓ Created {len(pizzas)} pizzas")
        print(f"✓ Created {len(users)} users")
        
        # Create a sample order for testing daily limit
        # (This demonstrates that the system tracks orders by date)
        print("\nCreating sample orders for daily limit testing...")
        
        # Order 1: John's first order today
        order1 = Order(
            user_id=1,
            status=OrderStatus.DELIVERED.value,
            delivery_address="123 Main St, Apt 4B, New York, NY 10001",
            delivery_phone="555-0101",
            delivery_instructions="Leave at door",
            subtotal=27.98,
            delivery_fee=5.00,
            total_amount=32.98,
            order_date=date.today()
        )
        session.add(order1)
        session.flush()
        
        # Add items to order 1
        item1 = OrderItem(
            order_id=order1.id,
            pizza_id=1,  # Margherita
            quantity=1,
            unit_price=12.99
        )
        item2 = OrderItem(
            order_id=order1.id,
            pizza_id=2,  # Pepperoni
            quantity=1,
            unit_price=14.99
        )
        session.add(item1)
        session.add(item2)
        
        session.commit()
        print(f"✓ Created sample order (John ordered 2 pizzas today)")
        print("\nSample data seeded successfully!")
        print("\nTo test the 2-pizza daily limit:")
        print("  - John has already ordered 2 pizzas today")
        print("  - Try creating an order for John - it should be rejected")
        print("  - Jane and Bob can still order (0 pizzas today)")
        
    except Exception as e:
        session.rollback()
        print(f"Error seeding database: {e}")
        raise
    finally:
        session.close()


def reset_database():
    """Drop all tables and recreate"""
    from database import Base, engine
    
    print("WARNING: This will delete all data!")
    confirmation = input("Type 'yes' to continue: ")
    
    if confirmation.lower() == 'yes':
        print("Dropping all tables...")
        Base.metadata.drop_all(engine)
        print("Creating tables...")
        init_db()
        print("Database reset complete!")
        seed_database()
    else:
        print("Cancelled.")


if __name__ == '__main__':
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] == '--reset':
        reset_database()
    else:
        init_db()
        seed_database()
