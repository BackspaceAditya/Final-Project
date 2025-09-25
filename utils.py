from flask import request, redirect, url_for, flash
from flask_login import current_user
from functools import wraps
import re
import logging

logger = logging.getLogger(__name__)


# Validation and sanitization helpers
def validate_email(email):
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return re.match(pattern, email) is not None


def validate_phone(phone):
    digits = re.sub(r'\D', '', phone or '')
    return len(digits) >= 10


def validate_username(username):
    if not username or len(username) < 3:
        return False, "Username must be at least 3 characters long"
    if len(username) > 50:
        return False, "Username must be less than 50 characters"
    if not re.match(r'^[a-zA-Z0-9_]+$', username):
        return False, "Username can only contain letters, numbers, and underscores"
    return True, ""


def validate_password(password):
    if not password or len(password) < 6:
        return False, "Password must be at least 6 characters long"
    if len(password) > 128:
        return False, "Password must be less than 128 characters"
    return True, ""


def validate_restaurant_name(name):
    if not name or len(name.strip()) < 2:
        return False, "Restaurant name must be at least 2 characters long"
    if len(name.strip()) > 100:
        return False, "Restaurant name must be less than 100 characters"
    return True, ""


def validate_price(price):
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
    if not text:
        return ""
    text = re.sub(r'<script.*?</script>', '', text, flags=re.IGNORECASE | re.DOTALL)
    text = re.sub(r'javascript:', '', text, flags=re.IGNORECASE)
    text = re.sub(r'on\w+\s*=', '', text, flags=re.IGNORECASE)
    return text.strip()


def validate_json_request():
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


# Recommendations helper kept for customer dashboard
def get_recommendations(customer_id):
    from models import User, Restaurant, MenuItem, Order  # lazy import to avoid cycles
    try:
        user = User.query.get(customer_id)

        recent_orders = (
            Order.query.filter_by(customer_id=customer_id)
            .order_by(Order.created_at.desc())
            .limit(10)
            .all()
        )
        previously_ordered_restaurant_ids = {o.restaurant_id for o in recent_orders}

        category_counts = {}
        for order in recent_orders:
            for oi in order.order_items:
                category = getattr(oi.menu_item, 'category', None)
                if category:
                    category_counts[category] = category_counts.get(category, 0) + 1

        preferred_diet = getattr(user, 'preferred_diet', 'all') if user else 'all'

        def diet_matches(item: 'MenuItem') -> bool:
            if preferred_diet == 'veg':
                return bool(item.is_vegetarian)
            if preferred_diet == 'non_veg':
                return bool(item.is_non_veg)
            return True

        if not recent_orders:
            candidates = (
                MenuItem.query.join(Restaurant)
                .filter(
                    MenuItem.is_available == True,
                    Restaurant.is_active == True,
                )
                .all()
            )
            candidates = [i for i in candidates if diet_matches(i)]

            def cold_score(i: 'MenuItem') -> float:
                r = i.restaurant
                rating = r.get_average_rating() if r else 0.0
                special_bonus = (1.0 if i.is_todays_special else 0.0) + (1.0 if i.is_deal_of_day else 0.0)
                mostly_bonus = 0.5 if i.is_mostly_ordered else 0.0
                return rating * 0.7 + special_bonus + mostly_bonus + (i.order_count or 0) * 0.02

            candidates.sort(key=cold_score, reverse=True)
            return candidates[:5]

        candidates = (
            MenuItem.query.join(Restaurant)
            .filter(
                MenuItem.is_available == True,
                Restaurant.is_active == True,
            )
            .all()
        )

        candidates = [i for i in candidates if diet_matches(i)]

        def score(item: 'MenuItem') -> float:
            restaurant = item.restaurant
            rating = restaurant.get_average_rating() if restaurant else 0.0
            category_weight = category_counts.get(item.category, 0)
            novelty_bonus = 2.0 if (restaurant and restaurant.id not in previously_ordered_restaurant_ids) else 0.0
            diet_bonus = 0.5 if diet_matches(item) else 0.0
            promo_bonus = (1.0 if item.is_todays_special else 0.0) + (1.0 if item.is_deal_of_day else 0.0)
            mostly_bonus = 0.5 if item.is_mostly_ordered else 0.0
            popularity = (item.order_count or 0) * 0.01
            return (
                category_weight * 1.0
                + rating * 0.8
                + novelty_bonus
                + diet_bonus
                + promo_bonus
                + mostly_bonus
                + popularity
            )

        candidates.sort(key=score, reverse=True)

        top_items = []
        seen_restaurants = set()

        for item in candidates:
            rid = item.restaurant_id
            if rid not in seen_restaurants:
                top_items.append(item)
                seen_restaurants.add(rid)
            if len(top_items) >= 5:
                break

        if len(top_items) < 5:
            for item in candidates:
                if item not in top_items:
                    top_items.append(item)
                if len(top_items) >= 5:
                    break

        return top_items[:5]
    except Exception as e:
        logger.error(f'Get recommendations error: {str(e)}')
        return []


