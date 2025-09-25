#!/usr/bin/env python3
"""
Migration script to add deals_of_day and image_url fields to MenuItem table
"""

import sqlite3
import os
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def migrate_deals():
    """Add deals_of_day and image_url fields to MenuItem table"""
    db_path = os.path.join('instance', 'justeat.db')
    
    if not os.path.exists(db_path):
        logger.error(f"Database not found at {db_path}")
        return False
    
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        logger.info("Starting deals migration...")
        
        # Check if deals_of_day column exists
        cursor.execute("PRAGMA table_info(menu_item)")
        columns = [column[1] for column in cursor.fetchall()]
        
        if 'deals_of_day' not in columns:
            cursor.execute('ALTER TABLE menu_item ADD COLUMN deals_of_day BOOLEAN DEFAULT 0')
            logger.info("Added deals_of_day column")
        else:
            logger.info("deals_of_day column already exists")
        
        if 'image_url' not in columns:
            cursor.execute('ALTER TABLE menu_item ADD COLUMN image_url TEXT')
            logger.info("Added image_url column")
        else:
            logger.info("image_url column already exists")
        
        conn.commit()
        logger.info("✅ Deals migration completed successfully!")
        return True
        
    except Exception as e:
        logger.error(f"Migration failed: {str(e)}")
        return False
    finally:
        if conn:
            conn.close()

if __name__ == "__main__":
    migrate_deals()
