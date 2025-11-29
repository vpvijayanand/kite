#!/usr/bin/env python3
"""
Configuration validator for Kite Trading Application
Validates all configuration and dependencies before deployment
"""

import os
import sys
import subprocess
import psycopg2
from pathlib import Path
import requests
from dotenv import load_dotenv

# Color codes for output
class Colors:
    GREEN = '\033[92m'
    YELLOW = '\033[93m'
    RED = '\033[91m'
    BLUE = '\033[94m'
    BOLD = '\033[1m'
    END = '\033[0m'

def print_status(message, status="info"):
    """Print colored status message"""
    if status == "success":
        print(f"{Colors.GREEN}✓ {message}{Colors.END}")
    elif status == "warning":
        print(f"{Colors.YELLOW}⚠ {message}{Colors.END}")
    elif status == "error":
        print(f"{Colors.RED}✗ {message}{Colors.END}")
    else:
        print(f"{Colors.BLUE}ℹ {message}{Colors.END}")

def check_python_version():
    """Check Python version"""
    version = sys.version_info
    if version.major >= 3 and version.minor >= 8:
        print_status(f"Python version {version.major}.{version.minor}.{version.micro}", "success")
        return True
    else:
        print_status(f"Python version {version.major}.{version.minor}.{version.micro} is too old (need 3.8+)", "error")
        return False

def check_system_packages():
    """Check required system packages"""
    packages = [
        ('apache2', 'Apache web server'),
        ('postgresql', 'PostgreSQL database'),
        ('python3-venv', 'Python virtual environment'),
        ('libpq-dev', 'PostgreSQL development files')
    ]
    
    all_ok = True
    for package, description in packages:
        try:
            result = subprocess.run(['dpkg', '-l', package], capture_output=True, text=True)
            if result.returncode == 0:
                print_status(f"{description} installed", "success")
            else:
                print_status(f"{description} not installed", "error")
                all_ok = False
        except FileNotFoundError:
            print_status("dpkg not found - not running on Debian/Ubuntu?", "warning")
            return False
    
    return all_ok

def check_apache_modules():
    """Check required Apache modules"""
    modules = ['proxy', 'proxy_http', 'ssl', 'headers', 'rewrite']
    all_ok = True
    
    for module in modules:
        try:
            result = subprocess.run(['apache2ctl', '-M'], capture_output=True, text=True)
            if f"{module}_module" in result.stdout:
                print_status(f"Apache module {module} enabled", "success")
            else:
                print_status(f"Apache module {module} not enabled", "error")
                all_ok = False
        except FileNotFoundError:
            print_status("apache2ctl not found", "error")
            return False
    
    return all_ok

def check_env_file():
    """Check .env configuration file"""
    env_file = Path('.env')
    if not env_file.exists():
        print_status(".env file not found", "error")
        return False
    
    load_dotenv()
    
    required_vars = [
        'FLASK_SECRET_KEY',
        'KITE_API_KEY',
        'KITE_API_SECRET',
        'DB_PASSWORD'
    ]
    
    all_ok = True
    for var in required_vars:
        value = os.getenv(var)
        if value and value != f'your_{var.lower()}_here':
            print_status(f"{var} configured", "success")
        else:
            print_status(f"{var} not configured or using default value", "error")
            all_ok = False
    
    return all_ok

def check_database_connection():
    """Check database connection"""
    load_dotenv()
    
    db_config = {
        'host': os.getenv('DB_HOST', 'localhost'),
        'database': os.getenv('DB_NAME', 'kite_trading'),
        'user': os.getenv('DB_USER', 'postgres'),
        'password': os.getenv('DB_PASSWORD'),
        'port': os.getenv('DB_PORT', '5432')
    }
    
    try:
        conn = psycopg2.connect(**db_config)
        cur = conn.cursor()
        cur.execute("SELECT version()")
        version = cur.fetchone()[0]
        print_status(f"Database connection successful - {version[:50]}...", "success")
        
        # Check if tables exist
        cur.execute("""
            SELECT table_name FROM information_schema.tables 
            WHERE table_schema = 'public'
        """)
        tables = [row[0] for row in cur.fetchall()]
        
        required_tables = ['spot_prices', 'option_data', 'divergence', 'access_tokens']
        for table in required_tables:
            if table in tables:
                print_status(f"Table {table} exists", "success")
            else:
                print_status(f"Table {table} missing", "error")
        
        conn.close()
        return True
        
    except Exception as e:
        print_status(f"Database connection failed: {e}", "error")
        return False

def check_python_packages():
    """Check required Python packages"""
    packages = [
        'flask',
        'kiteconnect',
        'psycopg2',
        'python-dotenv',
        'gunicorn'
    ]
    
    all_ok = True
    for package in packages:
        try:
            __import__(package.replace('-', '_'))
            print_status(f"Python package {package} installed", "success")
        except ImportError:
            print_status(f"Python package {package} not installed", "error")
            all_ok = False
    
    return all_ok

def check_file_permissions():
    """Check file permissions"""
    files_to_check = [
        ('.env', 0o600),
        ('app.py', 0o644),
        ('db_utils.py', 0o755),
        ('analysis.py', 0o755)
    ]
    
    all_ok = True
    for filename, expected_mode in files_to_check:
        filepath = Path(filename)
        if filepath.exists():
            actual_mode = filepath.stat().st_mode & 0o777
            if actual_mode == expected_mode:
                print_status(f"{filename} has correct permissions ({oct(expected_mode)})", "success")
            else:
                print_status(f"{filename} has incorrect permissions ({oct(actual_mode)}, should be {oct(expected_mode)})", "warning")
        else:
            print_status(f"{filename} not found", "error")
            all_ok = False
    
    return all_ok

def check_ssl_certificate():
    """Check SSL certificate"""
    load_dotenv()
    domain = os.getenv('REDIRECT_URL', '').replace('https://', '').split('/')[0]
    
    if not domain:
        print_status("No domain configured in REDIRECT_URL", "warning")
        return False
    
    try:
        response = requests.get(f"https://{domain}", timeout=10)
        print_status(f"SSL certificate for {domain} is valid", "success")
        return True
    except requests.exceptions.SSLError:
        print_status(f"SSL certificate for {domain} has issues", "error")
        return False
    except requests.exceptions.RequestException as e:
        print_status(f"Could not check SSL for {domain}: {e}", "warning")
        return False

def check_services():
    """Check if services are running"""
    services = ['apache2', 'postgresql']
    all_ok = True
    
    for service in services:
        try:
            result = subprocess.run(['systemctl', 'is-active', service], capture_output=True, text=True)
            if result.stdout.strip() == 'active':
                print_status(f"Service {service} is running", "success")
            else:
                print_status(f"Service {service} is not running", "error")
                all_ok = False
        except FileNotFoundError:
            print_status("systemctl not found", "error")
            return False
    
    return all_ok

def check_port_availability():
    """Check if required ports are available"""
    import socket
    
    ports = [
        (80, 'HTTP'),
        (443, 'HTTPS'),
        (5432, 'PostgreSQL')
    ]
    
    all_ok = True
    for port, description in ports:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.settimeout(1)
            result = sock.connect_ex(('localhost', port))
            if result == 0:
                print_status(f"Port {port} ({description}) is open", "success")
            else:
                print_status(f"Port {port} ({description}) is not accessible", "warning")
    
    return all_ok

def generate_config_report():
    """Generate comprehensive configuration report"""
    print(f"\n{Colors.BOLD}=== Kite Trading Application Configuration Validator ==={Colors.END}\n")
    
    checks = [
        ("Python Version", check_python_version),
        ("System Packages", check_system_packages),
        ("Apache Modules", check_apache_modules),
        ("Environment Configuration", check_env_file),
        ("Python Packages", check_python_packages),
        ("Database Connection", check_database_connection),
        ("File Permissions", check_file_permissions),
        ("Services Status", check_services),
        ("Port Availability", check_port_availability),
        ("SSL Certificate", check_ssl_certificate),
    ]
    
    results = []
    
    for check_name, check_func in checks:
        print(f"\n{Colors.BOLD}--- {check_name} ---{Colors.END}")
        try:
            result = check_func()
            results.append((check_name, result))
        except Exception as e:
            print_status(f"Error during {check_name} check: {e}", "error")
            results.append((check_name, False))
    
    # Summary
    print(f"\n{Colors.BOLD}=== Summary ==={Colors.END}")
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    print(f"Checks passed: {passed}/{total}")
    
    if passed == total:
        print_status("All checks passed! Application is ready for deployment.", "success")
    else:
        print_status("Some checks failed. Please fix the issues before deployment.", "error")
        print("\nFailed checks:")
        for check_name, result in results:
            if not result:
                print(f"  - {check_name}")
    
    return passed == total

if __name__ == '__main__':
    success = generate_config_report()
    sys.exit(0 if success else 1)
