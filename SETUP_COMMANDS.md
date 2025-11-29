# Comprehensive Setup Commands for Kite Trading Application

## Prerequisites Commands
```bash
# Update system
sudo apt update && sudo apt upgrade -y

# Install required packages
sudo apt install python3 python3-pip python3-venv libpq-dev apache2 libapache2-mod-proxy-html certbot python3-certbot-apache -y

# Enable Apache modules
sudo a2enmod proxy proxy_http ssl headers rewrite
```

## SSL Certificate Setup
```bash
# Install Certbot
sudo apt install certbot python3-certbot-apache -y

# Get SSL certificate (replace with your domain)
sudo certbot --apache -d vijayanandpremnath.cloud
```

## PostgreSQL Database Setup
```bash
# Create database
sudo -u postgres createdb kite_trading

# Set PostgreSQL password
sudo -u postgres psql
ALTER USER postgres PASSWORD 'your_secure_password';
\q

# Run database schema
sudo -u postgres psql -d kite_trading -f database_schema.sql
```

## Application Directory Setup
```bash
# Create application directory
sudo mkdir -p /var/www/kite_app
cd /var/www/kite_app

# Create virtual environment
sudo python3 -m venv venv

# Set ownership
sudo chown -R www-data:www-data /var/www/kite_app
```

## Install Python Dependencies
```bash
# Install requirements
sudo -u www-data /var/www/kite_app/venv/bin/pip install --upgrade pip
sudo -u www-data /var/www/kite_app/venv/bin/pip install -r requirements.txt
```

## Generate Flask Secret Key
```bash
# Generate secret key for .env file
python3 -c "import secrets; print(secrets.token_hex(32))"
```

## File Permissions Setup
```bash
# Set proper permissions
sudo chown -R www-data:www-data /var/www/kite_app
sudo chmod 755 /var/www/kite_app
sudo chmod 644 /var/www/kite_app/app.py
sudo chmod 600 /var/www/kite_app/.env
sudo chmod +x /var/www/kite_app/setup.sh
```

## Apache Configuration
```bash
# Copy Apache configuration
sudo cp apache_config.conf /etc/apache2/sites-available/kite_app.conf

# Enable site
sudo a2ensite kite_app.conf

# Disable default site (optional)
sudo a2dissite 000-default.conf

# Test configuration
sudo apache2ctl configtest

# Restart Apache
sudo systemctl restart apache2
```

## Systemd Service Setup
```bash
# Copy service file
sudo cp kite_app.service /etc/systemd/system/

# Reload systemd
sudo systemctl daemon-reload

# Enable service
sudo systemctl enable kite_app.service

# Start service
sudo systemctl start kite_app.service

# Check status
sudo systemctl status kite_app.service
```

## Firewall Configuration
```bash
# Allow HTTP and HTTPS
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp

# Enable firewall
sudo ufw --force enable

# Check status
sudo ufw status
```

## Database Utility Commands
```bash
# Make db_utils.py executable
chmod +x db_utils.py

# Initialize database
python3 db_utils.py init

# Test database connection
python3 db_utils.py test

# View database statistics
python3 db_utils.py stats

# View recent data
python3 db_utils.py view --table spot_prices --limit 10

# Clean old data (30 days)
python3 db_utils.py cleanup --days 30

# Backup database
python3 db_utils.py backup
```

## Analysis Commands
```bash
# Make analysis.py executable
chmod +x analysis.py

# Generate daily report
python3 analysis.py report

# Generate report for specific date
python3 analysis.py report --date 2024-01-15

# Plot data for NIFTY (last 7 days)
python3 analysis.py plot --symbol NIFTY --days 7

# Calculate max pain for NIFTY
python3 analysis.py maxpain --symbol NIFTY

# Export spot prices to CSV (last 7 days)
python3 analysis.py export --table spot_prices --days 7
```

## Service Management Commands
```bash
# Restart Flask application
sudo systemctl restart kite_app.service

# Stop Flask application
sudo systemctl stop kite_app.service

# Start Flask application
sudo systemctl start kite_app.service

# View application logs
sudo journalctl -u kite_app.service -f

# View last 50 log entries
sudo journalctl -u kite_app.service -n 50

# Restart Apache
sudo systemctl restart apache2

# Check Apache status
sudo systemctl status apache2
```

## Log Monitoring Commands
```bash
# Application logs (real-time)
sudo journalctl -u kite_app.service -f

# Apache error logs
sudo tail -f /var/log/apache2/kite_app_error.log

# Apache access logs
sudo tail -f /var/log/apache2/kite_app_access.log

# Application log file (if configured)
tail -f /var/www/kite_app/kite_app.log

# System logs
sudo journalctl -f
```

## Database Query Commands
```bash
# Connect to database
sudo -u postgres psql -d kite_trading

# Inside PostgreSQL, useful queries:

# Check today's data count
SELECT 
    'spot_prices' as table_name, COUNT(*) as count 
FROM spot_prices 
WHERE DATE(timestamp) = CURRENT_DATE
UNION ALL
SELECT 
    'option_data' as table_name, COUNT(*) as count 
FROM option_data 
WHERE DATE(timestamp) = CURRENT_DATE;

# Latest spot prices
SELECT * FROM latest_spot_prices;

# Recent divergence signals
SELECT * FROM divergence 
WHERE DATE(timestamp) = CURRENT_DATE 
ORDER BY timestamp DESC LIMIT 10;

# PCR analysis for today
SELECT 
    symbol,
    AVG(pcr) as avg_pcr,
    MIN(pcr) as min_pcr,
    MAX(pcr) as max_pcr,
    COUNT(*) as count
FROM divergence
WHERE DATE(timestamp) = CURRENT_DATE
GROUP BY symbol;
```

## Backup and Restore Commands
```bash
# Create database backup
sudo -u postgres pg_dump kite_trading > kite_backup_$(date +%Y%m%d).sql

# Restore database from backup
sudo -u postgres psql kite_trading < kite_backup_20240101.sql

# Full application backup
sudo tar -czf kite_app_backup_$(date +%Y%m%d).tar.gz /var/www/kite_app

# Restore application from backup
sudo tar -xzf kite_app_backup_20240101.tar.gz -C /
```

## SSL Certificate Management
```bash
# Check certificate status
sudo certbot certificates

# Renew certificates (auto-renewal is usually enabled)
sudo certbot renew

# Test renewal process
sudo certbot renew --dry-run
```

## Troubleshooting Commands
```bash
# Check if services are running
sudo systemctl status kite_app.service
sudo systemctl status apache2
sudo systemctl status postgresql

# Check port usage
sudo netstat -tlnp | grep :5000
sudo netstat -tlnp | grep :80
sudo netstat -tlnp | grep :443

# Check Apache configuration
sudo apache2ctl configtest

# Check disk space
df -h

# Check memory usage
free -h

# Check process status
ps aux | grep python
ps aux | grep apache2

# Test database connection
python3 -c "import psycopg2; conn = psycopg2.connect(host='localhost', database='kite_trading', user='postgres', password='your_password'); print('Connection successful')"
```

## Update and Maintenance Commands
```bash
# Update system packages
sudo apt update && sudo apt upgrade -y

# Update Python packages
sudo -u www-data /var/www/kite_app/venv/bin/pip install --upgrade pip
sudo -u www-data /var/www/kite_app/venv/bin/pip install -r requirements.txt --upgrade

# Clean old log files (older than 30 days)
sudo find /var/log -name "*.log" -type f -mtime +30 -delete

# Clean old database data
python3 db_utils.py cleanup --days 30
```

## Quick Status Check Command
```bash
# One-liner to check all services
echo "=== Service Status ===" && \
sudo systemctl is-active kite_app.service apache2 postgresql && \
echo "=== Database Connection ===" && \
python3 db_utils.py test && \
echo "=== Recent Data ===" && \
python3 db_utils.py view --table spot_prices --limit 3
```

## Emergency Stop/Start Commands
```bash
# Emergency stop all services
sudo systemctl stop kite_app.service
sudo systemctl stop apache2

# Emergency start all services
sudo systemctl start postgresql
sudo systemctl start kite_app.service
sudo systemctl start apache2

# Check if everything is running
sudo systemctl status postgresql apache2 kite_app.service
```
