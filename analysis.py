#!/usr/bin/env python3
"""
Data analysis utilities for Kite Trading Application
Provides functions to analyze trading data and generate insights
"""

import os
import sys
import pandas as pd
import numpy as np
import psycopg2
import psycopg2.extras
from datetime import datetime, timedelta
import matplotlib.pyplot as plt
import seaborn as sns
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

def fetch_spot_data(symbol='NIFTY', days=7):
    """Fetch spot price data for analysis"""
    conn = get_db_connection()
    if not conn:
        return None
    
    try:
        query = """
            SELECT timestamp, price 
            FROM spot_prices 
            WHERE symbol = %s 
            AND timestamp >= NOW() - INTERVAL '%s days'
            ORDER BY timestamp
        """
        df = pd.read_sql_query(query, conn, params=(symbol, days))
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        return df
    except Exception as e:
        print(f"Error fetching spot data: {e}")
        return None
    finally:
        conn.close()

def fetch_pcr_data(symbol='NIFTY', days=7):
    """Fetch PCR data for analysis"""
    conn = get_db_connection()
    if not conn:
        return None
    
    try:
        query = """
            SELECT timestamp, pcr, signal 
            FROM divergence 
            WHERE symbol = %s 
            AND timestamp >= NOW() - INTERVAL '%s days'
            ORDER BY timestamp
        """
        df = pd.read_sql_query(query, conn, params=(symbol, days))
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        return df
    except Exception as e:
        print(f"Error fetching PCR data: {e}")
        return None
    finally:
        conn.close()

def calculate_support_resistance(df, window=20):
    """Calculate support and resistance levels"""
    if df is None or len(df) < window:
        return None, None
    
    # Calculate rolling max and min
    df['rolling_max'] = df['price'].rolling(window=window).max()
    df['rolling_min'] = df['price'].rolling(window=window).min()
    
    # Find resistance (local maxima)
    resistance_levels = []
    for i in range(window, len(df) - window):
        if df.iloc[i]['price'] == df.iloc[i-window:i+window+1]['price'].max():
            resistance_levels.append(df.iloc[i]['price'])
    
    # Find support (local minima)
    support_levels = []
    for i in range(window, len(df) - window):
        if df.iloc[i]['price'] == df.iloc[i-window:i+window+1]['price'].min():
            support_levels.append(df.iloc[i]['price'])
    
    return support_levels, resistance_levels

def analyze_pcr_signals(pcr_df):
    """Analyze PCR signals and their effectiveness"""
    if pcr_df is None or len(pcr_df) == 0:
        return {}
    
    analysis = {
        'total_signals': len(pcr_df),
        'bullish_signals': len(pcr_df[pcr_df['signal'] == 'BULLISH']),
        'bearish_signals': len(pcr_df[pcr_df['signal'] == 'BEARISH']),
        'neutral_signals': len(pcr_df[pcr_df['signal'] == 'NEUTRAL']),
        'avg_pcr': pcr_df['pcr'].mean(),
        'max_pcr': pcr_df['pcr'].max(),
        'min_pcr': pcr_df['pcr'].min(),
        'pcr_std': pcr_df['pcr'].std()
    }
    
    return analysis

def generate_daily_report(date=None):
    """Generate daily trading report"""
    if date is None:
        date = datetime.now().date()
    
    print(f"Daily Trading Report - {date}")
    print("=" * 50)
    
    # Fetch today's data
    conn = get_db_connection()
    if not conn:
        return
    
    try:
        cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        
        # Spot price summary
        cur.execute("""
            SELECT 
                symbol,
                MIN(price) as day_low,
                MAX(price) as day_high,
                AVG(price) as avg_price,
                COUNT(*) as data_points
            FROM spot_prices 
            WHERE DATE(timestamp) = %s
            GROUP BY symbol
        """, (date,))
        
        spot_summary = cur.fetchall()
        
        print("\nSpot Price Summary:")
        for row in spot_summary:
            print(f"{row['symbol']}:")
            print(f"  High: {row['day_high']:.2f}")
            print(f"  Low: {row['day_low']:.2f}")
            print(f"  Avg: {row['avg_price']:.2f}")
            print(f"  Data Points: {row['data_points']}")
        
        # PCR analysis
        cur.execute("""
            SELECT 
                symbol,
                AVG(pcr) as avg_pcr,
                MIN(pcr) as min_pcr,
                MAX(pcr) as max_pcr,
                COUNT(CASE WHEN signal = 'BULLISH' THEN 1 END) as bullish_signals,
                COUNT(CASE WHEN signal = 'BEARISH' THEN 1 END) as bearish_signals
            FROM divergence 
            WHERE DATE(timestamp) = %s
            GROUP BY symbol
        """, (date,))
        
        pcr_summary = cur.fetchall()
        
        print("\nPCR Analysis:")
        for row in pcr_summary:
            print(f"{row['symbol']}:")
            print(f"  Avg PCR: {row['avg_pcr']:.4f}")
            print(f"  PCR Range: {row['min_pcr']:.4f} - {row['max_pcr']:.4f}")
            print(f"  Bullish Signals: {row['bullish_signals']}")
            print(f"  Bearish Signals: {row['bearish_signals']}")
        
        # Option data summary
        cur.execute("""
            SELECT 
                symbol,
                option_type,
                AVG(oi) as avg_oi,
                SUM(oi_change) as total_oi_change,
                COUNT(*) as strikes_count
            FROM option_data 
            WHERE DATE(timestamp) = %s
            GROUP BY symbol, option_type
        """, (date,))
        
        option_summary = cur.fetchall()
        
        print("\nOption Data Summary:")
        for row in option_summary:
            print(f"{row['symbol']} {row['option_type']}:")
            print(f"  Avg OI: {row['avg_oi']:,.0f}")
            print(f"  Total OI Change: {row['total_oi_change']:,.0f}")
            print(f"  Strikes: {row['strikes_count']}")
    
    except Exception as e:
        print(f"Error generating report: {e}")
    finally:
        conn.close()

def plot_price_and_pcr(symbol='NIFTY', days=7):
    """Plot price and PCR correlation"""
    spot_df = fetch_spot_data(symbol, days)
    pcr_df = fetch_pcr_data(symbol, days)
    
    if spot_df is None or pcr_df is None:
        print("No data available for plotting")
        return
    
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 8), sharex=True)
    
    # Plot price
    ax1.plot(spot_df['timestamp'], spot_df['price'], label=f'{symbol} Price', color='blue')
    ax1.set_ylabel('Price')
    ax1.set_title(f'{symbol} Price and PCR Analysis - Last {days} Days')
    ax1.legend()
    ax1.grid(True)
    
    # Plot PCR
    ax2.plot(pcr_df['timestamp'], pcr_df['pcr'], label='PCR', color='red')
    ax2.axhline(y=1.2, color='green', linestyle='--', alpha=0.7, label='Bullish Threshold')
    ax2.axhline(y=0.8, color='orange', linestyle='--', alpha=0.7, label='Bearish Threshold')
    ax2.set_ylabel('PCR')
    ax2.set_xlabel('Time')
    ax2.legend()
    ax2.grid(True)
    
    plt.tight_layout()
    plt.savefig(f'{symbol}_analysis_{datetime.now().strftime("%Y%m%d")}.png')
    plt.show()

def find_max_pain(symbol='NIFTY', date=None):
    """Calculate max pain point for options"""
    if date is None:
        date = datetime.now().date()
    
    conn = get_db_connection()
    if not conn:
        return None
    
    try:
        cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        
        # Get latest option data for the date
        cur.execute("""
            SELECT DISTINCT ON (strike, option_type) 
                strike, option_type, oi
            FROM option_data 
            WHERE symbol = %s 
            AND DATE(timestamp) = %s
            ORDER BY strike, option_type, timestamp DESC
        """, (symbol, date))
        
        option_data = cur.fetchall()
        
        if not option_data:
            return None
        
        # Calculate max pain
        strikes = set(row['strike'] for row in option_data)
        max_pain_values = {}
        
        for strike in strikes:
            total_pain = 0
            
            for row in option_data:
                if row['option_type'] == 'CE' and row['strike'] < strike:
                    total_pain += (strike - row['strike']) * row['oi']
                elif row['option_type'] == 'PE' and row['strike'] > strike:
                    total_pain += (row['strike'] - strike) * row['oi']
            
            max_pain_values[strike] = total_pain
        
        # Find strike with minimum pain (max pain point)
        max_pain_strike = min(max_pain_values.keys(), key=lambda k: max_pain_values[k])
        
        return {
            'max_pain_strike': max_pain_strike,
            'total_pain': max_pain_values[max_pain_strike],
            'all_strikes': max_pain_values
        }
    
    except Exception as e:
        print(f"Error calculating max pain: {e}")
        return None
    finally:
        conn.close()

def export_data_to_csv(table='spot_prices', days=7):
    """Export data to CSV file"""
    conn = get_db_connection()
    if not conn:
        return False
    
    try:
        query = f"""
            SELECT * FROM {table} 
            WHERE timestamp >= NOW() - INTERVAL '{days} days'
            ORDER BY timestamp DESC
        """
        
        df = pd.read_sql_query(query, conn)
        filename = f"{table}_{datetime.now().strftime('%Y%m%d')}.csv"
        df.to_csv(filename, index=False)
        
        print(f"Data exported to {filename}")
        return True
    
    except Exception as e:
        print(f"Error exporting data: {e}")
        return False
    finally:
        conn.close()

if __name__ == '__main__':
    import argparse
    
    parser = argparse.ArgumentParser(description='Kite Trading Data Analysis Utility')
    subparsers = parser.add_subparsers(dest='command', help='Available commands')
    
    # Daily report command
    report_parser = subparsers.add_parser('report', help='Generate daily report')
    report_parser.add_argument('--date', help='Date for report (YYYY-MM-DD)')
    
    # Plot command
    plot_parser = subparsers.add_parser('plot', help='Plot price and PCR data')
    plot_parser.add_argument('--symbol', default='NIFTY', help='Symbol to plot')
    plot_parser.add_argument('--days', type=int, default=7, help='Number of days')
    
    # Max pain command
    maxpain_parser = subparsers.add_parser('maxpain', help='Calculate max pain')
    maxpain_parser.add_argument('--symbol', default='NIFTY', help='Symbol')
    maxpain_parser.add_argument('--date', help='Date (YYYY-MM-DD)')
    
    # Export command
    export_parser = subparsers.add_parser('export', help='Export data to CSV')
    export_parser.add_argument('--table', default='spot_prices', help='Table to export')
    export_parser.add_argument('--days', type=int, default=7, help='Number of days')
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        sys.exit(1)
    
    if args.command == 'report':
        date = datetime.strptime(args.date, '%Y-%m-%d').date() if args.date else None
        generate_daily_report(date)
    elif args.command == 'plot':
        plot_price_and_pcr(args.symbol, args.days)
    elif args.command == 'maxpain':
        date = datetime.strptime(args.date, '%Y-%m-%d').date() if args.date else None
        result = find_max_pain(args.symbol, date)
        if result:
            print(f"Max Pain Strike: {result['max_pain_strike']}")
            print(f"Total Pain: {result['total_pain']:,.0f}")
        else:
            print("No data available for max pain calculation")
    elif args.command == 'export':
        export_data_to_csv(args.table, args.days)
