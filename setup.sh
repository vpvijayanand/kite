#!/bin/bash

# Kite Trading Application Setup Script
# This script automates the setup process for Ubuntu servers

set -e  # Exit on any error

# Color codes for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Function to print colored output
print_status() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Check if running as root
if [[ $EUID -eq 0 ]]; then
   print_error "This script should not be run as root"
   exit 1
fi

# Configuration
DOMAIN="vijayanandpremnath.cloud"
APP_DIR="/var/www/kite_app"
DB_NAME="kite_trading"
DB_USER="postgres"

print_status "Starting Kite Trading Application Setup"

# Step 1: Update system and install packages
print_status "Step 1: Installing system packages..."
sudo apt update && sudo apt upgrade -y
sudo apt install python3 python3-pip python3-venv libpq-dev apache2 libapache2-mod-proxy-html certbot python3-certbot-apache -y

# Enable Apache modules
sudo a2enmod proxy proxy_http ssl headers rewrite

# Step 2: Setup SSL Certificate
print_status "Step 2: Setting up SSL certificate..."
print_warning "You will need to enter your email address for Let's Encrypt"
sudo certbot --apache -d $DOMAIN

# Step 3: Create application directory
print_status "Step 3: Creating application directory..."
sudo mkdir -p $APP_DIR
cd $APP_DIR

# Create virtual environment
sudo python3 -m venv venv
sudo chown -R www-data:www-data $APP_DIR

# Step 4: Setup PostgreSQL database
print_status "Step 4: Setting up PostgreSQL database..."
sudo -u postgres createdb $DB_NAME 2>/dev/null || print_warning "Database $DB_NAME already exists"

# Copy and run database schema
sudo cp database_schema.sql /tmp/
sudo -u postgres psql -d $DB_NAME -f /tmp/database_schema.sql

print_warning "Please set PostgreSQL password manually:"
echo "sudo -u postgres psql"
echo "ALTER USER postgres PASSWORD 'your_secure_password';"
echo "\\q"

# Step 5: Install Python dependencies
print_status "Step 5: Installing Python dependencies..."
sudo -u www-data $APP_DIR/venv/bin/pip install --upgrade pip
sudo -u www-data $APP_DIR/venv/bin/pip install -r requirements.txt

# Step 6: Setup configuration files
print_status "Step 6: Setting up configuration files..."

# Copy Apache configuration
sudo cp apache_config.conf /etc/apache2/sites-available/kite_app.conf
sudo a2ensite kite_app.conf
sudo a2dissite 000-default.conf

# Copy systemd service file
sudo cp kite_app.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable kite_app.service

# Step 7: Set proper permissions
print_status "Step 7: Setting file permissions..."
sudo chown -R www-data:www-data $APP_DIR
sudo chmod 755 $APP_DIR
sudo chmod 644 $APP_DIR/app.py
sudo chmod 600 $APP_DIR/.env

# Step 8: Configure firewall
print_status "Step 8: Configuring firewall..."
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
sudo ufw --force enable

# Step 9: Test Apache configuration
print_status "Step 9: Testing Apache configuration..."
sudo apache2ctl configtest

# Step 10: Start services
print_status "Step 10: Starting services..."
sudo systemctl restart apache2
sudo systemctl start kite_app.service

# Check service status
print_status "Checking service status..."
sudo systemctl status kite_app.service --no-pager

print_status "Setup completed successfully!"
print_warning "Important next steps:"
echo "1. Edit /var/www/kite_app/.env with your actual credentials"
echo "2. Set PostgreSQL password as shown above"
echo "3. Generate Flask secret key: python3 -c \"import secrets; print(secrets.token_hex(32))\""
echo "4. Visit https://$DOMAIN to test the application"
echo "5. Complete first-time authentication by visiting https://$DOMAIN/login"

print_status "Useful commands:"
echo "- Check app logs: sudo journalctl -u kite_app.service -f"
echo "- Restart app: sudo systemctl restart kite_app.service"
echo "- Check Apache logs: sudo tail -f /var/log/apache2/kite_app_error.log"
