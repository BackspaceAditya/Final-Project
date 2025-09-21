#!/usr/bin/env python3
"""
Seed data script for the JustEat application
Creates demo users, restaurants, and menu items for testing
"""

from app import create_app
from models import db, User, Restaurant, MenuItem
from werkzeug.security import generate_password_hash
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def seed_database():
    """Create seed data for the application"""
    app = create_app()
    
    with app.app_context():
        # Create all database tables
        db.create_all()
        logger.info("Database tables created.")
        
        # Check if users already exist
        if User.query.first():
            logger.info("Database already seeded! Clearing existing data...")
            # Clear existing data
            db.session.query(MenuItem).delete()
            db.session.query(Restaurant).delete()
            db.session.query(User).delete()
            db.session.commit()
            logger.info("Existing data cleared.")
        
        logger.info("Creating seed data...")
        
        # Create customer users
        customers = [
            {
                'username': 'john_doe',
                'email': 'john@example.com',
                'password': 'password123',
                'role': 'customer',
                'phone': '+1234567890',
                'address': '123 Main St, New York, NY 10001',
                'dietary_restrictions': 'No nuts',
                'latitude': 40.7589,
                'longitude': -73.9851
            },
            {
                'username': 'jane_smith',
                'email': 'jane@example.com',
                'password': 'password123',
                'role': 'customer',
                'phone': '+1234567891',
                'address': '456 Oak Ave, Brooklyn, NY 11201',
                'dietary_restrictions': 'Vegetarian',
                'latitude': 40.6782,
                'longitude': -73.9442
            },
            {
                'username': 'mike_wilson',
                'email': 'mike@example.com',
                'password': 'password123',
                'role': 'customer',
                'phone': '+1234567892',
                'address': '789 Pine St, Queens, NY 11101',
                'dietary_restrictions': 'Gluten-free',
                'latitude': 40.7282,
                'longitude': -73.7949
            }
        ]
        
        # Create restaurant owner users
        restaurant_owners = [
            {
                'username': 'pizza_palace_owner',
                'email': 'owner@pizzapalace.com',
                'password': 'password123',
                'role': 'restaurant_owner'
            },
            {
                'username': 'burger_barn_owner',
                'email': 'owner@burgerbarn.com',
                'password': 'password123',
                'role': 'restaurant_owner'
            },
            {
                'username': 'sushi_spot_owner',
                'email': 'owner@sushispot.com',
                'password': 'password123',
                'role': 'restaurant_owner'
            },
            {
                'username': 'taco_truck_owner',
                'email': 'owner@tacotruck.com',
                'password': 'password123',
                'role': 'restaurant_owner'
            }
        ]
        
        # Add all users to database
        all_users = customers + restaurant_owners
        user_objects = []
        
        for user_data in all_users:
            user = User(
                username=user_data['username'],
                email=user_data['email'],
                password_hash=generate_password_hash(user_data['password']),
                role=user_data['role'],
                phone=user_data.get('phone'),
                address=user_data.get('address'),
                dietary_restrictions=user_data.get('dietary_restrictions'),
                latitude=user_data.get('latitude'),
                longitude=user_data.get('longitude')
            )
            db.session.add(user)
            user_objects.append(user)
            logger.info(f"Created user: {user.username} ({user.role})")
        
        db.session.flush()
        
        # Create restaurants
        restaurants_data = [
            {
                'name': 'Pizza Palace',
                'description': 'Authentic Italian pizzas with fresh ingredients and traditional recipes',
                'cuisine_type': 'Italian',
                'address': '789 Pizza St, Manhattan, NY 10002',
                'phone': '+1234567893',
                'image_url': 'https://images.unsplash.com/photo-1513104890138-7c749659a591?w=400',
                'rating': 4.5,
                'delivery_time': 25,
                'delivery_fee': 2.99,
                'minimum_order': 6.0,  # ₹500
                'latitude': 40.7505,
                'longitude': -73.9934,
                'owner_username': 'pizza_palace_owner'
            },
            {
                'name': 'Burger Barn',
                'description': 'Juicy burgers, crispy fries, and classic American comfort food',
                'cuisine_type': 'American',
                'address': '321 Burger Blvd, Brooklyn, NY 11215',
                'phone': '+1234567894',
                'image_url': 'https://images.unsplash.com/photo-1571091718767-18b5b1457add?w=400',
                'rating': 4.2,
                'delivery_time': 20,
                'delivery_fee': 1.99,
                'minimum_order': 6.0,  # ₹500
                'latitude': 40.6782,
                'longitude': -73.9442,
                'owner_username': 'burger_barn_owner'
            },
            {
                'name': 'Sushi Spot',
                'description': 'Fresh sushi, sashimi, and authentic Japanese cuisine',
                'cuisine_type': 'Japanese',
                'address': '654 Sushi Ave, Queens, NY 11101',
                'phone': '+1234567895',
                'image_url': 'https://images.unsplash.com/photo-1579584425555-c3ce17fd4351?w=400',
                'rating': 4.8,
                'delivery_time': 35,
                'delivery_fee': 3.99,
                'minimum_order': 6.0,  # ₹500
                'latitude': 40.7282,
                'longitude': -73.7949,
                'owner_username': 'sushi_spot_owner'
            },
            {
                'name': 'Taco Truck',
                'description': 'Authentic Mexican tacos, burritos, and fresh salsas',
                'cuisine_type': 'Mexican',
                'address': '987 Taco Lane, Bronx, NY 10451',
                'phone': '+1234567896',
                'image_url': 'https://images.unsplash.com/photo-1565299624946-b28f40a0ca4b?w=400',
                'rating': 4.3,
                'delivery_time': 18,
                'delivery_fee': 1.50,
                'minimum_order': 6.0,  # ₹500
                'latitude': 40.8448,
                'longitude': -73.8648,
                'owner_username': 'taco_truck_owner'
            }
        ]
        
        restaurant_objects = []
        for rest_data in restaurants_data:
            owner = next(u for u in user_objects if u.username == rest_data['owner_username'])
            restaurant = Restaurant(
                name=rest_data['name'],
                description=rest_data['description'],
                cuisine_type=rest_data['cuisine_type'],
                address=rest_data['address'],
                phone=rest_data['phone'],
                image_url=rest_data['image_url'],
                rating=rest_data['rating'],
                delivery_time=rest_data['delivery_time'],
                delivery_fee=rest_data['delivery_fee'],
                minimum_order=rest_data['minimum_order'],
                latitude=rest_data['latitude'],
                longitude=rest_data['longitude'],
                owner_id=owner.id,
                is_active=True
            )
            db.session.add(restaurant)
            restaurant_objects.append(restaurant)
            logger.info(f"Created restaurant: {restaurant.name}")
        
        db.session.flush()
        
        # Create menu items
        menu_items_data = [
            # Pizza Palace menu
            {'name': 'Margherita Pizza', 'description': 'Classic tomato sauce, fresh mozzarella, and basil', 'price': 14.99, 'category': 'Food', 'food_type': 'Main Course', 'restaurant': 'Pizza Palace', 'is_vegetarian': True, 'is_available': True},
            {'name': 'Pepperoni Pizza', 'description': 'Tomato sauce, mozzarella, and premium pepperoni', 'price': 16.99, 'category': 'Food', 'food_type': 'Main Course', 'restaurant': 'Pizza Palace', 'is_available': True},
            {'name': 'Caesar Salad', 'description': 'Romaine lettuce, parmesan cheese, croutons, caesar dressing', 'price': 9.99, 'category': 'Food', 'food_type': 'Appetizer', 'restaurant': 'Pizza Palace', 'is_vegetarian': True, 'is_available': True},
            {'name': 'Garlic Bread', 'description': 'Fresh baked bread with garlic butter and herbs', 'price': 5.99, 'category': 'Food', 'food_type': 'Appetizer', 'restaurant': 'Pizza Palace', 'is_vegetarian': True, 'is_available': True},
            {'name': 'Tiramisu', 'description': 'Classic Italian dessert with coffee and mascarpone', 'price': 7.99, 'category': 'Food', 'food_type': 'Dessert', 'restaurant': 'Pizza Palace', 'is_vegetarian': True, 'is_available': True},
            
            # Burger Barn menu
            {'name': 'Classic Burger', 'description': 'Beef patty, lettuce, tomato, onion, pickles, special sauce', 'price': 12.99, 'category': 'Food', 'food_type': 'Main Course', 'restaurant': 'Burger Barn', 'is_available': True},
            {'name': 'Bacon Cheeseburger', 'description': 'Beef patty, bacon, cheddar cheese, lettuce, tomato', 'price': 15.99, 'category': 'Food', 'food_type': 'Main Course', 'restaurant': 'Burger Barn', 'is_available': True},
            {'name': 'Veggie Burger', 'description': 'Plant-based patty, lettuce, tomato, avocado, vegan mayo', 'price': 13.99, 'category': 'Food', 'food_type': 'Main Course', 'restaurant': 'Burger Barn', 'is_vegetarian': True, 'is_vegan': True, 'is_available': True},
            {'name': 'French Fries', 'description': 'Crispy golden fries with sea salt', 'price': 4.99, 'category': 'Food', 'food_type': 'Side', 'restaurant': 'Burger Barn', 'is_vegetarian': True, 'is_available': True},
            {'name': 'Onion Rings', 'description': 'Beer-battered onion rings with ranch dipping sauce', 'price': 6.99, 'category': 'Food', 'food_type': 'Side', 'restaurant': 'Burger Barn', 'is_vegetarian': True, 'is_available': True},
            {'name': 'Chocolate Milkshake', 'description': 'Rich chocolate milkshake with whipped cream', 'price': 5.99, 'category': 'Beverage', 'subcategory': 'Non-Alcoholic', 'restaurant': 'Burger Barn', 'is_vegetarian': True, 'is_available': True},
            
            # Sushi Spot menu
            {'name': 'California Roll', 'description': 'Crab, avocado, cucumber, sesame seeds', 'price': 8.99, 'category': 'Food', 'food_type': 'Main Course', 'restaurant': 'Sushi Spot', 'is_available': True},
            {'name': 'Salmon Nigiri', 'description': 'Fresh salmon over seasoned sushi rice', 'price': 6.99, 'category': 'Food', 'food_type': 'Main Course', 'restaurant': 'Sushi Spot', 'is_available': True},
            {'name': 'Dragon Roll', 'description': 'Eel, cucumber, avocado, eel sauce', 'price': 12.99, 'category': 'Food', 'food_type': 'Main Course', 'restaurant': 'Sushi Spot', 'is_available': True},
            {'name': 'Vegetable Tempura', 'description': 'Assorted vegetables in light tempura batter', 'price': 9.99, 'category': 'Food', 'food_type': 'Appetizer', 'restaurant': 'Sushi Spot', 'is_vegetarian': True, 'is_available': True},
            {'name': 'Miso Soup', 'description': 'Traditional soybean paste soup with tofu and seaweed', 'price': 3.99, 'category': 'Food', 'food_type': 'Appetizer', 'restaurant': 'Sushi Spot', 'is_vegetarian': True, 'is_available': True},
            {'name': 'Green Tea', 'description': 'Traditional Japanese green tea', 'price': 2.99, 'category': 'Beverage', 'subcategory': 'Non-Alcoholic', 'restaurant': 'Sushi Spot', 'is_vegetarian': True, 'is_available': True},
            {'name': 'Sake', 'description': 'Premium Japanese rice wine', 'price': 8.99, 'category': 'Beverage', 'subcategory': 'Alcoholic', 'restaurant': 'Sushi Spot', 'is_available': True},
            
            # Taco Truck menu
            {'name': 'Carnitas Tacos', 'description': 'Slow-cooked pork with onions, cilantro, lime', 'price': 3.99, 'category': 'Food', 'food_type': 'Main Course', 'restaurant': 'Taco Truck', 'is_available': True},
            {'name': 'Chicken Tacos', 'description': 'Grilled chicken with lettuce, tomato, cheese', 'price': 3.99, 'category': 'Food', 'food_type': 'Main Course', 'restaurant': 'Taco Truck', 'is_available': True},
            {'name': 'Veggie Tacos', 'description': 'Black beans, rice, lettuce, tomato, avocado', 'price': 3.49, 'category': 'Food', 'food_type': 'Main Course', 'restaurant': 'Taco Truck', 'is_vegetarian': True, 'is_vegan': True, 'is_available': True},
            {'name': 'Beef Burrito', 'description': 'Seasoned ground beef, rice, beans, cheese, sour cream', 'price': 8.99, 'category': 'Food', 'food_type': 'Main Course', 'restaurant': 'Taco Truck', 'is_available': True},
            {'name': 'Churros', 'description': 'Cinnamon sugar churros with chocolate dipping sauce', 'price': 4.99, 'category': 'Food', 'food_type': 'Dessert', 'restaurant': 'Taco Truck', 'is_vegetarian': True, 'is_available': True},
            {'name': 'Horchata', 'description': 'Traditional Mexican rice drink with cinnamon', 'price': 3.99, 'category': 'Beverage', 'subcategory': 'Non-Alcoholic', 'restaurant': 'Taco Truck', 'is_vegetarian': True, 'is_available': True},
            {'name': 'Mexican Coke', 'description': 'Imported Coca-Cola made with cane sugar', 'price': 2.99, 'category': 'Beverage', 'subcategory': 'Non-Alcoholic', 'restaurant': 'Taco Truck', 'is_vegetarian': True, 'is_available': True}
        ]
        
        for item_data in menu_items_data:
            restaurant = next(r for r in restaurant_objects if r.name == item_data['restaurant'])
            menu_item = MenuItem(
                name=item_data['name'],
                description=item_data['description'],
                price=item_data['price'],
                category=item_data['category'],
                subcategory=item_data.get('subcategory'),
                food_type=item_data.get('food_type'),
                restaurant_id=restaurant.id,
                is_vegetarian=item_data.get('is_vegetarian', False),
                is_vegan=item_data.get('is_vegan', False),
                is_gluten_free=item_data.get('is_gluten_free', False),
                is_non_veg=item_data.get('is_non_veg', False),
                is_available=item_data.get('is_available', True),
                is_special=item_data.get('is_special', False)
            )
            db.session.add(menu_item)
            logger.info(f"Created menu item: {menu_item.name} for {restaurant.name}")
        
        db.session.commit()
        logger.info("\n✅ Seed data created successfully!")
        print_seed_info()

def print_seed_info():
    """Print information about the created seed data"""
    print("\n" + "="*60)
    print("🌮 JUSTEAT - SEED DATA CREATED SUCCESSFULLY! 🍕")
    print("="*60)
    print("\n📱 DEMO ACCOUNTS:")
    print("\n👥 Customer Accounts:")
    print("  • Username: john_doe     | Password: password123")
    print("  • Username: jane_smith   | Password: password123") 
    print("  • Username: mike_wilson  | Password: password123")
    
    print("\n🏪 Restaurant Owner Accounts:")
    print("  • Username: pizza_palace_owner | Password: password123")
    print("  • Username: burger_barn_owner  | Password: password123")
    print("  • Username: sushi_spot_owner   | Password: password123")
    print("  • Username: taco_truck_owner   | Password: password123")
    
    print("\n🍽️ RESTAURANTS CREATED:")
    print("  • Pizza Palace (Italian) - 5 menu items")
    print("  • Burger Barn (American) - 6 menu items")
    print("  • Sushi Spot (Japanese) - 8 menu items")
    print("  • Taco Truck (Mexican) - 7 menu items")
    
    print("\n🚀 READY TO USE!")
    print("  • Run: python app.py")
    print("  • Visit: http://localhost:5000")
    print("  • Login with any demo account above")
    print("="*60)

if __name__ == '__main__':
    seed_database()
