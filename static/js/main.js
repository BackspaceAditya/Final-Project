// JustEat - Main JavaScript Functions

// Toast Notification System
function showToast(message, type = 'info', options = {}) {
    const { title = '', duration = 4000 } = options;
    const toast = document.createElement('div');
    toast.className = `toast ${type}`;
    const icon = type === 'success' ? '✔️' : type === 'error' ? '❌' : type === 'warning' ? '⚠️' : 'ℹ️';
    toast.innerHTML = `
        <div class="toast-header">
            <span class="toast-icon">${icon}</span>
            <span class="toast-title">${title || type.charAt(0).toUpperCase() + type.slice(1)}</span>
            <span style="margin-left:auto"></span>
            <button class="close" aria-label="Close">&times;</button>
        </div>
        <div class="toast-message">${message}</div>
    `;

    document.body.appendChild(toast);

    // Show toast with animation
    requestAnimationFrame(() => toast.classList.add('show'));

    // Dismiss behavior
    const removeToast = () => {
        toast.classList.remove('show');
        // sync with CSS transition
        setTimeout(() => toast.remove(), 220);
    };
    toast.querySelector('.close').addEventListener('click', removeToast);

    // Auto remove after duration
    const timeoutId = setTimeout(removeToast, duration);

    // Pause on hover
    toast.addEventListener('mouseenter', () => clearTimeout(timeoutId));
}

// Cart Management
class CartManager {
    constructor() {
        this.updateCartCount();
    }
    
    async addToCart(menuItemId, quantity = 1, specialInstructions = '') {
        try {
            const response = await fetch('/customer/add-to-cart', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    menu_item_id: menuItemId,
                    quantity: quantity,
                    special_instructions: specialInstructions
                })
            });
            
            const data = await response.json();
            
            if (data.success) {
                showToast(data.message, 'success');
                this.updateCartCount();
            } else {
                showToast(data.message, 'error');
            }
        } catch (error) {
            console.error('Error adding to cart:', error);
            showToast('Failed to add item to cart', 'error');
        }
    }
    
    async updateCartCount() {
        try {
            const response = await fetch('/api/cart/count');
            if (response.ok) {
                const data = await response.json();
                const cartBadge = document.querySelector('.cart-badge');
                if (cartBadge) {
                    cartBadge.textContent = data.count;
                    cartBadge.style.display = data.count > 0 ? 'flex' : 'none';
                }
            }
        } catch (error) {
            console.error('Error updating cart count:', error);
        }
    }
}

// Modal Management
class ModalManager {
    static show(modalId) {
        const modal = document.getElementById(modalId);
        if (modal) {
            modal.style.display = 'block';
            document.body.style.overflow = 'hidden';
        }
    }
    
    static hide(modalId) {
        const modal = document.getElementById(modalId);
        if (modal) {
            modal.style.display = 'none';
            document.body.style.overflow = 'auto';
        }
    }
    
    static hideAll() {
        const modals = document.querySelectorAll('.modal');
        modals.forEach(modal => {
            modal.style.display = 'none';
        });
        document.body.style.overflow = 'auto';
    }
}

// Search and Filter Functions
function filterRestaurants() {
    const searchInput = document.getElementById('search-input');
    const cuisineFilter = document.getElementById('cuisine-filter');
    const sortFilter = document.getElementById('sort-filter');
    
    if (searchInput && cuisineFilter && sortFilter) {
        const params = new URLSearchParams();
        
        if (searchInput.value) params.append('search', searchInput.value);
        if (cuisineFilter.value) params.append('cuisine', cuisineFilter.value);
        if (sortFilter.value) params.append('sort', sortFilter.value);
        
        window.location.href = `/customer/restaurants?${params.toString()}`;
    }
}

// Debounce function for search
function debounce(func, wait) {
    let timeout;
    return function executedFunction(...args) {
        const later = () => {
            clearTimeout(timeout);
            func(...args);
        };
        clearTimeout(timeout);
        timeout = setTimeout(later, wait);
    };
}

// Order Management
async function placeOrder(restaurantId, notes = '') {
    try {
        const response = await fetch('/customer/place-order', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                restaurant_id: restaurantId,
                notes: notes
            })
        });
        
        const data = await response.json();
        
        if (data.success) {
            // Show success message
            showToast('🎉 Order placed successfully! Redirecting to order details...', 'success');
            
            // Show confirmation alert
            alert(`✅ Order Confirmed!\n\nOrder ID: #${data.order_id}\n\nYour order has been placed and sent to the restaurant for confirmation. You will receive updates on the order status.\n\nRedirecting to order details...`);
            
            // Redirect to order details
            setTimeout(() => {
                window.location.href = `/customer/order/${data.order_id}`;
            }, 1000);
        } else {
            showToast(data.message, 'error');
        }
    } catch (error) {
        console.error('Error placing order:', error);
        showToast('Failed to place order', 'error');
    }
}

// Favorite Management
async function toggleFavorite(restaurantId) {
    try {
        const response = await fetch('/api/favorites/toggle', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                restaurant_id: restaurantId
            })
        });
        
        const data = await response.json();
        
        if (data.success) {
            const favoriteBtn = document.querySelector(`[data-restaurant-id="${restaurantId}"]`);
            if (favoriteBtn) {
                favoriteBtn.classList.toggle('active');
                favoriteBtn.innerHTML = data.is_favorite ? '❤️' : '🤍';
            }
            showToast(data.message, 'success');
        } else {
            showToast(data.message, 'error');
        }
    } catch (error) {
        console.error('Error toggling favorite:', error);
        showToast('Failed to update favorite', 'error');
    }
}

// Enhanced Form Validation
function validateForm(formId) {
    const form = document.getElementById(formId);
    if (!form) return false;
    
    const requiredFields = form.querySelectorAll('[required]');
    let isValid = true;
    
    requiredFields.forEach(field => {
        if (!field.value.trim()) {
            field.classList.add('error');
            showFieldError(field, 'This field is required');
            isValid = false;
        } else {
            field.classList.remove('error');
            clearFieldError(field);
            
            // Additional field-specific validations
            if (field.type === 'email' && !validateEmail(field.value)) {
                field.classList.add('error');
                showFieldError(field, 'Please enter a valid email address');
                isValid = false;
            } else if (field.name === 'phone' && !validatePhone(field.value)) {
                field.classList.add('error');
                showFieldError(field, 'Please enter a valid phone number (at least 10 digits)');
                isValid = false;
            } else if (field.name === 'username' && !validateUsername(field.value)) {
                field.classList.add('error');
                showFieldError(field, 'Username must be 3-50 characters and contain only letters, numbers, and underscores');
                isValid = false;
            } else if (field.type === 'password' && !validatePassword(field.value)) {
                field.classList.add('error');
                showFieldError(field, 'Password must be at least 6 characters long');
                isValid = false;
            } else if (field.name === 'price' && !validatePrice(field.value)) {
                field.classList.add('error');
                showFieldError(field, 'Please enter a valid price (₹0 - ₹10,000)');
                isValid = false;
            } else if (field.name === 'quantity' && !validateQuantity(field.value)) {
                field.classList.add('error');
                showFieldError(field, 'Quantity must be between 1 and 100');
                isValid = false;
            }
        }
    });
    
    return isValid;
}

// Field-specific validation functions
function validateEmail(email) {
    const pattern = /^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$/;
    return pattern.test(email);
}

function validatePhone(phone) {
    const digits = phone.replace(/\D/g, '');
    return digits.length >= 10;
}

function validateUsername(username) {
    if (username.length < 3 || username.length > 50) return false;
    const pattern = /^[a-zA-Z0-9_]+$/;
    return pattern.test(username);
}

function validatePassword(password) {
    return password.length >= 6 && password.length <= 128;
}

function validatePrice(price) {
    const num = parseFloat(price);
    return !isNaN(num) && num >= 0 && num <= 10000;
}

function validateQuantity(quantity) {
    const num = parseInt(quantity);
    return !isNaN(num) && num >= 1 && num <= 100;
}

// Error display functions
function showFieldError(field, message) {
    clearFieldError(field);
    const errorDiv = document.createElement('div');
    errorDiv.className = 'field-error';
    errorDiv.textContent = message;
    errorDiv.style.color = '#dc3545';
    errorDiv.style.fontSize = '0.875rem';
    errorDiv.style.marginTop = '0.25rem';
    field.parentNode.appendChild(errorDiv);
}

function clearFieldError(field) {
    const existingError = field.parentNode.querySelector('.field-error');
    if (existingError) {
        existingError.remove();
    }
}

// Real-time validation
function addRealTimeValidation() {
    const forms = document.querySelectorAll('form');
    forms.forEach(form => {
        const inputs = form.querySelectorAll('input, textarea, select');
        inputs.forEach(input => {
            input.addEventListener('blur', function() {
                if (this.hasAttribute('required') && this.value.trim()) {
                    if (this.type === 'email' && !validateEmail(this.value)) {
                        this.classList.add('error');
                        showFieldError(this, 'Please enter a valid email address');
                    } else if (this.name === 'phone' && !validatePhone(this.value)) {
                        this.classList.add('error');
                        showFieldError(this, 'Please enter a valid phone number');
                    } else if (this.name === 'username' && !validateUsername(this.value)) {
                        this.classList.add('error');
                        showFieldError(this, 'Invalid username format');
                    } else if (this.type === 'password' && !validatePassword(this.value)) {
                        this.classList.add('error');
                        showFieldError(this, 'Password must be at least 6 characters');
                    } else if (this.name === 'price' && !validatePrice(this.value)) {
                        this.classList.add('error');
                        showFieldError(this, 'Invalid price format');
                    } else if (this.name === 'quantity' && !validateQuantity(this.value)) {
                        this.classList.add('error');
                        showFieldError(this, 'Invalid quantity');
                    } else {
                        this.classList.remove('error');
                        clearFieldError(this);
                    }
                }
            });
            
            input.addEventListener('input', function() {
                if (this.classList.contains('error')) {
                    this.classList.remove('error');
                    clearFieldError(this);
                }
            });
        });
    });
}

// Loading State Management
function showLoading(elementId) {
    const element = document.getElementById(elementId);
    if (element) {
        element.innerHTML = '<div class="spinner"></div>';
    }
}

function hideLoading(elementId, originalContent) {
    const element = document.getElementById(elementId);
    if (element) {
        element.innerHTML = originalContent;
    }
}

// Initialize app when DOM is loaded
document.addEventListener('DOMContentLoaded', function() {
    // Initialize cart manager
    window.cartManager = new CartManager();
    
    // Setup search debouncing
    const searchInput = document.getElementById('search-input');
    if (searchInput) {
        searchInput.addEventListener('input', debounce(filterRestaurants, 500));
    }
    
    // Setup filter change handlers
    const cuisineFilter = document.getElementById('cuisine-filter');
    const sortFilter = document.getElementById('sort-filter');
    
    if (cuisineFilter) {
        cuisineFilter.addEventListener('change', filterRestaurants);
    }
    
    if (sortFilter) {
        sortFilter.addEventListener('change', filterRestaurants);
    }
    
    // Setup modal close handlers
    document.addEventListener('click', function(e) {
        if (e.target.classList.contains('modal')) {
            ModalManager.hideAll();
        }
        
        if (e.target.classList.contains('close')) {
            ModalManager.hideAll();
        }
    });
    
    // Setup add to cart buttons
    document.addEventListener('click', function(e) {
        if (e.target.classList.contains('add-to-cart-btn')) {
            e.preventDefault();
            const menuItemId = e.target.dataset.menuItemId;
            const quantity = e.target.dataset.quantity || 1;
            
            if (menuItemId) {
                window.cartManager.addToCart(parseInt(menuItemId), parseInt(quantity));
            }
        }
    });
    
    // Setup favorite buttons
    document.addEventListener('click', function(e) {
        if (e.target.classList.contains('favorite-btn')) {
            e.preventDefault();
            const restaurantId = e.target.dataset.restaurantId;
            
            if (restaurantId) {
                toggleFavorite(parseInt(restaurantId));
            }
        }
    });
    
    // Setup quantity controls
    document.addEventListener('click', function(e) {
        if (e.target.classList.contains('quantity-btn')) {
            e.preventDefault();
            const action = e.target.dataset.action;
            const input = e.target.parentElement.querySelector('.quantity-input');
            
            if (input) {
                let value = parseInt(input.value) || 1;
                
                if (action === 'increase') {
                    value++;
                } else if (action === 'decrease' && value > 1) {
                    value--;
                }
                
                input.value = value;
            }
        }
    });
    
    // Enhance server-rendered flash messages with fade-out
    const flashMessages = document.querySelectorAll('.flash-message.toast');
    flashMessages.forEach(node => {
        const closeBtn = node.querySelector('.close');
        const removeNode = () => {
            node.style.animation = 'toastOut 200ms ease forwards';
            setTimeout(() => node.remove(), 200);
        };
        if (closeBtn) closeBtn.addEventListener('click', removeNode);
        setTimeout(removeNode, 4500);
    });
});

// Utility Functions
function formatCurrency(amount) {
    return new Intl.NumberFormat('en-US', {
        style: 'currency',
        currency: 'USD'
    }).format(amount);
}

function formatTime(dateString) {
    const date = new Date(dateString);
    return date.toLocaleString();
}

function copyToClipboard(text) {
    navigator.clipboard.writeText(text).then(() => {
        showToast('Copied to clipboard!', 'success');
    }).catch(() => {
        showToast('Failed to copy to clipboard', 'error');
    });
}

// Profile and Menu Management Functions
function showProfileModal() {
    // Create profile modal if it doesn't exist
    let modal = document.getElementById('profileModal');
    if (!modal) {
        modal = createProfileModal();
        document.body.appendChild(modal);
    }
    ModalManager.show('profileModal');
}

function showManageMenuModal() {
    // Redirect to menu management page
    window.location.href = '/restaurant/menu';
}

function showOrdersModal() {
    // Redirect to orders page
    if (window.location.pathname.includes('/restaurant/')) {
        window.location.href = '/restaurant/orders';
    } else {
        window.location.href = '/customer/orders';
    }
}

function createProfileModal() {
    const modal = document.createElement('div');
    modal.id = 'profileModal';
    modal.className = 'modal';
    modal.innerHTML = `
        <div class="modal-content">
            <div class="modal-header">
                <h2>User Profile</h2>
                <span class="close" onclick="ModalManager.hide('profileModal')">&times;</span>
            </div>
            <div class="modal-body">
                <p><strong>Username:</strong> ${window.currentUser?.username || 'N/A'}</p>
                <p><strong>Email:</strong> ${window.currentUser?.email || 'N/A'}</p>
                <p><strong>Role:</strong> ${window.currentUser?.role || 'N/A'}</p>
                <p style="margin-top: 1rem; color: #666;">Profile editing coming soon!</p>
            </div>
            <div class="modal-footer">
                <button class="btn btn-secondary" onclick="ModalManager.hide('profileModal')">Close</button>
            </div>
        </div>
    `;
    return modal;
}

// Location Management
async function requestLocation() {
    if (!navigator.geolocation) {
        showToast('Geolocation is not supported by this browser', 'error');
        return;
    }

    try {
        const position = await new Promise((resolve, reject) => {
            navigator.geolocation.getCurrentPosition(resolve, reject, {
                enableHighAccuracy: true,
                timeout: 10000,
                maximumAge: 300000
            });
        });

        const latitude = position.coords.latitude;
        const longitude = position.coords.longitude;

        // Reverse geocoding to get address (simplified)
        const address = `${latitude.toFixed(4)}, ${longitude.toFixed(4)}`;

        const response = await fetch('/api/user/location', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                latitude: latitude,
                longitude: longitude,
                address: address
            })
        });

        const data = await response.json();
        
        if (data.success) {
            showToast('Location updated successfully!', 'success');
            setTimeout(() => location.reload(), 1000);
        } else {
            showToast(data.message, 'error');
        }
    } catch (error) {
        console.error('Error getting location:', error);
        showToast('Failed to get location. Please try again.', 'error');
    }
}

function showLocationModal() {
    let modal = document.getElementById('locationModal');
    if (!modal) {
        modal = createLocationModal();
        document.body.appendChild(modal);
    }
    ModalManager.show('locationModal');
}

function createLocationModal() {
    const modal = document.createElement('div');
    modal.id = 'locationModal';
    modal.className = 'modal';
    modal.innerHTML = `
        <div class="modal-content">
            <div class="modal-header">
                <h2>Set Your Location</h2>
                <span class="close" onclick="ModalManager.hide('locationModal')">&times;</span>
            </div>
            <div class="modal-body">
                <p>Setting your location helps us show you nearby restaurants and accurate delivery times.</p>
                <div class="location-options">
                    <button class="btn btn-primary" onclick="requestLocation()">
                        <i class="fas fa-location-arrow"></i> Use Current Location
                    </button>
                    <div class="manual-location mt-3">
                        <h4>Or enter manually:</h4>
                        <input type="text" id="manualAddress" class="form-control" placeholder="Enter your address">
                        <button class="btn btn-outline mt-2" onclick="setManualLocation()">Set Location</button>
                    </div>
                </div>
            </div>
        </div>
    `;
    return modal;
}

async function setManualLocation() {
    const address = document.getElementById('manualAddress').value.trim();
    if (!address) {
        showToast('Please enter an address', 'error');
        return;
    }

    // For demo purposes, we'll use a simple geocoding simulation
    // In a real app, you'd use Google Maps Geocoding API or similar
    const mockCoords = {
        latitude: 40.7128 + (Math.random() - 0.5) * 0.1,
        longitude: -74.0060 + (Math.random() - 0.5) * 0.1
    };

    try {
        const response = await fetch('/api/user/location', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                latitude: mockCoords.latitude,
                longitude: mockCoords.longitude,
                address: address
            })
        });

        const data = await response.json();
        
        if (data.success) {
            showToast('Location updated successfully!', 'success');
            ModalManager.hide('locationModal');
            setTimeout(() => location.reload(), 1000);
        } else {
            showToast(data.message, 'error');
        }
    } catch (error) {
        console.error('Error setting location:', error);
        showToast('Failed to set location', 'error');
    }
}

// Menu Item Modal Functions
function showItemModal(itemId) {
    // Find the menu item element
    const menuItem = document.querySelector(`[onclick="showItemModal(${itemId})"]`);
    if (!menuItem) return;
    
    // Extract item information
    const name = menuItem.querySelector('.menu-item-name')?.textContent?.trim() || 'Unknown Item';
    const description = menuItem.querySelector('.menu-item-description')?.textContent?.trim() || 'No description available';
    const price = menuItem.querySelector('.menu-item-price')?.textContent?.trim() || '$0.00';
    
    // Create modal if it doesn't exist
    let modal = document.getElementById('itemModal');
    if (!modal) {
        modal = createItemModal();
        document.body.appendChild(modal);
    }
    
    // Update modal content
    const modalTitle = modal.querySelector('#modalTitle');
    const modalName = modal.querySelector('#modalItemName');
    const modalDescription = modal.querySelector('#modalItemDescription');
    const modalPrice = modal.querySelector('#modalItemPrice');
    const modalQuantity = modal.querySelector('#modalItemQuantity');
    const modalSpecialInstructions = modal.querySelector('#modalSpecialInstructions');
    const addToCartBtn = modal.querySelector('#modalAddToCart');
    
    if (modalTitle) modalTitle.textContent = name;
    if (modalName) modalName.textContent = name;
    if (modalDescription) modalDescription.textContent = description;
    if (modalPrice) modalPrice.textContent = price;
    if (modalQuantity) modalQuantity.value = 1;
    if (modalSpecialInstructions) modalSpecialInstructions.value = '';
    if (addToCartBtn) addToCartBtn.dataset.menuItemId = itemId;
    
    ModalManager.show('itemModal');
}

function createItemModal() {
    const modal = document.createElement('div');
    modal.id = 'itemModal';
    modal.className = 'modal';
    modal.innerHTML = `
        <div class="modal-content">
            <div class="modal-header">
                <h2 id="modalTitle">Menu Item</h2>
                <span class="close" onclick="ModalManager.hide('itemModal')">&times;</span>
            </div>
            <div class="modal-body">
                <h3 id="modalItemName"></h3>
                <p id="modalItemDescription"></p>
                <div class="item-details">
                    <div class="quantity-controls">
                        <label>Quantity:</label>
                        <div class="quantity-input-group">
                            <button class="quantity-btn" data-action="decrease">-</button>
                            <input type="number" id="modalItemQuantity" class="quantity-input" value="1" min="1" max="10">
                            <button class="quantity-btn" data-action="increase">+</button>
                        </div>
                    </div>
                    <div class="special-instructions">
                        <label for="modalSpecialInstructions">Special Instructions:</label>
                        <textarea id="modalSpecialInstructions" class="form-control" rows="3" placeholder="Any special requests?"></textarea>
                    </div>
                </div>
                <div class="item-price">
                    <span id="modalItemPrice"></span>
                </div>
            </div>
            <div class="modal-footer">
                <button class="btn btn-outline" onclick="ModalManager.hide('itemModal')">Cancel</button>
                <button class="btn btn-primary" id="modalAddToCart" data-menu-item-id="">
                    Add to Cart
                </button>
            </div>
        </div>
    `;
    
    // Add event listener for add to cart button
    modal.querySelector('#modalAddToCart').addEventListener('click', function() {
        const itemId = this.dataset.menuItemId;
        const quantity = parseInt(modal.querySelector('#modalItemQuantity').value);
        const specialInstructions = modal.querySelector('#modalSpecialInstructions').value;
        
        if (itemId && window.cartManager) {
            window.cartManager.addToCart(parseInt(itemId), quantity, specialInstructions);
            ModalManager.hide('itemModal');
        }
    });
    
    return modal;
}

// Export functions for global use
window.showToast = showToast;
window.ModalManager = ModalManager;
window.placeOrder = placeOrder;
window.toggleFavorite = toggleFavorite;
window.validateForm = validateForm;
window.formatCurrency = formatCurrency;
window.formatTime = formatTime;
window.showProfileModal = showProfileModal;
window.showManageMenuModal = showManageMenuModal;
window.showOrdersModal = showOrdersModal;
window.requestLocation = requestLocation;
window.showLocationModal = showLocationModal;
window.setManualLocation = setManualLocation;
window.showItemModal = showItemModal;

// Initialize real-time validation when DOM is loaded
document.addEventListener('DOMContentLoaded', function() {
    addRealTimeValidation();
});
