# Kite Trading Application - Deployment Checklist

## Pre-Deployment Checklist

### 1. Server Requirements
- [ ] Ubuntu 20.04+ server with root/sudo access
- [ ] Domain name pointing to server IP
- [ ] Minimum 2GB RAM, 20GB storage
- [ ] Internet connection for API calls

### 2. Zerodha Kite API Setup
- [ ] Zerodha trading account active
- [ ] Kite API app created at https://developers.kite.trade/
- [ ] API Key and API Secret obtained
- [ ] Redirect URL set to: `https://yourdomain.com/auth/kite/callback`
- [ ] Postback URL set to: `https://yourdomain.com/postback`

### 3. Required Files Ready
- [ ] `app.py` - Main Flask application
- [ ] `requirements.txt` - Python dependencies
- [ ] `.env` - Environment configuration
- [ ] `database_schema.sql` - Database structure
- [ ] `apache_config.conf` - Apache configuration
- [ ] `kite_app.service` - Systemd service file
- [ ] `setup.sh` - Automated setup script
- [ ] `db_utils.py` - Database utilities
- [ ] `analysis.py` - Data analysis tools

## Deployment Steps

### Step 1: Initial Server Setup
```bash
# Update system
sudo apt update && sudo apt upgrade -y

# Install basic requirements
sudo apt install python3 python3-pip python3-venv libpq-dev apache2 libapache2-mod-proxy-html certbot python3-certbot-apache -y

# Enable Apache modules
sudo a2enmod proxy proxy_http ssl headers rewrite
```
- [ ] System updated
- [ ] Packages installed
- [ ] Apache modules enabled

### Step 2: SSL Certificate
```bash
# Get SSL certificate
sudo certbot --apache -d yourdomain.com
```
- [ ] SSL certificate obtained and installed
- [ ] HTTPS working

### Step 3: Database Setup
```bash
# Create database
sudo -u postgres createdb kite_trading

# Set password
sudo -u postgres psql
ALTER USER postgres PASSWORD 'your_secure_password';
\q

# Run schema
sudo -u postgres psql -d kite_trading -f database_schema.sql
```
- [ ] Database created
- [ ] Password set
- [ ] Tables created

### Step 4: Application Setup
```bash
# Create directory
sudo mkdir -p /var/www/kite_app
cd /var/www/kite_app

# Copy files (upload all your files here)
# Create virtual environment
sudo python3 -m venv venv
sudo chown -R www-data:www-data /var/www/kite_app

# Install dependencies
sudo -u www-data /var/www/kite_app/venv/bin/pip install -r requirements.txt
```
- [ ] Files uploaded to server
- [ ] Virtual environment created
- [ ] Dependencies installed

### Step 5: Configuration
```bash
# Configure .env file
sudo nano /var/www/kite_app/.env
```

Edit `.env` with your actual values:
- [ ] `FLASK_SECRET_KEY` - Generate with: `python3 -c "import secrets; print(secrets.token_hex(32))"`
- [ ] `KITE_API_KEY` - Your Kite API key
- [ ] `KITE_API_SECRET` - Your Kite API secret
- [ ] `REDIRECT_URL` - https://yourdomain.com/auth/kite/callback
- [ ] `POSTBACK_URL` - https://yourdomain.com/postback
- [ ] `DB_PASSWORD` - Your PostgreSQL password

### Step 6: Apache Configuration
```bash
# Copy and enable Apache config
sudo cp apache_config.conf /etc/apache2/sites-available/kite_app.conf
sudo a2ensite kite_app.conf
sudo a2dissite 000-default.conf
sudo apache2ctl configtest
sudo systemctl restart apache2
```
- [ ] Apache configuration copied
- [ ] Site enabled
- [ ] Configuration tested
- [ ] Apache restarted

### Step 7: Systemd Service
```bash
# Install and start service
sudo cp kite_app.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable kite_app.service
sudo systemctl start kite_app.service
sudo systemctl status kite_app.service
```
- [ ] Service file installed
- [ ] Service enabled
- [ ] Service started
- [ ] Service running correctly

### Step 8: File Permissions
```bash
# Set proper permissions
sudo chown -R www-data:www-data /var/www/kite_app
sudo chmod 755 /var/www/kite_app
sudo chmod 644 /var/www/kite_app/app.py
sudo chmod 600 /var/www/kite_app/.env
```
- [ ] Ownership set correctly
- [ ] File permissions set

### Step 9: Firewall
```bash
# Configure firewall
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
sudo ufw --force enable
```
- [ ] Firewall configured
- [ ] Ports opened

## Post-Deployment Verification

### Step 10: Test Application
- [ ] Visit `https://yourdomain.com` - Home page loads
- [ ] Click "Login with Kite" - Redirects to Zerodha
- [ ] Complete authentication - Returns to app
- [ ] Visit `https://yourdomain.com/status` - Shows authenticated status
- [ ] Visit `https://yourdomain.com/manual_fetch` - Fetches data successfully

### Step 11: Verify Database
```bash
# Check database
python3 db_utils.py test
python3 db_utils.py stats
python3 db_utils.py view --table access_tokens --limit 5
```
- [ ] Database connection working
- [ ] Access token saved
- [ ] Tables populated

### Step 12: Monitor Logs
```bash
# Check logs
sudo journalctl -u kite_app.service -f
sudo tail -f /var/log/apache2/kite_app_error.log
```
- [ ] Application logs clean
- [ ] No error messages
- [ ] Data collection starting during market hours

## Production Checklist

### Security
- [ ] `.env` file has secure permissions (600)
- [ ] PostgreSQL password is strong
- [ ] SSL certificate is valid and auto-renewing
- [ ] Firewall is properly configured
- [ ] Only necessary ports are open

### Monitoring
- [ ] Log rotation configured
- [ ] Database backup strategy in place
- [ ] Monitoring alerts set up (optional)
- [ ] Regular health checks planned

### Maintenance
- [ ] Update procedures documented
- [ ] Backup procedures tested
- [ ] Recovery procedures documented
- [ ] Contact information for support

## Daily Operations

### Morning Routine (Before Market Hours)
- [ ] Visit `https://yourdomain.com/login`
- [ ] Complete Zerodha authentication
- [ ] Verify data collection starts at 9:15 AM

### Monitoring During Market Hours
- [ ] Check `https://yourdomain.com/status` periodically
- [ ] Monitor logs: `sudo journalctl -u kite_app.service -f`
- [ ] Verify data is being collected every minute

### End of Day
- [ ] Review collected data
- [ ] Check for any errors in logs
- [ ] Verify divergence signals calculated

## Troubleshooting Quick Reference

### Application Not Starting
```bash
sudo systemctl status kite_app.service
sudo journalctl -u kite_app.service -n 50
```

### Database Issues
```bash
python3 db_utils.py test
sudo systemctl status postgresql
```

### Authentication Issues
- Re-authenticate: Visit `/login`
- Check API credentials in `.env`
- Verify redirect URL in Kite app

### Apache Issues
```bash
sudo systemctl status apache2
sudo apache2ctl configtest
sudo tail -f /var/log/apache2/kite_app_error.log
```

## Emergency Contacts
- Server Administrator: [Your Contact]
- Zerodha Support: [If needed]
- Domain/SSL Provider: [Your Provider]

## Notes
- Market hours: 9:15 AM - 3:30 PM (Mon-Fri)
- Token expires daily - re-authenticate each morning
- Data is collected every minute during market hours
- Database cleanup runs automatically (configurable)

---

## Final Verification Commands

Run these commands to verify everything is working:

```bash
# Check all services
sudo systemctl status apache2 postgresql kite_app.service

# Test database
python3 db_utils.py test

# Check recent data
python3 db_utils.py view --table spot_prices --limit 3

# Generate report (after some data is collected)
python3 analysis.py report
```

**Deployment Complete!** ✅

Your Kite Trading application is now ready for production use.
