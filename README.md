# Kite Trading Application

A comprehensive Flask-based application for automated Zerodha Kite trading data collection and analysis.

## Features

- **Automated Data Collection**: Collects NIFTY and BANKNIFTY spot prices and options data every minute during market hours
- **PCR Analysis**: Calculates Put-Call Ratio and generates trading signals
- **Divergence Detection**: Identifies bullish/bearish signals based on PCR thresholds
- **Web Interface**: Simple web interface for monitoring and manual operations
- **Database Storage**: PostgreSQL backend for reliable data storage
- **Apache Integration**: Production-ready deployment with SSL support

## Prerequisites

- Ubuntu 20.04+ with Apache and PostgreSQL
- Python 3.8+
- Zerodha Kite API credentials
- Domain with SSL certificate (Let's Encrypt)

## Quick Setup

1. **Clone or download the application files**
2. **Run the setup script**:
   ```bash
   chmod +x setup.sh
   ./setup.sh
   ```
3. **Configure your credentials** in `/var/www/kite_app/.env`
4. **Set PostgreSQL password**:
   ```bash
   sudo -u postgres psql
   ALTER USER postgres PASSWORD 'your_secure_password';
   \q
   ```
5. **Visit your domain** and complete authentication

## Manual Setup

### 1. System Dependencies
```bash
sudo apt update && sudo apt upgrade -y
sudo apt install python3 python3-pip python3-venv libpq-dev apache2 libapache2-mod-proxy-html certbot python3-certbot-apache -y
sudo a2enmod proxy proxy_http ssl headers rewrite
```

### 2. SSL Certificate
```bash
sudo certbot --apache -d yourdomain.com
```

### 3. Application Setup
```bash
sudo mkdir -p /var/www/kite_app
cd /var/www/kite_app
sudo python3 -m venv venv
sudo chown -R www-data:www-data /var/www/kite_app
```

### 4. Install Dependencies
```bash
sudo -u www-data /var/www/kite_app/venv/bin/pip install -r requirements.txt
```

### 5. Database Setup
```bash
sudo -u postgres createdb kite_trading
sudo -u postgres psql -d kite_trading -f database_schema.sql
```

### 6. Configuration Files
- Copy `apache_config.conf` to `/etc/apache2/sites-available/kite_app.conf`
- Copy `kite_app.service` to `/etc/systemd/system/`
- Configure `.env` with your credentials

### 7. Start Services
```bash
sudo a2ensite kite_app.conf
sudo systemctl daemon-reload
sudo systemctl enable kite_app.service
sudo systemctl start kite_app.service
sudo systemctl restart apache2
```

## Configuration

### Environment Variables (.env)
```bash
# Generate secret key with: python3 -c "import secrets; print(secrets.token_hex(32))"
FLASK_SECRET_KEY=your_generated_secret_key

# Kite API credentials from Zerodha
KITE_API_KEY=your_kite_api_key
KITE_API_SECRET=your_kite_api_secret

# URLs (replace with your domain)
REDIRECT_URL=https://yourdomain.com/auth/kite/callback
POSTBACK_URL=https://yourdomain.com/postback

# Database configuration
DB_HOST=localhost
DB_PORT=5432
DB_NAME=kite_trading
DB_USER=postgres
DB_PASSWORD=your_postgresql_password
```

## Usage

### Daily Authentication
1. Visit `https://yourdomain.com/login` every morning before market hours
2. Complete Zerodha authentication
3. Data collection will start automatically during market hours

### Monitoring
- **Status Page**: `https://yourdomain.com/status`
- **Manual Data Fetch**: `https://yourdomain.com/manual_fetch`
- **Application Logs**: `sudo journalctl -u kite_app.service -f`

### Database Utilities
```bash
# Initialize database
python3 db_utils.py init

# View database statistics
python3 db_utils.py stats

# Clean old data (older than 30 days)
python3 db_utils.py cleanup --days 30

# Backup database
python3 db_utils.py backup

# View recent data
python3 db_utils.py view --table spot_prices --limit 10
```

### Data Analysis
```bash
# Generate daily report
python3 analysis.py report

# Plot price and PCR data
python3 analysis.py plot --symbol NIFTY --days 7

# Calculate max pain
python3 analysis.py maxpain --symbol NIFTY

# Export data to CSV
python3 analysis.py export --table spot_prices --days 7
```

## Database Schema

### Tables
- **spot_prices**: Index spot prices (NIFTY, BANKNIFTY)
- **option_data**: Option chain data (CE/PE prices, OI, changes)
- **divergence**: PCR calculations and signals
- **access_tokens**: Daily authentication tokens
- **orders**: Order information (optional)

### Useful Queries
```sql
-- Today's spot price range
SELECT symbol, MIN(price) as low, MAX(price) as high, AVG(price) as avg
FROM spot_prices 
WHERE DATE(timestamp) = CURRENT_DATE 
GROUP BY symbol;

-- Latest PCR signals
SELECT * FROM divergence 
WHERE DATE(timestamp) = CURRENT_DATE 
ORDER BY timestamp DESC LIMIT 10;

-- Option chain for NIFTY
SELECT * FROM latest_option_chain 
WHERE symbol = 'NIFTY' 
ORDER BY strike, option_type;
```

## API Endpoints

- `GET /` - Home page with status
- `GET /login` - Initiate Kite authentication
- `GET /auth/kite/callback` - OAuth callback (auto-used)
- `POST /postback` - Order updates (auto-used)
- `GET /status` - Application status (JSON)
- `GET /manual_fetch` - Manual data collection

## Troubleshooting

### Application Not Starting
```bash
sudo systemctl status kite_app.service
sudo journalctl -u kite_app.service -n 50
```

### Database Issues
```bash
sudo systemctl status postgresql
python3 db_utils.py test
```

### Authentication Issues
- Token expires daily - re-authenticate each morning
- Check Kite API credentials in `.env`
- Verify redirect URL in Kite app settings

### Apache Issues
```bash
sudo systemctl status apache2
sudo apache2ctl configtest
sudo tail -f /var/log/apache2/kite_app_error.log
```

## Maintenance

### Regular Tasks
- **Daily**: Authenticate before market hours
- **Weekly**: Check logs and database size
- **Monthly**: Update dependencies and backup database

### Updates
```bash
# Stop service
sudo systemctl stop kite_app.service

# Update code
# Make your changes to app.py or other files

# Restart service
sudo systemctl start kite_app.service
```

### Backup
```bash
# Database backup
python3 db_utils.py backup

# Full application backup
sudo tar -czf kite_app_backup_$(date +%Y%m%d).tar.gz /var/www/kite_app
```

## Security Notes

- Keep `.env` file secure and never commit to version control
- Use strong PostgreSQL password
- SSL certificate auto-renews via certbot
- Regular security updates for system packages
- Monitor logs for suspicious activity

## Support

For issues or questions:
1. Check logs: `sudo journalctl -u kite_app.service -f`
2. Verify database connection: `python3 db_utils.py test`
3. Check Kite API status and credentials
4. Review Apache configuration and SSL certificate

## License

This project is for educational and personal use. Ensure compliance with Zerodha's API terms of service.
