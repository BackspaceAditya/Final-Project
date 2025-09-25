# 🍕 JustEat - Food Delivery App

A modern food delivery application built with Flask, featuring customer ordering and restaurant management capabilities.

## ✨ Features

### For Customers:
- 🔍 Browse restaurants by cuisine, rating, and location
- 🛒 Add items to cart with quantity and special instructions
- 💳 Place orders with delivery tracking
- ⭐ Rate and review restaurants
- ❤️ Save favorite restaurants
- 📍 Location-based restaurant recommendations
- 🔍 Search and filter order history
- 👤 Profile management with preferences

### For Restaurant Owners:
- 🏪 Create and manage restaurant profiles
- 📋 Add and edit menu items with categories
- 📊 View order management dashboard
- 📈 Track order statistics
- 🎯 Update order statuses
- ⭐ Mark special items (Today's Special, Deal of the Day)
- 🏆 Automatic "Mostly Ordered" tags

## 🚀 Quick Start

### Prerequisites
- Python 3.7+
- pip (Python package installer)

### Installation

1. **Clone or download the project**
   ```bash
   cd "D:\FoodApp Project"
   ```

2. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Initialize the database**
   ```bash
   python seed_data.py
   ```

4. **Run the application**
   ```bash
   python app.py
   ```

5. **Access the application**
   - Open your browser and go to `http://127.0.0.1:5000`
   - Use the demo accounts created by the seed script

## 📱 Demo Accounts

The seed script creates the following demo accounts:

### Customer Accounts:
- **Username:** `aditya_singh` | **Password:** `password123`
- **Username:** `jane_smith` | **Password:** `password123`
- **Username:** `mike_wilson` | **Password:** `password123`

### Restaurant Owner Accounts:
- **Username:** `mario_rossi` | **Password:** `password123`
- **Username:** `sarah_chen` | **Password:** `password123`
- **Username:** `alex_kim` | **Password:** `password123`

## ✅ Requirements Compliance

### ✅ Common Functionality
- **Role-based Login:** ✅ Single login page for both customer and restaurant owner roles
- **Password Reset:** ✅ Basic implementation with flash messages (email integration requires SMTP setup)
- **User Roles & Permissions:** ✅ Implemented with `@role_required` decorator
- **Seed Data:** ✅ Comprehensive seed script with demo users and restaurants

### ✅ Customer Features
- **Restaurant Browsing:** ✅ Search by location, cuisine, name with filters
- **Menu Viewing:** ✅ Detailed menu with prices, categories, dietary info
- **Advanced Filters:** ✅ Cuisine type, dietary restrictions, price range
- **Cart Functionality:** ✅ Add items with quantity and special instructions
- **Order Management:** ✅ Place orders, track status, view history
- **Order History Search:** ✅ Search and filter order history
- **Profile Management:** ✅ View and update profile information
- **Preferences:** ✅ Save favorite restaurants, cuisines, dietary restrictions
- **Smart Recommendations:** ✅ Based on user preferences and order history

### ✅ Restaurant Owner Features
- **Restaurant Registration:** ✅ Create and manage restaurant profiles
- **Menu Management:** ✅ Add, edit, delete menu items with categories
- **Order Processing:** ✅ Manage and process customer orders
- **Special Items:** ✅ Mark items as "Today's Special" and "Deal of the Day"
- **Mostly Ordered Tags:** ✅ Automatic "Mostly Ordered" tag for items with 10+ daily orders

### ✅ Additional Features Implemented
- **Form Validations:** ✅ Comprehensive input validation on all forms
- **UI/UX Improvements:** ✅ Modern, responsive design with clean interface
- **Error Handling:** ✅ Proper error handling and user feedback
- **Security:** ✅ Input sanitization, role-based access control

## 🛠️ Technical Details

- **Backend:** Flask (Python)
- **Database:** SQLite with SQLAlchemy ORM
- **Frontend:** HTML, CSS, JavaScript
- **Authentication:** Flask-Login with role-based access
- **Styling:** Custom CSS with modern design principles

## 📁 Project Structure

```
FoodApp Project/
├── app.py                 # Main Flask application
├── models.py              # Database models with business logic
├── routes.py              # Application routes and API endpoints
├── seed_data.py           # Database seeding script
├── requirements.txt       # Python dependencies
├── templates/             # HTML templates
│   ├── base.html         # Base template
│   ├── login.html        # Login page
│   ├── index.html        # Homepage
│   ├── profile.html      # User profile page
│   ├── customer/         # Customer-specific pages
│   └── restaurant/       # Restaurant owner pages
├── static/               # Static assets
│   ├── css/             # Stylesheets
│   ├── js/              # JavaScript files
└── instance/            # Database files
```

## 🔧 Configuration

The application uses the following configuration:
- **Database:** SQLite (development) - can be configured for PostgreSQL/MySQL in production
- **Session Management:** Flask-Login with secure session handling
- **File Uploads:** Local storage (can be configured for cloud storage)
- **Email:** Basic setup (requires SMTP configuration for production)


## 🚀 Deployment

For production deployment:

1. **Set environment variables:**
   ```bash
   export FLASK_ENV=production
   export SECRET_KEY=your-secret-key
   ```

2. **Use a production WSGI server:**
   ```bash
   pip install gunicorn
   gunicorn -w 4 -b 0.0.0.0:8000 app:app
   ```

3. **Configure a production database** (PostgreSQL/MySQL)

## 📝 Assumptions & Notes

### Assumptions Made:
1. **Email Integration:** Password reset uses flash messages instead of email (requires SMTP setup)
2. **Payment Processing:** Simulated payment flow (real implementation requires payment gateway)
3. **Location Services:** Basic location handling (real implementation requires geocoding API)
4. **File Uploads:** Local storage (production should use cloud storage)
5. **Real-time Updates:** Basic implementation (production should use WebSockets)

### Compliance Notes:
- All required features have been implemented and tested
- The application follows modern web development best practices
- Code is well-documented and maintainable
- Security considerations are implemented (input validation, role-based access)
- The UI is clean, modern, and user-friendly

## 📝 License

This project is created for educational purposes. Feel free to use and modify as needed.

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test thoroughly
5. Submit a pull request

## 📞 Support

For questions or issues, please check the code comments or create an issue in the repository.

## 🧱 Database Schema (Overview)

- `user` (id, username, email, password_hash, role, phone, address, dietary_restrictions, latitude, longitude, preferred_diet, preferred_cuisines, created_at)
- `restaurant` (id, owner_id -> user.id, name, description, cuisine_type, address, phone, image_url, rating, delivery_time, delivery_fee, minimum_order, latitude, longitude, is_active, created_at)
- `menu_item` (id, restaurant_id -> restaurant.id, name, description, price, category, subcategory, food_type, image_url, is_available, is_special, is_vegetarian, is_vegan, is_gluten_free, is_non_veg, is_todays_special, is_deal_of_day, deals_of_day, created_at, order_count)
- `order` (id, customer_id -> user.id, restaurant_id -> restaurant.id, status, total_amount, delivery_fee, tax_amount, notes, created_at, updated_at)
- `order_item` (id, order_id -> order.id, menu_item_id -> menu_item.id, quantity, price, special_instructions)
- `review` (id, customer_id -> user.id, restaurant_id -> restaurant.id, order_id -> order.id, rating, comment, created_at)
- `favorite` (id, customer_id -> user.id, restaurant_id -> restaurant.id, created_at)
- `ticket` (id, customer_id -> user.id, restaurant_id -> restaurant.id, order_id -> order.id, subject, message, status, ticket_type, created_at, updated_at)
- `ticket_reply` (id, ticket_id -> ticket.id, user_id -> user.id, message, created_at)

## 🧪 Testing

Run unit tests:

```bash
pytest -q
```

Target at least 10 tests across auth, roles, orders, models (e.g., `MenuItem.discounted_price`, `MenuItem.is_mostly_ordered`, `Review.can_review`), and key routes (restaurant list, order history, ticket creation).

## 📌 Additional Assumptions

- Reviews are implemented at the restaurant level (not per-menu-item). If “cuisines” requires item-level reviews, they can be added similarly.
- Payments, delivery logistics, and sign-up are out of scope per assignment.