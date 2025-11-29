#!/usr/bin/env python3
"""
Database utility script for Kite Trading Application
Provides functions to initialize, backup, restore, and maintain the database
"""

import os
import sys
import psycopg2
import psycopg2.extras
from datetime import datetime, timedelta
import argparse
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

DB_CONFIG = {
    'host': os.getenv('DB_HOST', 'localhost'),
    'database': os.getenv('DB_NAME', 'kite_trading'),
    'user': os.getenv('DB_USER', 'postgres'),
    'password': os.getenv('DB_PASSWORD'),
    'port': os.getenv('DB_PORT', '5432')
}

def get_db_connection():
    """Get database connection"""
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        return conn
    except Exception as e:
        print(f"Database connection error: {e}")
        return None

def initialize_database():
    """Initialize database with schema"""
    print("Initializing database...")
    
    # Read schema file
    try:
        with open('database_schema.sql', 'r') as f:
            schema_sql = f.read()
    except FileNotFoundError:
        print("Error: database_schema.sql file not found")
        return False
    
    conn = get_db_connection()
    if not conn:
        return False
    
    try:
        cur = conn.cursor()
        cur.execute(schema_sql)
        conn.commit()
        print("Database initialized successfully")
        return True
    except Exception as e:
        print(f"Error initializing database: {e}")
        return False
    finally:
        conn.close()

def cleanup_old_data(days=30):
    """Clean up old data from database"""
    print(f"Cleaning up data older than {days} days...")
    
    conn = get_db_connection()
    if not conn:
        return False
    
    try:
        cur = conn.cursor()
        
        # Delete old data
        cutoff_date = datetime.now() - timedelta(days=days)
        
        cur.execute("DELETE FROM spot_prices WHERE timestamp < %s", (cutoff_date,))
        spot_deleted = cur.rowcount
        
        cur.execute("DELETE FROM option_data WHERE timestamp < %s", (cutoff_date,))
        option_deleted = cur.rowcount
        
        cur.execute("DELETE FROM divergence WHERE timestamp < %s", (cutoff_date,))
        divergence_deleted = cur.rowcount
        
        cur.execute("DELETE FROM access_tokens WHERE created_at < %s", (cutoff_date,))
        token_deleted = cur.rowcount
        
        conn.commit()
        
        print(f"Cleanup completed:")
        print(f"  - Spot prices: {spot_deleted} records deleted")
        print(f"  - Option data: {option_deleted} records deleted")
        print(f"  - Divergence data: {divergence_deleted} records deleted")
        print(f"  - Access tokens: {token_deleted} records deleted")
        
        return True
    except Exception as e:
        print(f"Error during cleanup: {e}")
        return False
    finally:
        conn.close()

def backup_database(backup_file=None):
    """Backup database to SQL file"""
    if not backup_file:
        backup_file = f"kite_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.sql"
    
    print(f"Creating backup: {backup_file}")
    
    cmd = f"pg_dump -h {DB_CONFIG['host']} -p {DB_CONFIG['port']} -U {DB_CONFIG['user']} {DB_CONFIG['database']} > {backup_file}"
    
    # Set PGPASSWORD environment variable
    os.environ['PGPASSWORD'] = DB_CONFIG['password']
    
    result = os.system(cmd)
    
    if result == 0:
        print(f"Backup created successfully: {backup_file}")
        return True
    else:
        print("Backup failed")
        return False

def get_database_stats():
    """Get database statistics"""
    print("Database Statistics:")
    print("=" * 50)
    
    conn = get_db_connection()
    if not conn:
        return False
    
    try:
        cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        
        # Table sizes
        cur.execute("""
            SELECT 
                schemaname,
                tablename,
                pg_size_pretty(pg_total_relation_size(schemaname||'.'||tablename)) as size,
                pg_total_relation_size(schemaname||'.'||tablename) as size_bytes
            FROM pg_tables 
            WHERE schemaname = 'public'
            ORDER BY size_bytes DESC
        """)
        
        print("\nTable Sizes:")
        for row in cur.fetchall():
            print(f"  {row['tablename']}: {row['size']}")
        
        # Record counts
        tables = ['spot_prices', 'option_data', 'divergence', 'access_tokens', 'orders']
        
        print("\nRecord Counts:")
        for table in tables:
            try:
                cur.execute(f"SELECT COUNT(*) FROM {table}")
                count = cur.fetchone()['count']
                print(f"  {table}: {count:,} records")
            except:
                print(f"  {table}: Table not found")
        
        # Today's data
        print("\nToday's Data:")
        for table in ['spot_prices', 'option_data', 'divergence']:
            try:
                cur.execute(f"SELECT COUNT(*) FROM {table} WHERE DATE(timestamp) = CURRENT_DATE")
                count = cur.fetchone()['count']
                print(f"  {table}: {count:,} records today")
            except:
                print(f"  {table}: No data today")
        
        # Latest data
        print("\nLatest Data:")
        for table in ['spot_prices', 'option_data', 'divergence']:
            try:
                cur.execute(f"SELECT MAX(timestamp) FROM {table}")
                latest = cur.fetchone()['max']
                if latest:
                    print(f"  {table}: {latest}")
                else:
                    print(f"  {table}: No data")
            except:
                print(f"  {table}: Error fetching data")
        
        return True
    except Exception as e:
        print(f"Error getting stats: {e}")
        return False
    finally:
        conn.close()

def test_connection():
    """Test database connection"""
    print("Testing database connection...")
    
    conn = get_db_connection()
    if conn:
        try:
            cur = conn.cursor()
            cur.execute("SELECT version()")
            version = cur.fetchone()[0]
            print(f"Connection successful!")
            print(f"PostgreSQL version: {version}")
            return True
        except Exception as e:
            print(f"Error testing connection: {e}")
            return False
        finally:
            conn.close()
    else:
        print("Connection failed")
        return False

def view_recent_data(table='spot_prices', limit=10):
    """View recent data from specified table"""
    print(f"Recent data from {table} (last {limit} records):")
    print("=" * 80)
    
    conn = get_db_connection()
    if not conn:
        return False
    
    try:
        cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        cur.execute(f"SELECT * FROM {table} ORDER BY timestamp DESC LIMIT %s", (limit,))
        
        rows = cur.fetchall()
        if rows:
            # Print headers
            headers = list(rows[0].keys())
            print(" | ".join(f"{h:<15}" for h in headers))
            print("-" * (len(headers) * 18))
            
            # Print data
            for row in rows:
                values = [str(row[h])[:15] for h in headers]
                print(" | ".join(f"{v:<15}" for v in values))
        else:
            print("No data found")
        
        return True
    except Exception as e:
        print(f"Error viewing data: {e}")
        return False
    finally:
        conn.close()

def main():
    parser = argparse.ArgumentParser(description='Kite Trading Database Utility')
    subparsers = parser.add_subparsers(dest='command', help='Available commands')
    
    # Initialize command
    subparsers.add_parser('init', help='Initialize database with schema')
    
    # Test connection command
    subparsers.add_parser('test', help='Test database connection')
    
    # Stats command
    subparsers.add_parser('stats', help='Show database statistics')
    
    # Cleanup command
    cleanup_parser = subparsers.add_parser('cleanup', help='Clean up old data')
    cleanup_parser.add_argument('--days', type=int, default=30, help='Delete data older than N days (default: 30)')
    
    # Backup command
    backup_parser = subparsers.add_parser('backup', help='Backup database')
    backup_parser.add_argument('--file', help='Backup file name (optional)')
    
    # View data command
    view_parser = subparsers.add_parser('view', help='View recent data')
    view_parser.add_argument('--table', default='spot_prices', help='Table to view (default: spot_prices)')
    view_parser.add_argument('--limit', type=int, default=10, help='Number of records to show (default: 10)')
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        return
    
    if args.command == 'init':
        initialize_database()
    elif args.command == 'test':
        test_connection()
    elif args.command == 'stats':
        get_database_stats()
    elif args.command == 'cleanup':
        cleanup_old_data(args.days)
    elif args.command == 'backup':
        backup_database(args.file)
    elif args.command == 'view':
        view_recent_data(args.table, args.limit)

if __name__ == '__main__':
    main()
