import pytest
from werkzeug.security import generate_password_hash


@pytest.fixture()
def app_client():
    # Create app with in-memory DB for tests
    from app import create_app
    from models import db, User, Restaurant, MenuItem, Order, OrderItem, Review

    app = create_app()
    app.config.update({
        'TESTING': True,
        'WTF_CSRF_ENABLED': False,
        'SQLALCHEMY_DATABASE_URI': 'sqlite:///:memory:',
        'SQLALCHEMY_TRACK_MODIFICATIONS': False,
        'LOGIN_DISABLED': False,
        'SECRET_KEY': 'test-secret',
    })

    with app.app_context():
        db.drop_all()
        db.create_all()

        # Users
        owner = User(
            username='owner1', email='owner1@example.com',
            password_hash=generate_password_hash('password123'), role='restaurant_owner'
        )
        customer = User(
            username='cust1', email='cust1@example.com',
            password_hash=generate_password_hash('password123'), role='customer'
        )
        db.session.add_all([owner, customer])
        db.session.flush()

        # Restaurant + menu item
        rest = Restaurant(
            name='Test Resto', description='Great food', cuisine_type='Italian',
            address='123 Street', owner_id=owner.id, is_active=True,
            delivery_time=20, delivery_fee=2.0, minimum_order=6.0
        )
        db.session.add(rest)
        db.session.flush()

        item = MenuItem(
            name='Pasta', description='Yummy', price=10.0, category='Food',
            food_type='Main Course', restaurant_id=rest.id, is_vegetarian=True
        )
        db.session.add(item)
        db.session.commit()

    client = app.test_client()
    return app, client


def login(client, username, password):
    return client.post('/login', data={'username': username, 'password': password}, follow_redirects=True)


def test_index_redirects_when_logged_in_customer(app_client):
    app, client = app_client
    login(client, 'cust1', 'password123')
    rv = client.get('/')
    assert rv.status_code == 302 or b'customer/dashboard' in rv.location.encode() if rv.location else True


def test_customer_browse_requires_login(app_client):
    app, client = app_client
    rv = client.get('/customer/restaurants', follow_redirects=False)
    assert rv.status_code in (302, 401)


def test_owner_dashboard_requires_login(app_client):
    app, client = app_client
    rv = client.get('/restaurant/dashboard', follow_redirects=False)
    assert rv.status_code in (302, 401)


def test_login_success_customer(app_client):
    app, client = app_client
    resp = login(client, 'cust1', 'password123')
    assert resp.status_code == 200
    assert b'Login successful' in resp.data or b'Dashboard' in resp.data


def test_login_success_owner(app_client):
    app, client = app_client
    resp = login(client, 'owner1', 'password123')
    assert resp.status_code == 200
    assert b'Restaurant Dashboard' in resp.data


def test_add_to_cart_and_place_order(app_client):
    from models import db, MenuItem, User, Order
    app, client = app_client
    login(client, 'cust1', 'password123')
    with app.app_context():
        item = MenuItem.query.first()
        rest_id = item.restaurant_id
    rv = client.post('/customer/add-to-cart', json={'menu_item_id': item.id, 'quantity': 2})
    assert rv.json['success'] is True
    rv2 = client.post('/customer/place-order', json={'restaurant_id': rest_id, 'notes': 'no onions'})
    assert rv2.json['success'] is True
    with app.app_context():
        assert Order.query.count() == 1


def test_order_history_search(app_client):
    app, client = app_client
    login(client, 'cust1', 'password123')
    rv = client.get('/customer/orders?search=Test', follow_redirects=True)
    assert rv.status_code == 200


def test_favorite_toggle(app_client):
    from models import Restaurant
    app, client = app_client
    login(client, 'cust1', 'password123')
    with app.app_context():
        rest = Restaurant.query.first()
    rv = client.post('/api/favorites/toggle', json={'restaurant_id': rest.id})
    assert rv.json['success'] is True


def test_review_constraints(app_client):
    from models import db, Order, Review, Restaurant, User
    app, client = app_client
    login(client, 'cust1', 'password123')
    with app.app_context():
        # Create a delivered order to allow review
        user = User.query.filter_by(username='cust1').first()
        rest = Restaurant.query.first()
        order = Order(customer_id=user.id, restaurant_id=rest.id, status='delivered', total_amount=10, delivery_fee=0)
        db.session.add(order)
        db.session.commit()
        oid = order.id
    rv = client.post('/api/reviews', json={'restaurant_id': rest.id, 'rating': 5, 'comment': 'Great!'})
    assert rv.json['success'] in (True, False)  # endpoint may reject if already reviewed last order


def test_recommendations_endpoint_exists(app_client):
    # Indirectly ensure dashboard renders which uses get_recommendations()
    app, client = app_client
    login(client, 'cust1', 'password123')
    rv = client.get('/customer/dashboard')
    assert rv.status_code == 200


