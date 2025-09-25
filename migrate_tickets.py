#!/usr/bin/env python3
"""
Migration script to add Ticket and TicketReply tables to the database
"""

import sqlite3
import os
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def migrate_tickets():
    """Add Ticket and TicketReply tables to the database"""
    db_path = os.path.join('instance', 'justeat.db')
    
    if not os.path.exists(db_path):
        logger.error(f"Database not found at {db_path}")
        return False
    
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        logger.info("Starting ticket system migration...")
        
        # Create Ticket table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS ticket (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                customer_id INTEGER NOT NULL,
                restaurant_id INTEGER NOT NULL,
                order_id INTEGER NOT NULL,
                subject VARCHAR(200) NOT NULL,
                message TEXT NOT NULL,
                status VARCHAR(20) DEFAULT 'open',
                priority VARCHAR(10) DEFAULT 'medium',
                ticket_type VARCHAR(20) DEFAULT 'complaint',
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (customer_id) REFERENCES user (id),
                FOREIGN KEY (restaurant_id) REFERENCES restaurant (id),
                FOREIGN KEY (order_id) REFERENCES "order" (id)
            )
        ''')
        logger.info("Created ticket table")
        
        # Create TicketReply table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS ticket_reply (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ticket_id INTEGER NOT NULL,
                user_id INTEGER NOT NULL,
                message TEXT NOT NULL,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (ticket_id) REFERENCES ticket (id),
                FOREIGN KEY (user_id) REFERENCES user (id)
            )
        ''')
        logger.info("Created ticket_reply table")
        
        # Create indexes for better performance
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_ticket_customer_id ON ticket (customer_id)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_ticket_restaurant_id ON ticket (restaurant_id)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_ticket_order_id ON ticket (order_id)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_ticket_status ON ticket (status)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_ticket_priority ON ticket (priority)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_ticket_reply_ticket_id ON ticket_reply (ticket_id)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_ticket_reply_user_id ON ticket_reply (user_id)')
        logger.info("Created indexes for ticket tables")
        
        conn.commit()
        conn.close()
        
        logger.info("Ticket system migration completed successfully!")
        return True
        
    except Exception as e:
        logger.error(f"Migration failed: {str(e)}")
        return False

if __name__ == '__main__':
    success = migrate_tickets()
    if success:
        print("✅ Ticket system migration completed successfully!")
    else:
        print("❌ Ticket system migration failed!")
