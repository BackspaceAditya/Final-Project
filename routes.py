from flask import render_template, request, redirect, url_for, flash, session, jsonify, current_app
from flask_login import login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps
from sqlalchemy import or_, func
from sqlalchemy.orm import joinedload
from models import db, User, Restaurant, MenuItem, Order, Review, Favorite, Cart
import json
import logging
import re
from datetime import datetime

logger = logging.getLogger(__name__)

# Validation functions
def validate_email(email):
    """Validate email format"""
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return re.match(pattern, email) is not None

def validate_phone(phone):
    """Validate phone number format"""
    # Remove all non-digit characters
    digits = re.sub(r'\D', '', phone)
    return len(digits) >= 10

def validate_username(username):
    """Validate username format"""
    if not username or len(username) < 3:
        return False, "Username must be at least 3 characters long"
    if len(username) > 50:
        return False, "Username must be less than 50 characters"
    if not re.match(r'^[a-zA-Z0-9_]+$', username):
        return False, "Username can only contain letters, numbers, and underscores"
    return True, ""

def validate_password(password):
    """Validate password strength"""
    if not password or len(password) < 6:
        return False, "Password must be at least 6 characters long"
    if len(password) > 128:
        return False, "Password must be less than 128 characters"
    return True, ""

def validate_restaurant_name(name):
    """Validate restaurant name"""
    if not name or len(name.strip()) < 2:
        return False, "Restaurant name must be at least 2 characters long"
    if len(name.strip()) > 100:
        return False, "Restaurant name must be less than 100 characters"
    return True, ""

def validate_price(price):
    """Validate price format"""
    try:
        price_float = float(price)
        if price_float < 0:
            return False, "Price cannot be negative"
        if price_float > 10000:
            return False, "Price cannot exceed ₹10,000"
        return True, ""
    except (ValueError, TypeError):
        return False, "Invalid price format"

def validate_quantity(quantity):
    """Validate quantity"""
    try:
        qty = int(quantity)
        if qty < 1:
            return False, "Quantity must be at least 1"
        if qty > 100:
            return False, "Quantity cannot exceed 100"
        return True, ""
    except (ValueError, TypeError):
        return False, "Invalid quantity format"

def sanitize_input(text):
    """Sanitize user input to prevent XSS"""
    if not text:
        return ""
    # Remove potentially dangerous characters
    text = re.sub(r'<script.*?</script>', '', text, flags=re.IGNORECASE | re.DOTALL)
    text = re.sub(r'javascript:', '', text, flags=re.IGNORECASE)
    text = re.sub(r'on\w+\s*=', '', text, flags=re.IGNORECASE)
    return text.strip()

def validate_json_request():
    """Validate JSON request format"""
    if not request.is_json:
        return False, "Request must be JSON"
    try:
        request.get_json()
        return True, ""
    except Exception as e:
        return False, f"Invalid JSON format: {str(e)}"

def role_required(role):
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if not current_user.is_authenticated or current_user.role != role:
                flash('Access denied. Insufficient permissions.', 'error')
                return redirect(url_for('login'))
            return f(*args, **kwargs)
        return decorated_function
    return decorator

def register_routes(app):
    # Import models within the function to avoid circular imports
    from models import User, Restaurant, MenuItem, Order, OrderItem, Review, Favorite, Cart

    @app.route('/')
    def index():
        if current_user.is_authenticated:
            if current_user.role == 'customer':
                return redirect(url_for('customer_dashboard'))
            else:
                return redirect(url_for('restaurant_dashboard'))
        return render_template('index.html')

    @app.route('/login', methods=['GET', 'POST'])
    def login():
        if request.method == 'POST':
            try:
                username = sanitize_input(request.form.get('username', ''))
                password = request.form.get('password', '')
                
                logger.info(f'Login attempt for username: {username}')
                
                # Validate username format
                is_valid_username, username_error = validate_username(username)
                if not is_valid_username:
                    flash(username_error, 'error')
                    return render_template('login.html')
                
                # Validate password
                is_valid_password, password_error = validate_password(password)
                if not is_valid_password:
                    flash(password_error, 'error')
                    return render_template('login.html')
                
                # Check for empty fields
                if not username or not password:
                    flash('Please enter both username and password', 'error')
                    return render_template('login.html')
                
                user = User.query.filter_by(username=username).first()
                logger.info(f'User found in database: {user is not None}')
                
                if user:
                    password_valid = check_password_hash(user.password_hash, password)
                    logger.info(f'Password valid for {username}: {password_valid}')
                    
                    if password_valid:
                        login_result = login_user(user, remember=True)
                        logger.info(f'Flask-Login login_user result: {login_result}')
                        logger.info(f'User {username} logged in successfully')
                        flash('Login successful!', 'success')
                        
                        if user.role == 'customer':
                            return redirect(url_for('customer_dashboard'))
                        else:
                            return redirect(url_for('restaurant_dashboard'))
                    else:
                        flash('Invalid username or password', 'error')
                        logger.warning(f'Invalid password for username: {username}')
                else:
                    flash('Invalid username or password', 'error')
                    logger.warning(f'Username not found: {username}')
            except Exception as e:
                logger.error(f'Login error: {str(e)}')
                flash('An error occurred during login', 'error')
        
        return render_template('login.html')

    @app.route('/logout')
    @login_required
    def logout():
        username = current_user.username
        logout_user()
        logger.info(f'User {username} logged out')
        flash('You have been logged out', 'info')
        return redirect(url_for('index'))

    @app.route('/reset-password', methods=['GET', 'POST'])
    def reset_password():
        if request.method == 'POST':
            try:
                email = request.form['email']
                user = User.query.filter_by(email=email).first()
                
                if user:
                    # In a real application, you would send an email with reset link
                    flash('Password reset instructions have been sent to your email', 'info')
                    logger.info(f'Password reset requested for email: {email}')
                else:
                    flash('Email not found', 'error')
            except Exception as e:
                logger.error(f'Password reset error: {str(e)}')
                flash('An error occurred', 'error')
        
        return render_template('reset_password.html')


    @app.route('/debug/auth')
    def debug_auth():
        """Debug route to check authentication status"""
        from flask_login import current_user
        info = {
            'is_authenticated': current_user.is_authenticated,
            'user_id': getattr(current_user, 'id', None),
            'username': getattr(current_user, 'username', None),
            'role': getattr(current_user, 'role', None),
            'total_users': User.query.count()
        }
        return f"<pre>{info}</pre>"

    # Profile routes (common for both roles)
    @app.route('/profile', methods=['GET', 'POST'])
    @login_required
    def profile():
        try:
            if request.method == 'POST':
                # Validate and sanitize email
                email = sanitize_input(request.form.get('email', ''))
                if not email:
                    flash('Email is required', 'error')
                    return render_template('profile.html')
                if len(email) < 5 or len(email) > 200:
                    flash('Email must be between 5 and 200 characters', 'error')
                    return render_template('profile.html')
                if not validate_email(email):
                    flash('Please enter a valid email address', 'error')
                    return render_template('profile.html')
                
                # Update email
                current_user.email = email
                
                if current_user.role == 'customer':
                    # Validate and sanitize phone
                    phone = sanitize_input(request.form.get('phone', ''))
                    if not phone:
                        flash('Phone is required', 'error')
                        return render_template('profile.html')
                    if len(phone) < 5 or len(phone) > 200:
                        flash('Phone must be between 5 and 200 characters', 'error')
                        return render_template('profile.html')
                    if not validate_phone(phone):
                        flash('Phone number must be at least 10 digits', 'error')
                        return render_template('profile.html')
                    current_user.phone = phone
                    
                    # Validate and sanitize address
                    address = sanitize_input(request.form.get('address', ''))
                    if not address:
                        flash('Address is required', 'error')
                        return render_template('profile.html')
                    if len(address) < 5 or len(address) > 200:
                        flash('Address must be between 5 and 200 characters', 'error')
                        return render_template('profile.html')
                    current_user.address = address
                    
                    # Validate and sanitize dietary restrictions
                    dietary_restrictions = sanitize_input(request.form.get('dietary_restrictions', ''))
                    if not dietary_restrictions:
                        flash('Dietary restrictions are required', 'error')
                        return render_template('profile.html')
                    if len(dietary_restrictions) < 5 or len(dietary_restrictions) > 200:
                        flash('Dietary restrictions must be between 5 and 200 characters', 'error')
                        return render_template('profile.html')
                    current_user.dietary_restrictions = dietary_restrictions
                    
                    # Validate preferred diet
                    pref = request.form.get('preferred_diet')
                    if not pref:
                        flash('Preferred diet is required', 'error')
                        return render_template('profile.html')
                    if pref not in ['all', 'veg', 'non_veg']:
                        flash('Invalid diet preference selected', 'error')
                        return render_template('profile.html')
                    current_user.preferred_diet = pref
                    
                    # Validate and handle preferred cuisines
                    preferred_cuisines = request.form.getlist('preferred_cuisines')
                    valid_cuisines = ['Italian', 'American', 'Japanese', 'Mexican', 'Indian', 'Chinese', 'Thai', 'Mediterranean']
                    if not all(cuisine in valid_cuisines for cuisine in preferred_cuisines):
                        flash('Invalid cuisine selection', 'error')
                        return render_template('profile.html')
                    current_user.set_preferred_cuisines_list(preferred_cuisines)
                
                db.session.commit()
                flash('Profile updated successfully', 'success')
                return redirect(url_for('profile'))
            return render_template('profile.html')
        except Exception as e:
            logger.error(f'Profile error: {str(e)}')
            flash('Failed to update profile', 'error')
            return render_template('profile.html')

    # Customer Routes
    @app.route('/customer/dashboard')
    @login_required
    @role_required('customer')
    def customer_dashboard():
        try:
            restaurants = Restaurant.query.filter_by(is_active=True).all()
            favorites = [fav.restaurant for fav in current_user.favorites]
            recent_orders = Order.query.filter_by(customer_id=current_user.id).order_by(Order.created_at.desc()).limit(5).all()
            
            # Get recommendations based on order history
            recommendations = get_recommendations(current_user.id)
            
            return render_template('customer/dashboard.html', 
                                 restaurants=restaurants, 
                                 favorites=favorites,
                                 recent_orders=recent_orders,
                                 recommendations=recommendations)
        except Exception as e:
            logger.error(f'Customer dashboard error: {str(e)}')
            flash('An error occurred loading the dashboard', 'error')
            return render_template('customer/dashboard.html', restaurants=[], favorites=[], recent_orders=[])

    @app.route('/customer/restaurants')
    @login_required
    @role_required('customer')
    def browse_restaurants():
        try:
            search = request.args.get('search', '')
            cuisine = request.args.get('cuisine', '')
            sort_by = request.args.get('sort', 'rating')
            diet_filter = request.args.get('diet', 'all')
            min_price = request.args.get('min_price', type=float)
            max_price = request.args.get('max_price', type=float)
            
            query = Restaurant.query.filter_by(is_active=True)
            
            if search:
                query = query.filter(or_(
                    Restaurant.name.contains(search),
                    Restaurant.cuisine_type.contains(search),
                    Restaurant.address.contains(search)
                ))
            
            if cuisine:
                query = query.filter_by(cuisine_type=cuisine)
            
            restaurants = query.all()
            
            # Filter by price range
            if min_price is not None or max_price is not None:
                filtered_restaurants = []
                for restaurant in restaurants:
                    # Get minimum menu item price for this restaurant
                    min_item_price = db.session.query(func.min(MenuItem.price)).filter_by(
                        restaurant_id=restaurant.id, is_available=True
                    ).scalar()
                    
                    if min_item_price is not None:
                        if min_price is not None and min_item_price < min_price:
                            continue
                        if max_price is not None and min_item_price > max_price:
                            continue
                        filtered_restaurants.append(restaurant)
                restaurants = filtered_restaurants
            
            # Filter by dietary preferences
            if diet_filter == 'veg':
                filtered_restaurants = []
                for restaurant in restaurants:
                    has_veg_items = MenuItem.query.filter_by(
                        restaurant_id=restaurant.id,
                        is_vegetarian=True,
                        is_available=True
                    ).first()
                    if has_veg_items:
                        filtered_restaurants.append(restaurant)
                restaurants = filtered_restaurants
            elif diet_filter == 'non_veg':
                filtered_restaurants = []
                for restaurant in restaurants:
                    has_non_veg_items = MenuItem.query.filter_by(
                        restaurant_id=restaurant.id,
                        is_non_veg=True,
                        is_available=True
                    ).first()
                    if has_non_veg_items:
                        filtered_restaurants.append(restaurant)
                restaurants = filtered_restaurants
            
            # Add distance calculation and sorting
            user_lat = current_user.latitude
            user_lng = current_user.longitude
            
            # Calculate distances for each restaurant
            for restaurant in restaurants:
                if user_lat and user_lng:
                    restaurant.distance = restaurant.calculate_distance(user_lat, user_lng)
                else:
                    restaurant.distance = float('inf')
            
            # Sort restaurants
            if sort_by == 'rating':
                restaurants.sort(key=lambda x: x.get_average_rating(), reverse=True)
            elif sort_by == 'delivery_time':
                restaurants.sort(key=lambda x: x.delivery_time)
            elif sort_by == 'delivery_fee':
                restaurants.sort(key=lambda x: x.delivery_fee)
            elif sort_by == 'distance':
                restaurants.sort(key=lambda x: x.distance)
            
            cuisines = db.session.query(Restaurant.cuisine_type).distinct().all()
            cuisines = [c[0] for c in cuisines]
            
            # Get user's favorite restaurant IDs for initial button state
            favorite_restaurant_ids = set()
            for fav in current_user.favorites:
                favorite_restaurant_ids.add(fav.restaurant_id)
            
            return render_template('customer/restaurants.html', 
                                 restaurants=restaurants, 
                                 cuisines=cuisines,
                                 current_search=search,
                                 current_cuisine=cuisine,
                                 current_sort=sort_by,
                                 favorite_restaurant_ids=favorite_restaurant_ids,
                                 current_diet=diet_filter,
                                 current_min_price=min_price,
                                 current_max_price=max_price,
                                 user_has_location=bool(user_lat and user_lng))
        except Exception as e:
            logger.error(f'Browse restaurants error: {str(e)}')
            flash('An error occurred loading restaurants', 'error')
            return render_template('customer/restaurants.html', restaurants=[], cuisines=[])

    @app.route('/customer/restaurant/<int:restaurant_id>')
    @login_required
    @role_required('customer')
    def restaurant_menu(restaurant_id):
        try:
            restaurant = Restaurant.query.get_or_404(restaurant_id)
            menu_items = MenuItem.query.filter_by(restaurant_id=restaurant_id, is_available=True).all()
            
            # Group menu items by category
            categories = {}
            for item in menu_items:
                if item.category not in categories:
                    categories[item.category] = []
                categories[item.category].append(item)
            
            # Check if restaurant is in favorites
            is_favorite = Favorite.query.filter_by(customer_id=current_user.id, restaurant_id=restaurant_id).first() is not None
            
            # Get reviews
            reviews = Review.query.filter_by(restaurant_id=restaurant_id).order_by(Review.created_at.desc()).limit(10).all()
            
            return render_template('customer/restaurant_menu.html', 
                                 restaurant=restaurant, 
                                 categories=categories,
                             is_favorite=is_favorite,
                             reviews=reviews)
        except Exception as e:
            logger.error(f'Restaurant menu error: {str(e)}')
            flash('An error occurred loading the menu', 'error')
            return redirect(url_for('browse_restaurants'))


    @app.route('/customer/add-to-cart', methods=['POST'])
    @login_required
    @role_required('customer')
    def add_to_cart():
        try:
            # Validate JSON request
            is_valid_json, json_error = validate_json_request()
            if not is_valid_json:
                return jsonify({'success': False, 'message': json_error})
            
            data = request.get_json()
            menu_item_id = data.get('menu_item_id')
            quantity = data.get('quantity', 1)
            special_instructions = sanitize_input(data.get('special_instructions', ''))
            
            # Validate menu item ID
            if not menu_item_id:
                return jsonify({'success': False, 'message': 'Menu item ID is required'})
            
            try:
                menu_item_id = int(menu_item_id)
            except (ValueError, TypeError):
                return jsonify({'success': False, 'message': 'Invalid menu item ID format'})
            
            # Validate quantity
            is_valid_qty, qty_error = validate_quantity(quantity)
            if not is_valid_qty:
                return jsonify({'success': False, 'message': qty_error})
            
            # Check if menu item exists
            menu_item = MenuItem.query.get(menu_item_id)
            if not menu_item:
                return jsonify({'success': False, 'message': 'Menu item not found'})
            
            # Check if restaurant is active
            if not menu_item.restaurant or not menu_item.restaurant.is_active:
                return jsonify({'success': False, 'message': 'Restaurant is not available'})
            
            # Check if item is available
            if not menu_item.is_available:
                return jsonify({'success': False, 'message': 'Item is currently unavailable'})
            
            # Check if item already in cart
            cart_item = Cart.query.filter_by(customer_id=current_user.id, menu_item_id=menu_item_id).first()
            
            if cart_item:
                new_quantity = cart_item.quantity + quantity
                if new_quantity > 100:
                    return jsonify({'success': False, 'message': 'Maximum quantity limit reached (100 items)'})
                cart_item.quantity = new_quantity
                cart_item.special_instructions = special_instructions
            else:
                cart_item = Cart(
                    customer_id=current_user.id,
                    menu_item_id=menu_item_id,
                    quantity=quantity,
                    special_instructions=special_instructions
                )
                db.session.add(cart_item)
            
            db.session.commit()
            return jsonify({'success': True, 'message': 'Item added to cart'})
        except Exception as e:
            logger.error(f'Add to cart error: {str(e)}')
            db.session.rollback()
            return jsonify({'success': False, 'message': 'Error adding item to cart'})

    @app.route('/customer/cart')
    @login_required
    @role_required('customer')
    def view_cart():
        try:
            cart_items = Cart.query.filter_by(customer_id=current_user.id).options(
                joinedload(Cart.menu_item).joinedload(MenuItem.restaurant)
            ).all()
            
            total = 0
            restaurant_items = {}
            
            for item in cart_items:
                restaurant = item.menu_item.restaurant
                if restaurant.id not in restaurant_items:
                    restaurant_items[restaurant.id] = {
                        'restaurant': restaurant,
                        'cart_items': [],
                        'subtotal': 0
                    }
                
                item_total = item.menu_item.price * item.quantity
                # Create the expected data structure for the template
                item_data = {
                    'cart_item': item,
                    'total': item_total
                }
                restaurant_items[restaurant.id]['cart_items'].append(item_data)
                restaurant_items[restaurant.id]['subtotal'] += item_total
                total += item_total
            
            logger.info(f'Cart data - restaurant_items type: {type(restaurant_items)}, keys: {list(restaurant_items.keys()) if restaurant_items else "empty"}')
            
            # Debug: Check the structure of restaurant_items
            for restaurant_id, data in restaurant_items.items():
                logger.info(f'Restaurant {restaurant_id}: {data.keys()}, cart_items count: {len(data.get("cart_items", []))}')
            
            return render_template('customer/cart.html', 
                                 restaurant_items=restaurant_items,
                                 total=total)
        except Exception as e:
            logger.error(f'View cart error: {str(e)}')
            import traceback
            logger.error(f'Traceback: {traceback.format_exc()}')
            flash('An error occurred loading your cart', 'error')
            return render_template('customer/cart.html', restaurant_items={}, total=0)

    @app.route('/customer/place-order', methods=['POST'])
    @login_required
    @role_required('customer')
    def place_order():
        try:
            # Validate JSON request
            is_valid_json, json_error = validate_json_request()
            if not is_valid_json:
                return jsonify({'success': False, 'message': json_error})
            
            data = request.get_json()
            restaurant_id = data.get('restaurant_id')
            notes = sanitize_input(data.get('notes', ''))
            
            # Validate restaurant ID
            if not restaurant_id:
                return jsonify({'success': False, 'message': 'Restaurant ID is required'})
            
            try:
                restaurant_id = int(restaurant_id)
            except (ValueError, TypeError):
                return jsonify({'success': False, 'message': 'Invalid restaurant ID format'})
            
            # Validate restaurant exists and is active
            restaurant = Restaurant.query.get(restaurant_id)
            if not restaurant:
                return jsonify({'success': False, 'message': 'Restaurant not found'})
            
            if not restaurant.is_active:
                return jsonify({'success': False, 'message': 'Restaurant is currently unavailable'})
            
            # Get cart items for this restaurant
            cart_items = Cart.query.join(MenuItem).filter(
                Cart.customer_id == current_user.id,
                MenuItem.restaurant_id == restaurant_id
            ).options(joinedload(Cart.menu_item)).all()
            
            if not cart_items:
                return jsonify({'success': False, 'message': 'No items in cart for this restaurant'})
            
            # Validate all cart items are still available
            for cart_item in cart_items:
                if not cart_item.menu_item.is_available:
                    return jsonify({'success': False, 'message': f'Item "{cart_item.menu_item.name}" is no longer available'})
                if not cart_item.menu_item.restaurant.is_active:
                    return jsonify({'success': False, 'message': 'Restaurant is no longer available'})
            
            # Calculate subtotal first
            subtotal = 0
            logger.info(f'Processing {len(cart_items)} cart items for restaurant {restaurant_id}')
            for cart_item in cart_items:
                logger.info(f'Cart item: {cart_item.menu_item.name}, price: {cart_item.menu_item.price}, quantity: {cart_item.quantity}')
                item_total = cart_item.menu_item.price * cart_item.quantity
                subtotal += item_total
                logger.info(f'Item total: {item_total}, running subtotal: {subtotal}')
            
            # Get restaurant for delivery fee
            restaurant = Restaurant.query.get(restaurant_id)
            delivery_fee = restaurant.delivery_fee if restaurant else 0
            
            # Calculate total (subtotal + delivery fee, no taxes)
            total_amount = subtotal + delivery_fee
            
            # Create order with total_amount set
            order = Order(
                customer_id=current_user.id,
                restaurant_id=restaurant_id,
                notes=notes,
                status='pending',
                total_amount=total_amount,
                delivery_fee=delivery_fee,
                tax_amount=0.0
            )
            db.session.add(order)
            db.session.flush()  # Get order ID
            
            # Create order items and remove from cart
            for cart_item in cart_items:
                order_item = OrderItem(
                    order_id=order.id,
                    menu_item_id=cart_item.menu_item_id,
                    quantity=cart_item.quantity,
                    price=cart_item.menu_item.price,
                    special_instructions=cart_item.special_instructions
                )
                db.session.add(order_item)
                # Increment menu item's mostly ordered count
                try:
                    menu_item_ref = cart_item.menu_item
                    if menu_item_ref is not None:
                        current_count = menu_item_ref.order_count or 0
                        menu_item_ref.order_count = current_count + cart_item.quantity
                except Exception as _e:
                    logger.warning('Failed to increment order_count for menu item %s', cart_item.menu_item_id)
                db.session.delete(cart_item)
            
            logger.info(f'Order calculation: Subtotal={subtotal}, Delivery={delivery_fee}, Total={total_amount}')
            logger.info(f'Order created: ID={order.id}, Total={order.total_amount}, Subtotal={subtotal}, Delivery={delivery_fee}')
            db.session.commit()
            
            return jsonify({'success': True, 'message': 'Order placed successfully', 'order_id': order.id})
        except Exception as e:
            logger.error(f'Place order error: {str(e)}')
            return jsonify({'success': False, 'message': 'Error placing order'})

    @app.route('/customer/orders')
    @login_required
    @role_required('customer')
    def order_history():
        try:
            page = request.args.get('page', 1, type=int)
            search = request.args.get('search', '', type=str).strip()

            query = Order.query.join(Restaurant, Order.restaurant_id == Restaurant.id).filter(
                Order.customer_id == current_user.id
            )

            if search:
                like = f"%{search}%"
                query = query.filter(or_(Restaurant.name.ilike(like), Order.status.ilike(like)))

            orders = query.order_by(Order.created_at.desc()).paginate(page=page, per_page=10, error_out=False)

            return render_template('customer/orders.html', orders=orders, search=search)
        except Exception as e:
            logger.error(f'Order history error: {str(e)}')
            flash('An error occurred loading your orders', 'error')
            # Provide fallback object shape expected by template
            class _Empty:
                items = []
                pages = 0
                has_prev = False
                has_next = False
                page = 1
                def iter_pages(self):
                    return []
            return render_template('customer/orders.html', orders=_Empty(), search='')

    @app.route('/customer/order/<int:order_id>')
    @login_required
    @role_required('customer')
    def order_details(order_id):
        try:
            order = Order.query.filter_by(id=order_id, customer_id=current_user.id).first_or_404()
            return render_template('customer/order_details.html', order=order)
        except Exception as e:
            logger.error(f'Order details error: {str(e)}')
            flash('Order not found', 'error')
            return redirect(url_for('order_history'))

    # API Routes
    @app.route('/api/cart/count')
    def cart_count():
        try:
            if not current_user.is_authenticated:
                return jsonify({'count': 0})
            count = Cart.query.filter_by(customer_id=current_user.id).count()
            return jsonify({'count': count})
        except Exception as e:
            logger.error(f'Cart count error: {str(e)}')
            return jsonify({'count': 0})

    @app.route('/api/orders/reorder', methods=['POST'])
    @login_required
    @role_required('customer')
    def reorder_previous_order():
        try:
            data = request.get_json()
            order_id = data.get('order_id')

            prev_order = Order.query.filter_by(id=order_id, customer_id=current_user.id).first()
            if not prev_order:
                return jsonify({'success': False, 'message': 'Order not found'})

            # Add items back to cart for the same restaurant
            for oi in prev_order.order_items:
                existing = Cart.query.filter_by(customer_id=current_user.id, menu_item_id=oi.menu_item_id).first()
                if existing:
                    existing.quantity += oi.quantity
                else:
                    db.session.add(Cart(
                        customer_id=current_user.id,
                        menu_item_id=oi.menu_item_id,
                        quantity=oi.quantity,
                        special_instructions=oi.special_instructions
                    ))
            db.session.commit()
            return jsonify({'success': True})
        except Exception as e:
            logger.error(f'Reorder previous order error: {str(e)}')
            return jsonify({'success': False, 'message': 'Failed to reorder'})

    @app.route('/api/favorites/toggle', methods=['POST'])
    @login_required
    @role_required('customer')
    def toggle_favorite():
        try:
            data = request.get_json()
            restaurant_id = data.get('restaurant_id')
            
            favorite = Favorite.query.filter_by(customer_id=current_user.id, restaurant_id=restaurant_id).first()
            
            if favorite:
                db.session.delete(favorite)
                is_favorite = False
                message = 'Removed from favorites'
            else:
                favorite = Favorite(customer_id=current_user.id, restaurant_id=restaurant_id)
                db.session.add(favorite)
                is_favorite = True
                message = 'Added to favorites'
            
            db.session.commit()
            return jsonify({'success': True, 'message': message, 'is_favorite': is_favorite})
        except Exception as e:
            logger.error(f'Toggle favorite error: {str(e)}')
            return jsonify({'success': False, 'message': 'Error updating favorites'})

    @app.route('/api/reviews/add', methods=['POST'])
    @login_required
    @role_required('customer')
    def add_review():
        try:
            data = request.get_json()
            restaurant_id = data.get('restaurant_id')
            order_id = data.get('order_id')
            rating = data.get('rating')
            comment = data.get('comment', '')
            
            # Verify customer has completed order for this restaurant
            order = Order.query.filter_by(
                id=order_id,
                customer_id=current_user.id,
                restaurant_id=restaurant_id,
                status='delivered'
            ).first()
            
            if not order:
                return jsonify({'success': False, 'message': 'You can only review restaurants where you have completed orders'})
            
            # Check if review already exists for this order
            existing_review = Review.query.filter_by(order_id=order_id).first()
            if existing_review:
                return jsonify({'success': False, 'message': 'You have already reviewed this order'})
            
            review = Review(
                customer_id=current_user.id,
                restaurant_id=restaurant_id,
                order_id=order_id,
                rating=rating,
                comment=comment
            )
            
            db.session.add(review)
            
            # Update restaurant average rating
            restaurant = Restaurant.query.get(restaurant_id)
            restaurant.rating = restaurant.get_average_rating()
            
            db.session.commit()
            
            return jsonify({'success': True, 'message': 'Review added successfully'})
        except Exception as e:
            logger.error(f'Add review error: {str(e)}')
            return jsonify({'success': False, 'message': 'Failed to add review'})

    # Support simplified reviews endpoint used by UI
    @app.route('/api/reviews', methods=['POST'])
    @login_required
    @role_required('customer')
    def add_review_simple():
        try:
            data = request.get_json()
            restaurant_id = data.get('restaurant_id')
            rating = data.get('rating')
            comment = data.get('comment', '')

            # Find most recent delivered order for this restaurant
            order = Order.query.filter_by(
                customer_id=current_user.id,
                restaurant_id=restaurant_id,
                status='delivered'
            ).order_by(Order.created_at.desc()).first()

            if not order:
                return jsonify({'success': False, 'message': 'You can only review delivered orders'})

            existing = Review.query.filter_by(order_id=order.id).first()
            if existing:
                return jsonify({'success': False, 'message': 'You already reviewed your last order here'})

            review = Review(
                customer_id=current_user.id,
                restaurant_id=restaurant_id,
                order_id=order.id,
                rating=rating,
                comment=comment
            )
            db.session.add(review)

            restaurant = Restaurant.query.get(restaurant_id)
            restaurant.rating = restaurant.get_average_rating()

            db.session.commit()
            return jsonify({'success': True})
        except Exception as e:
            logger.error(f'Add review simple error: {str(e)}')
            return jsonify({'success': False, 'message': 'Failed to add review'})

    @app.route('/api/reviews/can-review/<int:restaurant_id>')
    @login_required
    @role_required('customer')
    def can_review_restaurant(restaurant_id):
        try:
            # Get completed orders for this restaurant that haven't been reviewed
            completed_orders = Order.query.filter_by(
                customer_id=current_user.id,
                restaurant_id=restaurant_id,
                status='delivered'
            ).all()
            
            reviewable_orders = []
            for order in completed_orders:
                existing_review = Review.query.filter_by(order_id=order.id).first()
                if not existing_review:
                    reviewable_orders.append({
                        'order_id': order.id,
                        'order_date': order.created_at.strftime('%Y-%m-%d %H:%M'),
                        'total_amount': order.total_amount
                    })
            
            return jsonify({
                'can_review': len(reviewable_orders) > 0,
                'reviewable_orders': reviewable_orders
            })
        except Exception as e:
            logger.error(f'Can review check error: {str(e)}')
            return jsonify({'can_review': False, 'reviewable_orders': []})

    @app.route('/api/user/location', methods=['POST'])
    @login_required
    @role_required('customer')
    def update_user_location():
        try:
            data = request.get_json()
            latitude = data.get('latitude')
            longitude = data.get('longitude')
            address = data.get('address', '')
            
            if not latitude or not longitude:
                return jsonify({'success': False, 'message': 'Location coordinates are required'})
            
            current_user.latitude = float(latitude)
            current_user.longitude = float(longitude)
            if address:
                current_user.address = address
            
            db.session.commit()
            
            return jsonify({'success': True, 'message': 'Location updated successfully'})
        except Exception as e:
            logger.error(f'Update location error: {str(e)}')
            return jsonify({'success': False, 'message': 'Failed to update location'})

    @app.route('/api/user/preferences', methods=['POST'])
    @login_required
    @role_required('customer')
    def update_user_preferences():
        try:
            data = request.get_json()
            preferred_diet = data.get('preferred_diet', 'all')
            dietary_restrictions = data.get('dietary_restrictions', '')
            
            if preferred_diet not in ['all', 'veg', 'non_veg']:
                return jsonify({'success': False, 'message': 'Invalid dietary preference'})
            
            current_user.preferred_diet = preferred_diet
            current_user.dietary_restrictions = dietary_restrictions
            
            db.session.commit()
            
            return jsonify({'success': True, 'message': 'Preferences updated successfully'})
        except Exception as e:
            logger.error(f'Update preferences error: {str(e)}')
            return jsonify({'success': False, 'message': 'Failed to update preferences'})

    @app.route('/api/cart/update', methods=['POST'])
    @login_required
    @role_required('customer')
    def update_cart_item():
        try:
            data = request.get_json()
            cart_id = data.get('cart_id')
            action = data.get('action')  # 'increase' or 'decrease'
            
            cart_item = Cart.query.filter_by(id=cart_id, customer_id=current_user.id).first()
            
            if not cart_item:
                return jsonify({'success': False, 'message': 'Cart item not found'})
            
            if action == 'increase':
                cart_item.quantity += 1
            elif action == 'decrease':
                if cart_item.quantity > 1:
                    cart_item.quantity -= 1
                else:
                    db.session.delete(cart_item)
                    db.session.commit()
                    return jsonify({'success': True, 'message': 'Item removed from cart'})
            
            db.session.commit()
            return jsonify({'success': True, 'message': 'Cart updated successfully'})
        except Exception as e:
            logger.error(f'Update cart error: {str(e)}')
            return jsonify({'success': False, 'message': 'Failed to update cart'})

    @app.route('/api/cart/remove', methods=['POST'])
    @login_required
    @role_required('customer')
    def remove_cart_item():
        try:
            data = request.get_json()
            cart_id = data.get('cart_id')
            
            cart_item = Cart.query.filter_by(id=cart_id, customer_id=current_user.id).first()
            
            if not cart_item:
                return jsonify({'success': False, 'message': 'Cart item not found'})
            
            db.session.delete(cart_item)
            db.session.commit()
            
            return jsonify({'success': True, 'message': 'Item removed from cart'})
        except Exception as e:
            logger.error(f'Remove cart item error: {str(e)}')
            return jsonify({'success': False, 'message': 'Failed to remove item'})

# Restaurant Owner Routes
def register_restaurant_routes(app):
    @app.route('/restaurant/dashboard')
    @login_required
    @role_required('restaurant_owner')
    def restaurant_dashboard():
        try:
            restaurants = Restaurant.query.filter_by(owner_id=current_user.id).all()
            
            # Get statistics
            total_orders = Order.query.join(Restaurant).filter(Restaurant.owner_id == current_user.id).count()
            pending_orders = Order.query.join(Restaurant).filter(
                Restaurant.owner_id == current_user.id,
                Order.status == 'pending'
            ).count()
            
            # Get recent orders
            recent_orders = Order.query.join(Restaurant).filter(
                Restaurant.owner_id == current_user.id
            ).order_by(Order.created_at.desc()).limit(10).all()
            
            return render_template('restaurant/dashboard.html', 
                                 restaurants=restaurants,
                                 total_orders=total_orders,
                                 pending_orders=pending_orders,
                                 recent_orders=recent_orders)
        except Exception as e:
            logger.error(f'Restaurant dashboard error: {str(e)}')
            flash('An error occurred loading the dashboard', 'error')
            return render_template('restaurant/dashboard.html', 
                                 restaurants=[],
                                 total_orders=0,
                                 pending_orders=0,
                                 recent_orders=[])

    @app.route('/restaurant/create', methods=['GET', 'POST'])
    @login_required
    @role_required('restaurant_owner')
    def create_restaurant():
        if request.method == 'POST':
            try:
                data = request.get_json() if request.is_json else request.form
                
                # Validate and sanitize restaurant name
                name = sanitize_input(data.get('name', ''))
                is_valid_name, name_error = validate_restaurant_name(name)
                if not is_valid_name:
                    flash(name_error, 'error')
                    return render_template('restaurant/create_restaurant.html')
                
                # Validate and sanitize description
                description = sanitize_input(data.get('description', ''))
                if not description or len(description) < 10:
                    flash('Description must be at least 10 characters long', 'error')
                    return render_template('restaurant/create_restaurant.html')
                if len(description) > 500:
                    flash('Description must be less than 500 characters', 'error')
                    return render_template('restaurant/create_restaurant.html')
                
                # Validate cuisine type
                cuisine_type = sanitize_input(data.get('cuisine_type', ''))
                valid_cuisines = ['Italian', 'American', 'Japanese', 'Mexican', 'Indian', 'Chinese', 'Thai', 'Mediterranean']
                if not cuisine_type or cuisine_type not in valid_cuisines:
                    flash('Please select a valid cuisine type', 'error')
                    return render_template('restaurant/create_restaurant.html')
                
                # Validate and sanitize address
                address = sanitize_input(data.get('address', ''))
                if not address or len(address) < 10:
                    flash('Address must be at least 10 characters long', 'error')
                    return render_template('restaurant/create_restaurant.html')
                if len(address) > 200:
                    flash('Address must be less than 200 characters', 'error')
                    return render_template('restaurant/create_restaurant.html')
                
                # Validate phone number
                phone = sanitize_input(data.get('phone', ''))
                if not phone or not validate_phone(phone):
                    flash('Phone number must be at least 10 digits', 'error')
                    return render_template('restaurant/create_restaurant.html')
                
                # Validate delivery time
                try:
                    delivery_time = int(data.get('delivery_time', 30))
                    if delivery_time < 15 or delivery_time > 120:
                        flash('Delivery time must be between 15 and 120 minutes', 'error')
                        return render_template('restaurant/create_restaurant.html')
                except (ValueError, TypeError):
                    flash('Invalid delivery time format', 'error')
                    return render_template('restaurant/create_restaurant.html')
                
                # Validate delivery fee
                try:
                    delivery_fee = float(data.get('delivery_fee', 0))
                    if delivery_fee < 0 or delivery_fee > 100:
                        flash('Delivery fee must be between ₹0 and ₹100', 'error')
                        return render_template('restaurant/create_restaurant.html')
                except (ValueError, TypeError):
                    flash('Invalid delivery fee format', 'error')
                    return render_template('restaurant/create_restaurant.html')
                
                # Validate minimum order
                try:
                    minimum_order = float(data.get('minimum_order', 0))
                    if minimum_order < 0 or minimum_order > 1000:
                        flash('Minimum order must be between ₹0 and ₹1000', 'error')
                        return render_template('restaurant/create_restaurant.html')
                except (ValueError, TypeError):
                    flash('Invalid minimum order format', 'error')
                    return render_template('restaurant/create_restaurant.html')
                
                # Validate coordinates if provided
                latitude = data.get('latitude')
                longitude = data.get('longitude')
                if latitude and longitude:
                    try:
                        lat = float(latitude)
                        lng = float(longitude)
                        if not (-90 <= lat <= 90) or not (-180 <= lng <= 180):
                            flash('Invalid coordinates provided', 'error')
                            return render_template('restaurant/create_restaurant.html')
                    except (ValueError, TypeError):
                        flash('Invalid coordinate format', 'error')
                        return render_template('restaurant/create_restaurant.html')
                
                restaurant = Restaurant(
                    name=name,
                    description=description,
                    cuisine_type=cuisine_type,
                    address=address,
                    phone=phone,
                    image_url=data.get('image_url'),
                    delivery_time=int(data.get('delivery_time', 30)),
                    delivery_fee=float(data.get('delivery_fee', 0)),
                    minimum_order=float(data.get('minimum_order', 0)),
                    latitude=float(data.get('latitude')) if data.get('latitude') else None,
                    longitude=float(data.get('longitude')) if data.get('longitude') else None,
                    owner_id=current_user.id
                )
                
                db.session.add(restaurant)
                db.session.commit()
                
                if request.is_json:
                    return jsonify({'success': True, 'message': 'Restaurant created successfully!'})
                else:
                    flash('Restaurant created successfully!', 'success')
                    return redirect(url_for('restaurant_dashboard'))
                    
            except Exception as e:
                logger.error(f'Create restaurant error: {str(e)}')
                if request.is_json:
                    return jsonify({'success': False, 'message': 'Failed to create restaurant'})
                else:
                    flash('Failed to create restaurant', 'error')
                    
        return render_template('restaurant/create_restaurant.html')

    @app.route('/api/restaurant/<int:restaurant_id>', methods=['PUT'])
    @login_required
    @role_required('restaurant_owner')
    def update_restaurant(restaurant_id):
        try:
            restaurant = Restaurant.query.filter_by(id=restaurant_id, owner_id=current_user.id).first()
            if not restaurant:
                return jsonify({'success': False, 'message': 'Restaurant not found'})
            
            data = request.get_json()
            
            restaurant.name = data.get('name', restaurant.name)
            restaurant.description = data.get('description', restaurant.description)
            restaurant.cuisine_type = data.get('cuisine_type', restaurant.cuisine_type)
            restaurant.address = data.get('address', restaurant.address)
            restaurant.phone = data.get('phone', restaurant.phone)
            restaurant.image_url = data.get('image_url', restaurant.image_url)
            restaurant.delivery_time = int(data.get('delivery_time', restaurant.delivery_time))
            restaurant.delivery_fee = float(data.get('delivery_fee', restaurant.delivery_fee))
            restaurant.minimum_order = float(data.get('minimum_order', restaurant.minimum_order))
            
            if data.get('latitude'):
                restaurant.latitude = float(data.get('latitude'))
            if data.get('longitude'):
                restaurant.longitude = float(data.get('longitude'))
            
            db.session.commit()
            
            return jsonify({'success': True, 'message': 'Restaurant updated successfully!'})
            
        except Exception as e:
            logger.error(f'Update restaurant error: {str(e)}')
            return jsonify({'success': False, 'message': 'Failed to update restaurant'})

    @app.route('/restaurant/orders')
    @login_required
    @role_required('restaurant_owner')
    def restaurant_orders():
        try:
            status_filter = request.args.get('status', '')
            page = request.args.get('page', 1, type=int)
            
            query = Order.query.join(Restaurant).filter(Restaurant.owner_id == current_user.id)
            
            if status_filter:
                query = query.filter(Order.status == status_filter)
            
            orders = query.order_by(Order.created_at.desc()).paginate(
                page=page, per_page=20, error_out=False
            )
            
            return render_template('restaurant/orders.html', orders=orders, status_filter=status_filter)
        except Exception as e:
            logger.error(f'Restaurant orders error: {str(e)}')
            flash('An error occurred loading orders', 'error')
            return render_template('restaurant/orders.html', orders=None, status_filter='')

    @app.route('/restaurant/menu')
    @login_required
    @role_required('restaurant_owner')
    def restaurant_menu_management():
        try:
            restaurant_id = request.args.get('restaurant_id')
            restaurants = Restaurant.query.filter_by(owner_id=current_user.id).all()
            
            if restaurant_id:
                restaurant = Restaurant.query.filter_by(id=restaurant_id, owner_id=current_user.id).first()
                if restaurant:
                    menu_items = MenuItem.query.filter_by(restaurant_id=restaurant_id).all()
                    
                    # Group menu items by category
                    categories = {}
                    for item in menu_items:
                        if item.category not in categories:
                            categories[item.category] = []
                        categories[item.category].append(item)
                    
                    return render_template('restaurant/menu_management.html', 
                                         restaurants=restaurants, 
                                         selected_restaurant=restaurant,
                                         restaurant=restaurant,  # Add for backward compatibility
                                         menu_items=menu_items,
                                         categories=categories)
            
            # If no restaurant_id provided, use the first restaurant or create a default
            if restaurants:
                restaurant = restaurants[0]
                menu_items = MenuItem.query.filter_by(restaurant_id=restaurant.id).all()
                
                # Group menu items by category
                categories = {}
                for item in menu_items:
                    if item.category not in categories:
                        categories[item.category] = []
                    categories[item.category].append(item)
                
                return render_template('restaurant/menu_management.html', 
                                     restaurants=restaurants, 
                                     selected_restaurant=restaurant,
                                     restaurant=restaurant,  # Add for backward compatibility
                                     menu_items=menu_items,
                                     categories=categories)
            else:
                return render_template('restaurant/menu_management.html', 
                                     restaurants=[], 
                                     selected_restaurant=None,
                                     restaurant=None,
                                     menu_items=[],
                                     categories={})
        except Exception as e:
            logger.error(f'Menu management error: {str(e)}')
            flash('An error occurred loading menu management', 'error')
            return render_template('restaurant/menu_management.html', 
                                 restaurants=[], 
                                 selected_restaurant=None,
                                 restaurant=None,
                                 menu_items=[],
                                 categories={})

    @app.route('/api/orders/update-status', methods=['POST'])
    @login_required
    @role_required('restaurant_owner')
    def update_order_status():
        try:
            data = request.get_json()
            order_id = data.get('order_id')
            new_status = data.get('status')
            
            order = Order.query.join(Restaurant).filter(
                Order.id == order_id,
                Restaurant.owner_id == current_user.id
            ).first()
            
            if not order:
                return jsonify({'success': False, 'message': 'Order not found'})
            
            order.status = new_status
            db.session.commit()
            
            return jsonify({'success': True, 'message': 'Order status updated'})
        except Exception as e:
            logger.error(f'Update order status error: {str(e)}')
            return jsonify({'success': False, 'message': 'Failed to update order status'})

    @app.route('/api/menu-item/add', methods=['POST'])
    @login_required
    @role_required('restaurant_owner')
    def add_menu_item():
        try:
            data = request.get_json()
            restaurant_id = data.get('restaurant_id')
            
            # Verify restaurant ownership
            restaurant = Restaurant.query.filter_by(id=restaurant_id, owner_id=current_user.id).first()
            if not restaurant:
                return jsonify({'success': False, 'message': 'Restaurant not found or access denied'})
            
            menu_item = MenuItem(
                name=data.get('name'),
                description=data.get('description'),
                price=float(data.get('price')),
                category=data.get('category'),  # 'Food' or 'Beverage'
                subcategory=data.get('subcategory'),  # For beverages: 'Alcoholic' or 'Non-Alcoholic'
                food_type=data.get('food_type'),  # For food: 'Appetizer', 'Main Course', etc.
                image_url=data.get('image_url'),
                is_available=data.get('is_available', True),
                is_special=data.get('is_special', False),
                is_vegetarian=data.get('is_vegetarian', False),
                is_vegan=data.get('is_vegan', False),
                is_gluten_free=data.get('is_gluten_free', False),
                is_non_veg=data.get('is_non_veg', False),
                is_todays_special=data.get('is_todays_special', False),
                is_deal_of_day=data.get('is_deal_of_day', False),
                restaurant_id=restaurant_id
            )
            
            db.session.add(menu_item)
            db.session.commit()
            
            return jsonify({'success': True, 'message': 'Menu item added successfully!'})
            
        except Exception as e:
            logger.error(f'Add menu item error: {str(e)}')
            return jsonify({'success': False, 'message': 'Failed to add menu item'})

    @app.route('/api/menu/update', methods=['POST'])
    @login_required
    @role_required('restaurant_owner')
    def update_menu_item():
        try:
            data = request.get_json()
            item_id = data.get('item_id')
            
            # Verify menu item ownership
            menu_item = MenuItem.query.join(Restaurant).filter(
                MenuItem.id == item_id,
                Restaurant.owner_id == current_user.id
            ).first()
            
            if not menu_item:
                return jsonify({'success': False, 'message': 'Menu item not found'})
            
            # Update fields
            if 'name' in data:
                menu_item.name = data['name']
            if 'description' in data:
                menu_item.description = data['description']
            if 'price' in data:
                menu_item.price = data['price']
            if 'category' in data:
                menu_item.category = data['category']
            if 'is_vegetarian' in data:
                menu_item.is_vegetarian = data['is_vegetarian']
            if 'is_vegan' in data:
                menu_item.is_vegan = data['is_vegan']
            if 'is_gluten_free' in data:
                menu_item.is_gluten_free = data['is_gluten_free']
            if 'is_non_veg' in data:
                menu_item.is_non_veg = data['is_non_veg']
            if 'is_special' in data:
                menu_item.is_special = data['is_special']
            if 'is_todays_special' in data:
                menu_item.is_todays_special = data['is_todays_special']
            if 'is_deal_of_day' in data:
                menu_item.is_deal_of_day = data['is_deal_of_day']
            if 'is_available' in data:
                menu_item.is_available = data['is_available']
            
            db.session.commit()
            
            return jsonify({'success': True, 'message': 'Menu item updated successfully'})
        except Exception as e:
            logger.error(f'Update menu item error: {str(e)}')
            return jsonify({'success': False, 'message': 'Failed to update menu item'})

    @app.route('/api/menu/delete', methods=['POST'])
    @login_required
    @role_required('restaurant_owner')
    def delete_menu_item():
        try:
            data = request.get_json()
            item_id = data.get('item_id')
            
            # Verify menu item ownership
            menu_item = MenuItem.query.join(Restaurant).filter(
                MenuItem.id == item_id,
                Restaurant.owner_id == current_user.id
            ).first()
            
            if not menu_item:
                return jsonify({'success': False, 'message': 'Menu item not found'})
            
            db.session.delete(menu_item)
            db.session.commit()
            
            return jsonify({'success': True, 'message': 'Menu item deleted successfully'})
        except Exception as e:
            logger.error(f'Delete menu item error: {str(e)}')
            return jsonify({'success': False, 'message': 'Failed to delete menu item'})

    # End of register_restaurant_routes function

# Helper function for recommendations
def get_recommendations(customer_id):
    """Get smart recommendations for a customer based on order history and preferences"""
    try:
        # Get customer's order history
        recent_orders = Order.query.filter_by(customer_id=customer_id).order_by(Order.created_at.desc()).limit(10).all()
        
        if not recent_orders:
            # New customer - return popular items
            popular_items = MenuItem.query.filter_by(is_available=True).order_by(MenuItem.id.desc()).limit(5).all()
            return popular_items
        
        # Get frequently ordered categories
        category_counts = {}
        for order in recent_orders:
            for item in order.order_items:
                category = item.menu_item.category
                category_counts[category] = category_counts.get(category, 0) + 1
        
        # Get top categories
        top_categories = sorted(category_counts.items(), key=lambda x: x[1], reverse=True)[:3]
        
        # Get recommendations from top categories
        recommendations = []
        for category, _ in top_categories:
            items = MenuItem.query.filter_by(category=category, is_available=True).limit(2).all()
            recommendations.extend(items)
        
        return recommendations[:5]
    except Exception as e:
        logger.error(f'Get recommendations error: {str(e)}')
        return []
