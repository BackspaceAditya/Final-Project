from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from datetime import datetime
from sqlalchemy import func

# This will be initialized in app.py
db = SQLAlchemy()

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(120), nullable=False)
    role = db.Column(db.String(20), nullable=False, default='customer')  # 'customer' or 'restaurant_owner'
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Customer specific fields
    phone = db.Column(db.String(20))
    address = db.Column(db.Text)
    dietary_restrictions = db.Column(db.Text)
    latitude = db.Column(db.Float)
    longitude = db.Column(db.Float)
    preferred_diet = db.Column(db.String(20), default='all')  # 'veg', 'non_veg', 'all'
    preferred_cuisines = db.Column(db.Text)  # Comma-separated list of cuisine types
    
    # Relationships
    restaurants = db.relationship('Restaurant', backref='owner', lazy=True)
    orders = db.relationship('Order', backref='customer', lazy=True)
    reviews = db.relationship('Review', backref='customer', lazy=True)
    favorites = db.relationship('Favorite', backref='customer', lazy=True)
    
    def __repr__(self):
        return f'<User {self.username}>'
    
    def get_preferred_cuisines_list(self):
        """Get preferred cuisines as a list"""
        if not self.preferred_cuisines:
            return []
        return [c.strip() for c in self.preferred_cuisines.split(',') if c.strip()]
    
    def set_preferred_cuisines_list(self, cuisines_list):
        """Set preferred cuisines from a list"""
        self.preferred_cuisines = ','.join(cuisines_list) if cuisines_list else None

class Restaurant(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text)
    cuisine_type = db.Column(db.String(50), nullable=False)
    address = db.Column(db.Text, nullable=False)
    phone = db.Column(db.String(20))
    image_url = db.Column(db.String(200))
    rating = db.Column(db.Float, default=0.0)
    delivery_time = db.Column(db.Integer, default=30)  # in minutes
    delivery_fee = db.Column(db.Float, default=2.99)
    minimum_order = db.Column(db.Float, default=10.0)
    is_active = db.Column(db.Boolean, default=True)
    latitude = db.Column(db.Float)
    longitude = db.Column(db.Float)
    owner_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    menu_items = db.relationship('MenuItem', back_populates='restaurant', lazy=True, cascade='all, delete-orphan')
    orders = db.relationship('Order', backref='restaurant', lazy=True)
    reviews = db.relationship('Review', backref='restaurant', lazy=True)
    favorites = db.relationship('Favorite', backref='restaurant', lazy=True)
    
    def __repr__(self):
        return f'<Restaurant {self.name}>'
    
    def get_average_rating(self):
        avg_rating = db.session.query(func.avg(Review.rating)).filter_by(restaurant_id=self.id).scalar()
        return round(avg_rating, 1) if avg_rating else 0.0
    
    def calculate_distance(self, user_lat, user_lng):
        """Calculate distance between restaurant and user in kilometers using Haversine formula"""
        if not self.latitude or not self.longitude or not user_lat or not user_lng:
            return float('inf')
        
        import math
        
        # Convert latitude and longitude from degrees to radians
        lat1, lon1, lat2, lon2 = map(math.radians, [self.latitude, self.longitude, user_lat, user_lng])
        
        # Haversine formula
        dlat = lat2 - lat1
        dlon = lon2 - lon1
        a = math.sin(dlat/2)**2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon/2)**2
        c = 2 * math.asin(math.sqrt(a))
        
        # Radius of earth in kilometers
        r = 6371
        return round(c * r, 2)

class MenuItem(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text)
    price = db.Column(db.Float, nullable=False)
    category = db.Column(db.String(50), nullable=False)  # 'Food' or 'Beverage'
    subcategory = db.Column(db.String(50))  # For beverages: 'Alcoholic' or 'Non-Alcoholic'
    food_type = db.Column(db.String(50))  # Appetizer, Main Course, Dessert, etc.
    image_url = db.Column(db.String(200))
    is_available = db.Column(db.Boolean, default=True)
    is_special = db.Column(db.Boolean, default=False)
    is_vegetarian = db.Column(db.Boolean, default=False)
    is_vegan = db.Column(db.Boolean, default=False)
    is_gluten_free = db.Column(db.Boolean, default=False)
    is_non_veg = db.Column(db.Boolean, default=False)
    is_todays_special = db.Column(db.Boolean, default=False)
    is_deal_of_day = db.Column(db.Boolean, default=False)
    deals_of_day = db.Column(db.Boolean, default=False)  # 40% discount deal
    restaurant_id = db.Column(db.Integer, db.ForeignKey('restaurant.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    order_count = db.Column(db.Integer, default=0)
    
    # Relationships
    restaurant = db.relationship('Restaurant', back_populates='menu_items')
    
    def __repr__(self):
        return f'<MenuItem {self.name}>'
    
    @property
    def is_mostly_ordered(self):
        """Check if item is mostly ordered (total quantity > 10 today)."""
        from datetime import datetime, timedelta
        # Use UTC day window for robustness
        now = datetime.utcnow()
        start_of_day = datetime(now.year, now.month, now.day)
        end_of_day = start_of_day + timedelta(days=1)

        total_qty_today = db.session.query(db.func.coalesce(db.func.sum(OrderItem.quantity), 0)).join(Order).filter(
            OrderItem.menu_item_id == self.id,
            Order.created_at >= start_of_day,
            Order.created_at < end_of_day
        ).scalar() or 0

        return total_qty_today > 10
    
    @property
    def display_category(self):
        """Get formatted category for display"""
        if self.category == 'Beverage' and self.subcategory:
            return f"{self.subcategory} Beverages"
        elif self.category == 'Food' and self.food_type:
            return self.food_type
        return self.category
    
    @property
    def discounted_price(self):
        """Get discounted price for deals of the day (40% off)"""
        if self.deals_of_day:
            return round(self.price * 0.6, 2)  # 40% discount
        return self.price

class Order(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    customer_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    restaurant_id = db.Column(db.Integer, db.ForeignKey('restaurant.id'), nullable=False)
    status = db.Column(db.String(20), default='pending')  # pending, confirmed, preparing, ready, delivered, cancelled
    total_amount = db.Column(db.Float, nullable=False)
    delivery_fee = db.Column(db.Float, default=0.0)
    tax_amount = db.Column(db.Float, default=0.0)
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    order_items = db.relationship('OrderItem', backref='order', lazy=True, cascade='all, delete-orphan')
    
    def __repr__(self):
        return f'<Order {self.id}>'

class OrderItem(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey('order.id'), nullable=False)
    menu_item_id = db.Column(db.Integer, db.ForeignKey('menu_item.id'), nullable=False)
    quantity = db.Column(db.Integer, nullable=False)
    price = db.Column(db.Float, nullable=False)  # Price at time of order
    special_instructions = db.Column(db.Text)
    
    # Relationships
    menu_item = db.relationship('MenuItem', backref='order_items')
    
    def __repr__(self):
        return f'<OrderItem {self.id}>'

class Review(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    customer_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    restaurant_id = db.Column(db.Integer, db.ForeignKey('restaurant.id'), nullable=False)
    order_id = db.Column(db.Integer, db.ForeignKey('order.id'), nullable=False)  # Must have ordered to review
    rating = db.Column(db.Integer, nullable=False)  # 1-5 stars
    comment = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    order = db.relationship('Order', backref='reviews')
    
    def __repr__(self):
        return f'<Review {self.id}>'
    
    @staticmethod
    def can_review(customer_id, restaurant_id):
        """Check if customer can review restaurant (must have completed order)"""
        completed_order = Order.query.filter_by(
            customer_id=customer_id,
            restaurant_id=restaurant_id,
            status='delivered'
        ).first()
        return completed_order is not None

class Favorite(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    customer_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    restaurant_id = db.Column(db.Integer, db.ForeignKey('restaurant.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    __table_args__ = (db.UniqueConstraint('customer_id', 'restaurant_id', name='unique_favorite'),)
    
    def __repr__(self):
        return f'<Favorite {self.id}>'

class Cart(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    customer_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    menu_item_id = db.Column(db.Integer, db.ForeignKey('menu_item.id'), nullable=False)
    quantity = db.Column(db.Integer, nullable=False)
    special_instructions = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    customer = db.relationship('User', backref='cart_items')
    menu_item = db.relationship('MenuItem', backref='cart_items')
    
    def __repr__(self):
        return f'<Cart {self.id}>'

class Ticket(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    customer_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    restaurant_id = db.Column(db.Integer, db.ForeignKey('restaurant.id'), nullable=False)
    order_id = db.Column(db.Integer, db.ForeignKey('order.id'), nullable=False)
    subject = db.Column(db.String(200), nullable=False)
    message = db.Column(db.Text, nullable=False)
    status = db.Column(db.String(20), default='open')  # 'open', 'in_progress', 'resolved', 'closed'
    priority = db.Column(db.String(10), default='medium')  # 'low', 'medium', 'high', 'urgent'
    ticket_type = db.Column(db.String(20), default='complaint')  # 'complaint', 'suggestion', 'inquiry'
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    customer = db.relationship('User', backref='tickets')
    restaurant = db.relationship('Restaurant', backref='tickets')
    order = db.relationship('Order', backref='tickets')
    replies = db.relationship('TicketReply', backref='ticket', lazy=True, cascade='all, delete-orphan')
    
    def __repr__(self):
        return f'<Ticket {self.id}>'
    
    @property
    def is_open(self):
        return self.status in ['open', 'in_progress']
    
    @property
    def last_reply(self):
        if self.replies:
            return max(self.replies, key=lambda r: r.created_at)
        return None

class TicketReply(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    ticket_id = db.Column(db.Integer, db.ForeignKey('ticket.id'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    message = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    user = db.relationship('User', backref='ticket_replies')
    
    def __repr__(self):
        return f'<TicketReply {self.id}>'