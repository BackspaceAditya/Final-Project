#!/usr/bin/env python3
"""
Database migration script to add missing columns
"""

from app import create_app
from models import db, User, Restaurant, MenuItem
import sqlite3
import os

def migrate_database():
    """Add missing columns to existing database"""
    app = create_app()
    
    with app.app_context():
        # Get the database path
        db_path = app.config['SQLALCHEMY_DATABASE_URI'].replace('sqlite:///', '')
        if not os.path.isabs(db_path):
            db_path = os.path.join('instance', db_path)
        print(f"Database path: {db_path}")
        
        if not os.path.exists(db_path):
            print("Database doesn't exist, creating new one...")
            db.create_all()
            return
        
        # Connect to SQLite database directly
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        try:
            # Check if preferred_cuisines column exists in user table
            cursor.execute("PRAGMA table_info(user)")
            columns = [column[1] for column in cursor.fetchall()]
            
            if 'preferred_cuisines' not in columns:
                print("Adding preferred_cuisines column to user table...")
                cursor.execute("ALTER TABLE user ADD COLUMN preferred_cuisines TEXT")
            
            # Check if is_todays_special column exists in menu_item table
            cursor.execute("PRAGMA table_info(menu_item)")
            columns = [column[1] for column in cursor.fetchall()]
            
            if 'is_todays_special' not in columns:
                print("Adding is_todays_special column to menu_item table...")
                cursor.execute("ALTER TABLE menu_item ADD COLUMN is_todays_special BOOLEAN DEFAULT 0")
            
            if 'is_deal_of_day' not in columns:
                print("Adding is_deal_of_day column to menu_item table...")
                cursor.execute("ALTER TABLE menu_item ADD COLUMN is_deal_of_day BOOLEAN DEFAULT 0")
            
            conn.commit()
            print("Database migration completed successfully!")
            
        except Exception as e:
            print(f"Error during migration: {e}")
            conn.rollback()
        finally:
            conn.close()

if __name__ == '__main__':
    print("Starting migration...")
    try:
        migrate_database()
        print("Migration completed.")
    except Exception as e:
        print(f"Migration failed: {e}")
        import traceback
        traceback.print_exc()