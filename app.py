from flask import Flask, request, redirect, session, jsonify
from kiteconnect import KiteConnect
import psycopg2
from psycopg2.extras import RealDictCursor
from datetime import datetime, timedelta
import logging
from apscheduler.schedulers.background import BackgroundScheduler
import os
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv('FLASK_SECRET_KEY', 'your-secret-key-change-this')

# Kite API Configuration
API_KEY = os.getenv('KITE_API_KEY')
API_SECRET = os.getenv('KITE_API_SECRET')
REDIRECT_URL = "https://vijayanandpremnath.cloud/auth/kite/callback"

# Database Configuration
DB_CONFIG = {
    'host': os.getenv('DB_HOST', 'localhost'),
    'database': os.getenv('DB_NAME', 'kite_trading'),
    'user': os.getenv('DB_USER', 'postgres'),
    'password': os.getenv('DB_PASSWORD', 'your_password'),
    'port': os.getenv('DB_PORT', '5432')
}

# Initialize Kite Connect
kite = KiteConnect(api_key=API_KEY)

# Logging setup
logging.basicConfig(level=logging.INFO, 
                    format='%(asctime)s - %(levelname)s - %(message)s',
                    handlers=[
                        logging.FileHandler('kite_app.log'),
                        logging.StreamHandler()
                    ])

# Global variable to store access token
access_token = None

def get_db_connection():
    """Create database connection"""
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        return conn
    except Exception as e:
        logging.error(f"Database connection error: {e}")
        return None

def save_access_token(token):
    """Save access token to database"""
    conn = get_db_connection()
    if conn:
        try:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO access_tokens (access_token, created_at)
                VALUES (%s, %s)
            """, (token, datetime.now()))
            conn.commit()
            cursor.close()
            conn.close()
            logging.info("Access token saved to database")
        except Exception as e:
            logging.error(f"Error saving access token: {e}")
            conn.close()

def get_saved_access_token():
    """Retrieve the latest active access token from database"""
    conn = get_db_connection()
    if conn:
        try:
            cursor = conn.cursor(cursor_factory=RealDictCursor)
            cursor.execute("""
                SELECT access_token, created_at FROM access_tokens 
                WHERE DATE(created_at) = CURRENT_DATE
                ORDER BY created_at DESC LIMIT 1
            """)
            result = cursor.fetchone()
            cursor.close()
            conn.close()
            if result:
                return result['access_token']
            return None
        except Exception as e:
            logging.error(f"Error retrieving access token: {e}")
            conn.close()
            return None
    return None

@app.route('/')
def index():
    """Home page with login link"""
    global access_token
    access_token = get_saved_access_token()
    
    if access_token:
        return f"""
        <h1>Kite Trading App</h1>
        <p>Access token is active for today.</p>
        <p><a href="/status">View Status</a></p>
        <p><a href="/manual_fetch">Manual Fetch Data</a></p>
        <p><a href="/login">Re-authenticate</a></p>
        """
    else:
        return f"""
        <h1>Kite Trading App</h1>
        <p>Please login to get access token</p>
        <p><a href="/login">Login with Kite</a></p>
        """

@app.route('/login')
def login():
    """Redirect to Kite login page"""
    login_url = kite.login_url()
    logging.info(f"Redirecting to Kite login: {login_url}")
    return redirect(login_url)

@app.route('/auth/kite/callback')
def kite_callback():
    """Handle Kite authentication callback"""
    global access_token
    
    request_token = request.args.get('request_token')
    
    if not request_token:
        return "Authentication failed: No request token received", 400
    
    try:
        # Generate access token
        data = kite.generate_session(request_token, api_secret=API_SECRET)
        access_token = data['access_token']
        
        # Set access token for kite instance
        kite.set_access_token(access_token)
        
        # Save to database
        save_access_token(access_token)
        
        logging.info("Successfully authenticated and access token generated")
        
        return f"""
        <h1>Authentication Successful!</h1>
        <p>Access Token: {access_token[:20]}...</p>
        <p><a href="/status">View Status</a></p>
        <p><a href="/manual_fetch">Fetch Data Now</a></p>
        """
    except Exception as e:
        logging.error(f"Authentication error: {e}")
        return f"Authentication failed: {str(e)}", 500

@app.route('/postback', methods=['POST'])
def postback():
    """Handle postback from Kite (for order updates)"""
    data = request.json
    logging.info(f"Postback received: {data}")
    
    return jsonify({"status": "success"}), 200

def get_spot_prices():
    """Fetch spot prices for NIFTY and BANKNIFTY"""
    global access_token
    
    if not access_token:
        access_token = get_saved_access_token()
        if access_token:
            kite.set_access_token(access_token)
        else:
            logging.error("No access token available")
            return None, None
    
    try:
        quotes = kite.quote(['NSE:NIFTY 50', 'NSE:NIFTY BANK'])
        
        nifty_price = quotes['NSE:NIFTY 50']['last_price']
        banknifty_price = quotes['NSE:NIFTY BANK']['last_price']
        
        logging.info(f"NIFTY: {nifty_price}, BANKNIFTY: {banknifty_price}")
        return nifty_price, banknifty_price
    except Exception as e:
        logging.error(f"Error fetching spot prices: {e}")
        return None, None

def get_nearest_strike(price, step=50):
    """Round to nearest strike price"""
    return round(price / step) * step

def get_option_chain(symbol, spot_price, levels=6):
    """Fetch option chain data for given symbol"""
    global access_token
    
    if not access_token:
        access_token = get_saved_access_token()
        if access_token:
            kite.set_access_token(access_token)
        else:
            logging.error("No access token available")
            return []
    
    try:
        # Determine step and expiry
        step = 50 if symbol == 'NIFTY' else 100
        
        # Get current expiry (weekly for NIFTY, weekly for BANKNIFTY)
        instruments = kite.instruments('NFO')
        
        # Filter for current week expiry
        today = datetime.now()
        current_expiry = None
        
        for inst in instruments:
            if inst['name'] == symbol and inst['instrument_type'] == 'CE':
                expiry_date = inst['expiry']
                if expiry_date >= today.date():
                    if current_expiry is None or expiry_date < current_expiry:
                        current_expiry = expiry_date
        
        if not current_expiry:
            logging.error(f"No expiry found for {symbol}")
            return []
        
        # Calculate ATM strike
        atm_strike = get_nearest_strike(spot_price, step)
        
        # Generate strikes (6 levels above and below)
        strikes = []
        for i in range(-levels, levels + 1):
            strikes.append(atm_strike + (i * step))
        
        # Build instrument identifiers
        option_symbols = []
        for strike in strikes:
            ce_symbol = f"NFO:{symbol}{current_expiry.strftime('%y%#m%d')}{strike}CE"
            pe_symbol = f"NFO:{symbol}{current_expiry.strftime('%y%#m%d')}{strike}PE"
            option_symbols.extend([ce_symbol, pe_symbol])
        
        # Fetch quotes
        quotes = kite.quote(option_symbols)
        
        option_data = []
        for strike in strikes:
            ce_symbol = f"NFO:{symbol}{current_expiry.strftime('%y%#m%d')}{strike}CE"
            pe_symbol = f"NFO:{symbol}{current_expiry.strftime('%y%#m%d')}{strike}PE"
            
            ce_data = quotes.get(ce_symbol, {})
            pe_data = quotes.get(pe_symbol, {})
            
            option_data.append({
                'strike': strike,
                'ce_price': ce_data.get('last_price', 0),
                'ce_oi': ce_data.get('oi', 0),
                'ce_oi_change': ce_data.get('oi_day_high', 0) - ce_data.get('oi_day_low', 0),
                'pe_price': pe_data.get('last_price', 0),
                'pe_oi': pe_data.get('oi', 0),
                'pe_oi_change': pe_data.get('oi_day_high', 0) - pe_data.get('oi_day_low', 0),
                'expiry': current_expiry
            })
        
        return option_data
    except Exception as e:
        logging.error(f"Error fetching option chain for {symbol}: {e}")
        return []

def detect_divergence(option_data):
    """Detect Put-Call ratio divergence"""
    if not option_data:
        return None
    
    total_ce_oi = sum([opt['ce_oi'] for opt in option_data])
    total_pe_oi = sum([opt['pe_oi'] for opt in option_data])
    
    if total_ce_oi == 0:
        return None
    
    pcr = total_pe_oi / total_ce_oi
    
    # Divergence logic: PCR > 1.5 (Bullish) or PCR < 0.7 (Bearish)
    divergence = None
    if pcr > 1.5:
        divergence = 'BULLISH'
    elif pcr < 0.7:
        divergence = 'BEARISH'
    else:
        divergence = 'NEUTRAL'
    
    return {
        'pcr': pcr,
        'signal': divergence,
        'total_ce_oi': total_ce_oi,
        'total_pe_oi': total_pe_oi
    }

def save_to_database(symbol, spot_price, option_data, divergence):
    """Save data to PostgreSQL database"""
    conn = get_db_connection()
    if not conn:
        return
    
    try:
        cursor = conn.cursor()
        timestamp = datetime.now()
        
        # Save spot price
        cursor.execute("""
            INSERT INTO spot_prices (symbol, price, timestamp)
            VALUES (%s, %s, %s)
        """, (symbol, spot_price, timestamp))
        
        # Save option data
        for opt in option_data:
            # Save CE data
            cursor.execute("""
                INSERT INTO option_data 
                (symbol, strike, option_type, price, oi, oi_change, timestamp)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
            """, (symbol, opt['strike'], 'CE', opt['ce_price'], opt['ce_oi'], opt['ce_oi_change'], timestamp))
            
            # Save PE data
            cursor.execute("""
                INSERT INTO option_data 
                (symbol, strike, option_type, price, oi, oi_change, timestamp)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
            """, (symbol, opt['strike'], 'PE', opt['pe_price'], opt['pe_oi'], opt['pe_oi_change'], timestamp))
        
        # Save divergence
        if divergence:
            cursor.execute("""
                INSERT INTO divergence 
                (symbol, pcr, signal, timestamp)
                VALUES (%s, %s, %s, %s)
            """, (symbol, divergence['pcr'], divergence['signal'], timestamp))
        
        conn.commit()
        cursor.close()
        conn.close()
        logging.info(f"Data saved for {symbol} at {timestamp}")
    except Exception as e:
        logging.error(f"Error saving to database: {e}")
        conn.close()

def fetch_and_store_data():
    """Main function to fetch and store all data"""
    logging.info("Starting data fetch cycle...")
    
    # Check if market hours (9:15 AM to 3:30 PM on weekdays)
    now = datetime.now()
    if now.weekday() >= 5:  # Saturday or Sunday
        logging.info("Market closed (weekend)")
        return
    
    market_start = now.replace(hour=9, minute=15, second=0)
    market_end = now.replace(hour=15, minute=30, second=0)
    
    if not (market_start <= now <= market_end):
        logging.info("Outside market hours")
        return
    
    # Fetch NIFTY data
    nifty_price, banknifty_price = get_spot_prices()
    
    if nifty_price:
        nifty_options = get_option_chain('NIFTY', nifty_price, levels=6)
        nifty_divergence = detect_divergence(nifty_options)
        save_to_database('NIFTY', nifty_price, nifty_options, nifty_divergence)
    
    if banknifty_price:
        banknifty_options = get_option_chain('BANKNIFTY', banknifty_price, levels=6)
        banknifty_divergence = detect_divergence(banknifty_options)
        save_to_database('BANKNIFTY', banknifty_price, banknifty_options, banknifty_divergence)
    
    logging.info("Data fetch cycle completed")

@app.route('/manual_fetch')
def manual_fetch():
    """Manual trigger for data fetch"""
    fetch_and_store_data()
    return "Data fetch initiated. Check logs for details. <br><a href='/status'>View Status</a>"

@app.route('/status')
def status():
    """Show current status"""
    global access_token
    
    if not access_token:
        access_token = get_saved_access_token()
    
    conn = get_db_connection()
    status_info = {
        'access_token': 'Active' if access_token else 'Not available',
        'database': 'Connected' if conn else 'Not connected',
        'last_fetch': 'Unknown'
    }
    
    if conn:
        try:
            cursor = conn.cursor(cursor_factory=RealDictCursor)
            cursor.execute("""
                SELECT MAX(timestamp) as last_time FROM spot_prices
            """)
            result = cursor.fetchone()
            if result and result['last_time']:
                status_info['last_fetch'] = result['last_time'].strftime('%Y-%m-%d %H:%M:%S')
            cursor.close()
            conn.close()
        except:
            pass
    
    return jsonify(status_info)

# Scheduler setup
scheduler = BackgroundScheduler()
scheduler.add_job(func=fetch_and_store_data, trigger="interval", minutes=1)
scheduler.start()

if __name__ == '__main__':
    # Create tables on startup
    logging.info("Application starting...")
    app.run(host='0.0.0.0', port=5000, debug=False)
