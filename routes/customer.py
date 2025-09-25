from flask import render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_required, current_user
from sqlalchemy import or_, func
from sqlalchemy.orm import joinedload
import logging

from models import db, Restaurant, MenuItem, Order, Review, Favorite, Cart, Ticket, TicketReply, OrderItem
from utils import (
    role_required,
    validate_json_request,
    sanitize_input,
    validate_quantity,
    get_recommendations,
)

logger = logging.getLogger(__name__)


def register_customer_routes(app):
    @app.route('/customer/dashboard')
    @login_required
    @role_required('customer')
    def customer_dashboard():
        try:
            restaurants = Restaurant.query.filter_by(is_active=True).all()
            favorites = [fav.restaurant for fav in current_user.favorites]
            recent_orders = Order.query.filter_by(customer_id=current_user.id).order_by(Order.created_at.desc()).limit(5).all()

            recommendations = get_recommendations(current_user.id)
            deals_of_day = MenuItem.query.filter_by(deals_of_day=True, is_available=True).limit(8).all()

            return render_template(
                'customer/dashboard.html',
                restaurants=restaurants,
                favorites=favorites,
                recent_orders=recent_orders,
                recommendations=recommendations,
                deals_of_day=deals_of_day,
            )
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
                query = query.filter(
                    or_(
                        Restaurant.name.contains(search),
                        Restaurant.cuisine_type.contains(search),
                        Restaurant.address.contains(search),
                    )
                )

            if cuisine:
                query = query.filter_by(cuisine_type=cuisine)

            restaurants = query.all()

            if min_price is not None or max_price is not None:
                filtered_restaurants = []
                for restaurant in restaurants:
                    min_item_price = (
                        db.session.query(func.min(MenuItem.price))
                        .filter_by(restaurant_id=restaurant.id, is_available=True)
                        .scalar()
                    )
                    if min_item_price is not None:
                        if min_price is not None and min_item_price < min_price:
                            continue
                        if max_price is not None and min_item_price > max_price:
                            continue
                        filtered_restaurants.append(restaurant)
                restaurants = filtered_restaurants

            if diet_filter == 'veg':
                filtered_restaurants = []
                for restaurant in restaurants:
                    has_veg_items = MenuItem.query.filter_by(
                        restaurant_id=restaurant.id, is_vegetarian=True, is_available=True
                    ).first()
                    if has_veg_items:
                        filtered_restaurants.append(restaurant)
                restaurants = filtered_restaurants
            elif diet_filter == 'non_veg':
                filtered_restaurants = []
                for restaurant in restaurants:
                    has_non_veg_items = MenuItem.query.filter_by(
                        restaurant_id=restaurant.id, is_non_veg=True, is_available=True
                    ).first()
                    if has_non_veg_items:
                        filtered_restaurants.append(restaurant)
                restaurants = filtered_restaurants

            user_lat = current_user.latitude
            user_lng = current_user.longitude
            for restaurant in restaurants:
                if user_lat and user_lng:
                    restaurant.distance = restaurant.calculate_distance(user_lat, user_lng)
                else:
                    restaurant.distance = float('inf')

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

            favorite_restaurant_ids = set()
            for fav in current_user.favorites:
                favorite_restaurant_ids.add(fav.restaurant_id)

            return render_template(
                'customer/restaurants.html',
                restaurants=restaurants,
                cuisines=cuisines,
                current_search=search,
                current_cuisine=cuisine,
                current_sort=sort_by,
                favorite_restaurant_ids=favorite_restaurant_ids,
                current_diet=diet_filter,
                current_min_price=min_price,
                current_max_price=max_price,
                user_has_location=bool(user_lat and user_lng),
            )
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

            categories = {}
            for item in menu_items:
                if item.category not in categories:
                    categories[item.category] = []
                categories[item.category].append(item)

            is_favorite = (
                Favorite.query.filter_by(customer_id=current_user.id, restaurant_id=restaurant_id).first()
                is not None
            )

            reviews = (
                Review.query.filter_by(restaurant_id=restaurant_id)
                .order_by(Review.created_at.desc())
                .limit(10)
                .all()
            )

            return render_template(
                'customer/restaurant_menu.html',
                restaurant=restaurant,
                categories=categories,
                is_favorite=is_favorite,
                reviews=reviews,
            )
        except Exception as e:
            logger.error(f'Restaurant menu error: {str(e)}')
            flash('An error occurred loading the menu', 'error')
            return redirect(url_for('browse_restaurants'))

    @app.route('/customer/add-to-cart', methods=['POST'])
    @login_required
    @role_required('customer')
    def add_to_cart():
        try:
            is_valid_json, json_error = validate_json_request()
            if not is_valid_json:
                return jsonify({'success': False, 'message': json_error})

            data = request.get_json()
            menu_item_id = data.get('menu_item_id')
            quantity = data.get('quantity', 1)
            special_instructions = sanitize_input(data.get('special_instructions', ''))

            if not menu_item_id:
                return jsonify({'success': False, 'message': 'Menu item ID is required'})

            try:
                menu_item_id = int(menu_item_id)
            except (ValueError, TypeError):
                return jsonify({'success': False, 'message': 'Invalid menu item ID format'})

            is_valid_qty, qty_error = validate_quantity(quantity)
            if not is_valid_qty:
                return jsonify({'success': False, 'message': qty_error})

            menu_item = MenuItem.query.get(menu_item_id)
            if not menu_item:
                return jsonify({'success': False, 'message': 'Menu item not found'})

            if not menu_item.restaurant or not menu_item.restaurant.is_active:
                return jsonify({'success': False, 'message': 'Restaurant is not available'})

            if not menu_item.is_available:
                return jsonify({'success': False, 'message': 'Item is currently unavailable'})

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
                    special_instructions=special_instructions,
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
            cart_items = (
                Cart.query.filter_by(customer_id=current_user.id)
                .options(joinedload(Cart.menu_item).joinedload(MenuItem.restaurant))
                .all()
            )

            total = 0
            restaurant_items = {}

            for item in cart_items:
                restaurant = item.menu_item.restaurant
                if restaurant.id not in restaurant_items:
                    restaurant_items[restaurant.id] = {
                        'restaurant': restaurant,
                        'cart_items': [],
                        'subtotal': 0,
                    }

                item_price = item.menu_item.discounted_price if item.menu_item.deals_of_day else item.menu_item.price
                item_total = item_price * item.quantity
                item_data = {
                    'cart_item': item,
                    'total': item_total,
                    'discounted_price': item_price,
                    'original_price': item.menu_item.price,
                    'is_deal': item.menu_item.deals_of_day,
                }
                restaurant_items[restaurant.id]['cart_items'].append(item_data)
                restaurant_items[restaurant.id]['subtotal'] += item_total
                total += item_total

            logger.info(
                f"Cart data - restaurant_items type: {type(restaurant_items)}, keys: {list(restaurant_items.keys()) if restaurant_items else 'empty'}"
            )

            for restaurant_id, data in restaurant_items.items():
                logger.info(
                    f"Restaurant {restaurant_id}: {data.keys()}, cart_items count: {len(data.get('cart_items', []))}"
                )

            return render_template('customer/cart.html', restaurant_items=restaurant_items, total=total)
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
            is_valid_json, json_error = validate_json_request()
            if not is_valid_json:
                return jsonify({'success': False, 'message': json_error})

            data = request.get_json()
            restaurant_id = data.get('restaurant_id')
            notes = sanitize_input(data.get('notes', ''))

            if not restaurant_id:
                return jsonify({'success': False, 'message': 'Restaurant ID is required'})

            try:
                restaurant_id = int(restaurant_id)
            except (ValueError, TypeError):
                return jsonify({'success': False, 'message': 'Invalid restaurant ID format'})

            restaurant = Restaurant.query.get(restaurant_id)
            if not restaurant:
                return jsonify({'success': False, 'message': 'Restaurant not found'})
            if not restaurant.is_active:
                return jsonify({'success': False, 'message': 'Restaurant is currently unavailable'})

            cart_items = (
                Cart.query.join(MenuItem)
                .filter(Cart.customer_id == current_user.id, MenuItem.restaurant_id == restaurant_id)
                .options(joinedload(Cart.menu_item))
                .all()
            )

            if not cart_items:
                return jsonify({'success': False, 'message': 'No items in cart for this restaurant'})

            for cart_item in cart_items:
                if not cart_item.menu_item.is_available:
                    return jsonify({'success': False, 'message': f'Item "{cart_item.menu_item.name}" is no longer available'})
                if not cart_item.menu_item.restaurant.is_active:
                    return jsonify({'success': False, 'message': 'Restaurant is no longer available'})

            subtotal = 0
            logger.info(f'Processing {len(cart_items)} cart items for restaurant {restaurant_id}')
            for cart_item in cart_items:
                logger.info(
                    f'Cart item: {cart_item.menu_item.name}, price: {cart_item.menu_item.price}, quantity: {cart_item.quantity}'
                )
                item_total = cart_item.menu_item.price * cart_item.quantity
                subtotal += item_total
                logger.info(f'Item total: {item_total}, running subtotal: {subtotal}')

            restaurant = Restaurant.query.get(restaurant_id)
            delivery_fee = restaurant.delivery_fee if restaurant else 0

            total_amount = subtotal + delivery_fee

            order = Order(
                customer_id=current_user.id,
                restaurant_id=restaurant_id,
                notes=notes,
                status='pending',
                total_amount=total_amount,
                delivery_fee=delivery_fee,
                tax_amount=0.0,
            )
            db.session.add(order)
            db.session.flush()

            for cart_item in cart_items:
                order_item = OrderItem(
                    order_id=order.id,
                    menu_item_id=cart_item.menu_item_id,
                    quantity=cart_item.quantity,
                    price=cart_item.menu_item.price,
                    special_instructions=cart_item.special_instructions,
                )
                db.session.add(order_item)
                try:
                    menu_item_ref = cart_item.menu_item
                    if menu_item_ref is not None:
                        current_count = menu_item_ref.order_count or 0
                        menu_item_ref.order_count = current_count + cart_item.quantity
                except Exception:
                    logger.warning('Failed to increment order_count for menu item %s', cart_item.menu_item_id)
                db.session.delete(cart_item)

            logger.info(
                f'Order calculation: Subtotal={subtotal}, Delivery={delivery_fee}, Total={total_amount}'
            )
            logger.info(
                f'Order created: ID={order.id}, Total={order.total_amount}, Subtotal={subtotal}, Delivery={delivery_fee}'
            )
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

    @app.route('/customer/ticket/create/<int:order_id>', methods=['GET', 'POST'])
    @login_required
    @role_required('customer')
    def create_ticket(order_id):
        try:
            order = Order.query.filter_by(id=order_id, customer_id=current_user.id).first_or_404()

            if request.method == 'POST':
                subject = sanitize_input(request.form.get('subject', ''))
                message = sanitize_input(request.form.get('message', ''))
                ticket_type = request.form.get('ticket_type', 'complaint')
                priority = request.form.get('priority', 'medium')

                if not subject or len(subject.strip()) < 5:
                    flash('Subject must be at least 5 characters long', 'error')
                    return render_template('customer/create_ticket.html', order=order)

                if not message or len(message.strip()) < 10:
                    flash('Message must be at least 10 characters long', 'error')
                    return render_template('customer/create_ticket.html', order=order)

                if ticket_type not in ['complaint', 'suggestion', 'inquiry']:
                    flash('Invalid ticket type', 'error')
                    return render_template('customer/create_ticket.html', order=order)

                if priority not in ['low', 'medium', 'high', 'urgent']:
                    flash('Invalid priority level', 'error')
                    return render_template('customer/create_ticket.html', order=order)

                existing_ticket = Ticket.query.filter_by(order_id=order_id).first()
                if existing_ticket:
                    flash('A ticket already exists for this order', 'error')
                    return redirect(url_for('view_ticket', ticket_id=existing_ticket.id))

                ticket = Ticket(
                    customer_id=current_user.id,
                    restaurant_id=order.restaurant_id,
                    order_id=order_id,
                    subject=subject.strip(),
                    message=message.strip(),
                    ticket_type=ticket_type,
                    priority=priority,
                )

                db.session.add(ticket)
                db.session.commit()

                flash('Ticket created successfully! The restaurant owner will respond soon.', 'success')
                logger.info(f'Ticket created: {ticket.id} for order {order_id} by user {current_user.username}')
                return redirect(url_for('view_ticket', ticket_id=ticket.id))

            return render_template('customer/create_ticket.html', order=order)
        except Exception as e:
            logger.error(f'Create ticket error: {str(e)}')
            flash('An error occurred while creating the ticket', 'error')
            return redirect(url_for('order_history'))

    @app.route('/customer/ticket/<int:ticket_id>')
    @login_required
    @role_required('customer')
    def view_ticket(ticket_id):
        try:
            ticket = Ticket.query.filter_by(id=ticket_id, customer_id=current_user.id).first_or_404()
            return render_template('customer/view_ticket.html', ticket=ticket)
        except Exception as e:
            logger.error(f'View ticket error: {str(e)}')
            flash('Ticket not found', 'error')
            return redirect(url_for('order_history'))

    @app.route('/customer/tickets')
    @login_required
    @role_required('customer')
    def customer_tickets():
        try:
            page = request.args.get('page', 1, type=int)
            status_filter = request.args.get('status', '')

            query = Ticket.query.filter_by(customer_id=current_user.id)

            if status_filter:
                query = query.filter_by(status=status_filter)

            tickets = query.order_by(Ticket.created_at.desc()).paginate(page=page, per_page=10, error_out=False)

            # Status counts for summary cards
            base = Ticket.query.filter_by(customer_id=current_user.id)
            status_counts = {
                'all': base.count(),
                'open': base.filter_by(status='open').count(),
                'in_progress': base.filter_by(status='in_progress').count(),
                'resolved': base.filter_by(status='resolved').count(),
                'closed': base.filter_by(status='closed').count(),
            }

            return render_template('customer/tickets.html', tickets=tickets, status_filter=status_filter, status_counts=status_counts)
        except Exception as e:
            logger.error(f'Customer tickets error: {str(e)}')
            flash('An error occurred loading your tickets', 'error')
            return render_template('customer/tickets.html', tickets=None, status_filter='', status_counts={'all':0,'open':0,'in_progress':0,'resolved':0,'closed':0})

    @app.route('/api/ticket/reply', methods=['POST'])
    @login_required
    @role_required('customer')
    def add_ticket_reply():
        try:
            data = request.get_json()
            ticket_id = data.get('ticket_id')
            message = sanitize_input(data.get('message', ''))

            if not message or len(message.strip()) < 5:
                return jsonify({'success': False, 'message': 'Message must be at least 5 characters long'})

            ticket = Ticket.query.filter_by(id=ticket_id, customer_id=current_user.id).first()
            if not ticket:
                return jsonify({'success': False, 'message': 'Ticket not found'})

            reply = TicketReply(ticket_id=ticket_id, user_id=current_user.id, message=message.strip())

            db.session.add(reply)

            if ticket.status == 'open':
                ticket.status = 'in_progress'

            db.session.commit()

            return jsonify({'success': True, 'message': 'Reply added successfully'})
        except Exception as e:
            logger.error(f'Add ticket reply error: {str(e)}')
            return jsonify({'success': False, 'message': 'Failed to add reply'})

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

            for oi in prev_order.order_items:
                existing = Cart.query.filter_by(customer_id=current_user.id, menu_item_id=oi.menu_item_id).first()
                if existing:
                    existing.quantity += oi.quantity
                else:
                    db.session.add(
                        Cart(
                            customer_id=current_user.id,
                            menu_item_id=oi.menu_item_id,
                            quantity=oi.quantity,
                            special_instructions=oi.special_instructions,
                        )
                    )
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

            order = Order.query.filter_by(
                id=order_id,
                customer_id=current_user.id,
                restaurant_id=restaurant_id,
                status='delivered',
            ).first()

            if not order:
                return jsonify({'success': False, 'message': 'You can only review restaurants where you have completed orders'})

            existing_review = Review.query.filter_by(order_id=order_id).first()
            if existing_review:
                return jsonify({'success': False, 'message': 'You have already reviewed this order'})

            review = Review(
                customer_id=current_user.id,
                restaurant_id=restaurant_id,
                order_id=order_id,
                rating=rating,
                comment=comment,
            )

            db.session.add(review)

            restaurant = Restaurant.query.get(restaurant_id)
            restaurant.rating = restaurant.get_average_rating()

            db.session.commit()

            return jsonify({'success': True, 'message': 'Review added successfully'})
        except Exception as e:
            logger.error(f'Add review error: {str(e)}')
            return jsonify({'success': False, 'message': 'Failed to add review'})

    @app.route('/api/reviews', methods=['POST'])
    @login_required
    @role_required('customer')
    def add_review_simple():
        try:
            data = request.get_json()
            restaurant_id = data.get('restaurant_id')
            rating = data.get('rating')
            comment = data.get('comment', '')

            order = (
                Order.query.filter_by(
                    customer_id=current_user.id,
                    restaurant_id=restaurant_id,
                    status='delivered',
                )
                .order_by(Order.created_at.desc())
                .first()
            )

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
                comment=comment,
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
            completed_orders = Order.query.filter_by(
                customer_id=current_user.id,
                restaurant_id=restaurant_id,
                status='delivered',
            ).all()

            reviewable_orders = []
            for order in completed_orders:
                existing_review = Review.query.filter_by(order_id=order.id).first()
                if not existing_review:
                    reviewable_orders.append(
                        {
                            'order_id': order.id,
                            'order_date': order.created_at.strftime('%Y-%m-%d %H:%M'),
                            'total_amount': order.total_amount,
                        }
                    )

            return jsonify({'can_review': len(reviewable_orders) > 0, 'reviewable_orders': reviewable_orders})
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
            action = data.get('action')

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


