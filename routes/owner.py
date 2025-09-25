from flask import render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_required, current_user
import logging

from models import db, Restaurant, MenuItem, Order, Ticket, TicketReply, Review
from utils import role_required, validate_phone, sanitize_input, validate_restaurant_name

logger = logging.getLogger(__name__)


def register_owner_routes(app):
    @app.route('/restaurant/dashboard')
    @login_required
    @role_required('restaurant_owner')
    def restaurant_dashboard():
        try:
            restaurants = Restaurant.query.filter_by(owner_id=current_user.id).all()

            total_orders = Order.query.join(Restaurant).filter(Restaurant.owner_id == current_user.id).count()
            pending_orders = (
                Order.query.join(Restaurant)
                .filter(Restaurant.owner_id == current_user.id, Order.status == 'pending')
                .count()
            )

            recent_orders = (
                Order.query.join(Restaurant)
                .filter(Restaurant.owner_id == current_user.id)
                .order_by(Order.created_at.desc())
                .limit(10)
                .all()
            )

            # Recent reviews for restaurants owned by current user
            recent_reviews = (
                Review.query.join(Restaurant, Review.restaurant_id == Restaurant.id)
                .filter(Restaurant.owner_id == current_user.id)
                .order_by(Review.created_at.desc())
                .limit(10)
                .all()
            )

            return render_template(
                'restaurant/dashboard.html',
                restaurants=restaurants,
                total_orders=total_orders,
                pending_orders=pending_orders,
                recent_orders=recent_orders,
                recent_reviews=recent_reviews,
            )
        except Exception as e:
            logger.error(f'Restaurant dashboard error: {str(e)}')
            flash('An error occurred loading the dashboard', 'error')
            return render_template(
                'restaurant/dashboard.html',
                restaurants=[],
                total_orders=0,
                pending_orders=0,
                recent_orders=[],
            )

    @app.route('/restaurant/create', methods=['GET', 'POST'])
    @login_required
    @role_required('restaurant_owner')
    def create_restaurant():
        if request.method == 'POST':
            try:
                data = request.get_json() if request.is_json else request.form

                name = sanitize_input(data.get('name', ''))
                is_valid_name, name_error = validate_restaurant_name(name)
                if not is_valid_name:
                    flash(name_error, 'error')
                    return render_template('restaurant/create_restaurant.html')

                description = sanitize_input(data.get('description', ''))
                if not description or len(description) < 10:
                    flash('Description must be at least 10 characters long', 'error')
                    return render_template('restaurant/create_restaurant.html')
                if len(description) > 500:
                    flash('Description must be less than 500 characters', 'error')
                    return render_template('restaurant/create_restaurant.html')

                cuisine_type = sanitize_input(data.get('cuisine_type', ''))
                valid_cuisines = ['Italian', 'American', 'Japanese', 'Mexican', 'Indian', 'Chinese', 'Thai', 'Mediterranean']
                if not cuisine_type or cuisine_type not in valid_cuisines:
                    flash('Please select a valid cuisine type', 'error')
                    return render_template('restaurant/create_restaurant.html')

                address = sanitize_input(data.get('address', ''))
                if not address or len(address) < 10:
                    flash('Address must be at least 10 characters long', 'error')
                    return render_template('restaurant/create_restaurant.html')
                if len(address) > 200:
                    flash('Address must be less than 200 characters', 'error')
                    return render_template('restaurant/create_restaurant.html')

                phone = sanitize_input(data.get('phone', ''))
                if not phone or not validate_phone(phone):
                    flash('Phone number must be at least 10 digits', 'error')
                    return render_template('restaurant/create_restaurant.html')

                try:
                    delivery_time = int(data.get('delivery_time', 30))
                    if delivery_time < 15 or delivery_time > 120:
                        flash('Delivery time must be between 15 and 120 minutes', 'error')
                        return render_template('restaurant/create_restaurant.html')
                except (ValueError, TypeError):
                    flash('Invalid delivery time format', 'error')
                    return render_template('restaurant/create_restaurant.html')

                try:
                    delivery_fee = float(data.get('delivery_fee', 0))
                    if delivery_fee < 0 or delivery_fee > 100:
                        flash('Delivery fee must be between ₹0 and ₹100', 'error')
                        return render_template('restaurant/create_restaurant.html')
                except (ValueError, TypeError):
                    flash('Invalid delivery fee format', 'error')
                    return render_template('restaurant/create_restaurant.html')

                try:
                    minimum_order = float(data.get('minimum_order', 0))
                    if minimum_order < 0 or minimum_order > 1000:
                        flash('Minimum order must be between ₹0 and ₹1000', 'error')
                        return render_template('restaurant/create_restaurant.html')
                except (ValueError, TypeError):
                    flash('Invalid minimum order format', 'error')
                    return render_template('restaurant/create_restaurant.html')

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
                    owner_id=current_user.id,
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

            orders = query.order_by(Order.created_at.desc()).paginate(page=page, per_page=20, error_out=False)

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

                    categories = {}
                    for item in menu_items:
                        if item.category not in categories:
                            categories[item.category] = []
                        categories[item.category].append(item)

                    return render_template(
                        'restaurant/menu_management.html',
                        restaurants=restaurants,
                        selected_restaurant=restaurant,
                        restaurant=restaurant,
                        menu_items=menu_items,
                        categories=categories,
                    )

            if restaurants:
                restaurant = restaurants[0]
                menu_items = MenuItem.query.filter_by(restaurant_id=restaurant.id).all()

                categories = {}
                for item in menu_items:
                    if item.category not in categories:
                        categories[item.category] = []
                    categories[item.category].append(item)

                return render_template(
                    'restaurant/menu_management.html',
                    restaurants=restaurants,
                    selected_restaurant=restaurant,
                    restaurant=restaurant,
                    menu_items=menu_items,
                    categories=categories,
                )
            else:
                return render_template(
                    'restaurant/menu_management.html',
                    restaurants=[],
                    selected_restaurant=None,
                    restaurant=None,
                    menu_items=[],
                    categories={},
                )
        except Exception as e:
            logger.error(f'Menu management error: {str(e)}')
            flash('An error occurred loading menu management', 'error')
            return render_template(
                'restaurant/menu_management.html',
                restaurants=[],
                selected_restaurant=None,
                restaurant=None,
                menu_items=[],
                categories={},
            )

    @app.route('/api/orders/update-status', methods=['POST'])
    @login_required
    @role_required('restaurant_owner')
    def update_order_status():
        try:
            data = request.get_json()
            order_id = data.get('order_id')
            new_status = (data.get('status') or '').strip()

            valid_statuses = ['pending', 'confirmed', 'preparing', 'ready', 'delivered', 'cancelled']
            if new_status not in valid_statuses:
                return jsonify({'success': False, 'message': 'Invalid status'}), 400

            order = (
                Order.query.join(Restaurant)
                .filter(Order.id == order_id, Restaurant.owner_id == current_user.id)
                .first()
            )

            if not order:
                return jsonify({'success': False, 'message': 'Order not found'}), 404

            current_status = order.status

            # Define allowed forward-only transitions; can cancel from any non-terminal state
            allowed_transitions = {
                'pending': {'confirmed', 'cancelled'},
                'confirmed': {'preparing', 'cancelled'},
                'preparing': {'ready', 'cancelled'},
                'ready': {'delivered', 'cancelled'},
                'delivered': set(),
                'cancelled': set(),
            }

            if new_status == current_status:
                return jsonify({'success': True, 'message': 'Status unchanged'})

            allowed_next = allowed_transitions.get(current_status, set())
            if new_status not in allowed_next:
                return jsonify({
                    'success': False,
                    'message': f'Invalid transition: {current_status} -> {new_status}'
                }), 400

            order.status = new_status
            db.session.commit()

            return jsonify({'success': True, 'message': 'Order status updated'})
        except Exception as e:
            logger.error(f'Update order status error: {str(e)}')
            return jsonify({'success': False, 'message': 'Failed to update order status'}), 500

    @app.route('/api/menu-item/add', methods=['POST'])
    @login_required
    @role_required('restaurant_owner')
    def add_menu_item():
        try:
            data = request.get_json()
            restaurant_id = data.get('restaurant_id')

            restaurant = Restaurant.query.filter_by(id=restaurant_id, owner_id=current_user.id).first()
            if not restaurant:
                return jsonify({'success': False, 'message': 'Restaurant not found or access denied'})

            menu_item = MenuItem(
                name=data.get('name'),
                description=data.get('description'),
                price=float(data.get('price')),
                category=data.get('category'),
                subcategory=data.get('subcategory'),
                food_type=data.get('food_type'),
                image_url=data.get('image_url'),
                is_available=data.get('is_available', True),
                is_special=data.get('is_special', False),
                is_vegetarian=data.get('is_vegetarian', False),
                is_vegan=data.get('is_vegan', False),
                is_gluten_free=data.get('is_gluten_free', False),
                is_non_veg=data.get('is_non_veg', False),
                is_todays_special=data.get('is_todays_special', False),
                is_deal_of_day=data.get('is_deal_of_day', data.get('deals_of_day', False)),
                deals_of_day=data.get('deals_of_day', data.get('is_deal_of_day', False)),
                restaurant_id=restaurant_id,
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

            menu_item = (
                MenuItem.query.join(Restaurant)
                .filter(MenuItem.id == item_id, Restaurant.owner_id == current_user.id)
                .first()
            )

            if not menu_item:
                return jsonify({'success': False, 'message': 'Menu item not found'})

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
                menu_item.deals_of_day = data['is_deal_of_day']
            if 'deals_of_day' in data:
                menu_item.deals_of_day = data['deals_of_day']
                menu_item.is_deal_of_day = data['deals_of_day']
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

            menu_item = (
                MenuItem.query.join(Restaurant)
                .filter(MenuItem.id == item_id, Restaurant.owner_id == current_user.id)
                .first()
            )

            if not menu_item:
                return jsonify({'success': False, 'message': 'Menu item not found'})

            db.session.delete(menu_item)
            db.session.commit()

            return jsonify({'success': True, 'message': 'Menu item deleted successfully'})
        except Exception as e:
            logger.error(f'Delete menu item error: {str(e)}')
            return jsonify({'success': False, 'message': 'Failed to delete menu item'})

    @app.route('/restaurant/tickets')
    @login_required
    @role_required('restaurant_owner')
    def restaurant_tickets():
        try:
            page = request.args.get('page', 1, type=int)
            status_filter = request.args.get('status', '')

            query = Ticket.query.join(Restaurant).filter(Restaurant.owner_id == current_user.id)

            if status_filter:
                query = query.filter(Ticket.status == status_filter)

            tickets = query.order_by(Ticket.created_at.desc()).paginate(page=page, per_page=15, error_out=False)

            return render_template(
                'restaurant/tickets.html',
                tickets=tickets,
                status_filter=status_filter,
            )
        except Exception as e:
            logger.error(f'Restaurant tickets error: {str(e)}')
            flash('An error occurred loading tickets', 'error')
            return render_template(
                'restaurant/tickets.html',
                tickets=None,
                status_filter='',
            )

    @app.route('/restaurant/ticket/<int:ticket_id>')
    @login_required
    @role_required('restaurant_owner')
    def restaurant_view_ticket(ticket_id):
        try:
            ticket = (
                Ticket.query.join(Restaurant)
                .filter(Ticket.id == ticket_id, Restaurant.owner_id == current_user.id)
                .first_or_404()
            )

            return render_template('restaurant/view_ticket.html', ticket=ticket)
        except Exception as e:
            logger.error(f'Restaurant view ticket error: {str(e)}')
            flash('Ticket not found', 'error')
            return redirect(url_for('restaurant_tickets'))

    @app.route('/api/restaurant/ticket/reply', methods=['POST'])
    @login_required
    @role_required('restaurant_owner')
    def restaurant_add_ticket_reply():
        try:
            data = request.get_json()
            ticket_id = data.get('ticket_id')
            message = sanitize_input(data.get('message', ''))

            if not message or len(message.strip()) < 5:
                return jsonify({'success': False, 'message': 'Message must be at least 5 characters long'})

            ticket = (
                Ticket.query.join(Restaurant)
                .filter(Ticket.id == ticket_id, Restaurant.owner_id == current_user.id)
                .first()
            )

            if not ticket:
                return jsonify({'success': False, 'message': 'Ticket not found'})

            reply = TicketReply(ticket_id=ticket_id, user_id=current_user.id, message=message.strip())

            db.session.add(reply)

            if ticket.status == 'open':
                ticket.status = 'in_progress'

            db.session.commit()

            return jsonify({'success': True, 'message': 'Reply added successfully'})
        except Exception as e:
            logger.error(f'Restaurant add ticket reply error: {str(e)}')
            return jsonify({'success': False, 'message': 'Failed to add reply'})

    @app.route('/api/restaurant/ticket/update-status', methods=['POST'])
    @login_required
    @role_required('restaurant_owner')
    def update_ticket_status():
        try:
            data = request.get_json()
            ticket_id = data.get('ticket_id')
            new_status = data.get('status')

            if new_status not in ['open', 'in_progress', 'resolved', 'closed']:
                return jsonify({'success': False, 'message': 'Invalid status'})

            ticket = (
                Ticket.query.join(Restaurant)
                .filter(Ticket.id == ticket_id, Restaurant.owner_id == current_user.id)
                .first()
            )

            if not ticket:
                return jsonify({'success': False, 'message': 'Ticket not found'})

            ticket.status = new_status
            db.session.commit()

            return jsonify({'success': True, 'message': 'Ticket status updated successfully'})
        except Exception as e:
            logger.error(f'Update ticket status error: {str(e)}')
            return jsonify({'success': False, 'message': 'Failed to update ticket status'})


