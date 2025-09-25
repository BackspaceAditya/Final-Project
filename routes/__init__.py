from .auth import register_auth_routes
from .customer import register_customer_routes
from .owner import register_owner_routes

__all__ = [
    'register_auth_routes',
    'register_customer_routes',
    'register_owner_routes',
]


