-- PostgreSQL Database Schema for Kite Trading Application
-- Run this script to create the required database and tables

-- Create database (run this as postgres superuser)
-- CREATE DATABASE kite_trading;
-- \c kite_trading;

-- Create tables for the application

-- Table to store access tokens
CREATE TABLE IF NOT EXISTS access_tokens (
    id SERIAL PRIMARY KEY,
    access_token VARCHAR(255) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    expires_at TIMESTAMP DEFAULT (CURRENT_TIMESTAMP + INTERVAL '24 hours')
);

-- Table to store spot prices
CREATE TABLE IF NOT EXISTS spot_prices (
    id SERIAL PRIMARY KEY,
    symbol VARCHAR(20) NOT NULL,
    price DECIMAL(10,2) NOT NULL,
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_symbol_timestamp (symbol, timestamp)
);

-- Table to store option data
CREATE TABLE IF NOT EXISTS option_data (
    id SERIAL PRIMARY KEY,
    symbol VARCHAR(20) NOT NULL,
    strike DECIMAL(10,2) NOT NULL,
    option_type VARCHAR(2) NOT NULL CHECK (option_type IN ('CE', 'PE')),
    price DECIMAL(10,4) NOT NULL DEFAULT 0,
    oi INTEGER NOT NULL DEFAULT 0,
    oi_change INTEGER NOT NULL DEFAULT 0,
    volume INTEGER DEFAULT 0,
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_option_symbol_timestamp (symbol, timestamp),
    INDEX idx_option_strike_type (strike, option_type)
);

-- Table to store divergence analysis
CREATE TABLE IF NOT EXISTS divergence (
    id SERIAL PRIMARY KEY,
    symbol VARCHAR(20) NOT NULL,
    pcr DECIMAL(8,4) NOT NULL,
    signal VARCHAR(10) NOT NULL CHECK (signal IN ('BULLISH', 'BEARISH', 'NEUTRAL')),
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_divergence_symbol_timestamp (symbol, timestamp)
);

-- Table to store order information (optional)
CREATE TABLE IF NOT EXISTS orders (
    id SERIAL PRIMARY KEY,
    order_id VARCHAR(50) UNIQUE NOT NULL,
    symbol VARCHAR(50) NOT NULL,
    transaction_type VARCHAR(10) NOT NULL CHECK (transaction_type IN ('BUY', 'SELL')),
    order_type VARCHAR(20) NOT NULL,
    quantity INTEGER NOT NULL,
    price DECIMAL(10,4),
    status VARCHAR(20) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_orders_symbol (symbol),
    INDEX idx_orders_status (status)
);

-- Create views for easier data access

-- View for latest spot prices
CREATE OR REPLACE VIEW latest_spot_prices AS
SELECT DISTINCT ON (symbol) 
    symbol, 
    price, 
    timestamp
FROM spot_prices 
ORDER BY symbol, timestamp DESC;

-- View for latest option chain
CREATE OR REPLACE VIEW latest_option_chain AS
SELECT DISTINCT ON (symbol, strike, option_type)
    symbol,
    strike,
    option_type,
    price,
    oi,
    oi_change,
    volume,
    timestamp
FROM option_data 
ORDER BY symbol, strike, option_type, timestamp DESC;

-- View for PCR calculation
CREATE OR REPLACE VIEW pcr_analysis AS
SELECT 
    symbol,
    DATE(timestamp) as date,
    AVG(pcr) as avg_pcr,
    MIN(pcr) as min_pcr,
    MAX(pcr) as max_pcr,
    COUNT(*) as data_points,
    MAX(timestamp) as last_updated
FROM divergence 
GROUP BY symbol, DATE(timestamp)
ORDER BY symbol, date DESC;

-- Create indexes for better performance
CREATE INDEX IF NOT EXISTS idx_spot_prices_symbol_date ON spot_prices (symbol, DATE(timestamp));
CREATE INDEX IF NOT EXISTS idx_option_data_symbol_date ON option_data (symbol, DATE(timestamp));
CREATE INDEX IF NOT EXISTS idx_divergence_symbol_date ON divergence (symbol, DATE(timestamp));
CREATE INDEX IF NOT EXISTS idx_access_tokens_date ON access_tokens (DATE(created_at));

-- Insert sample configuration data (optional)
-- You can add default configuration here

-- Create a function to clean old data (optional)
CREATE OR REPLACE FUNCTION cleanup_old_data()
RETURNS void AS $$
BEGIN
    -- Delete spot prices older than 30 days
    DELETE FROM spot_prices WHERE timestamp < NOW() - INTERVAL '30 days';
    
    -- Delete option data older than 30 days
    DELETE FROM option_data WHERE timestamp < NOW() - INTERVAL '30 days';
    
    -- Delete divergence data older than 30 days
    DELETE FROM divergence WHERE timestamp < NOW() - INTERVAL '30 days';
    
    -- Delete old access tokens
    DELETE FROM access_tokens WHERE created_at < NOW() - INTERVAL '7 days';
    
    -- Log cleanup
    RAISE NOTICE 'Old data cleanup completed at %', NOW();
END;
$$ LANGUAGE plpgsql;

-- Create a scheduled cleanup job (you may need to set this up manually)
-- SELECT cron.schedule('cleanup-old-data', '0 2 * * *', 'SELECT cleanup_old_data();');

-- Grant permissions to application user (adjust as needed)
-- GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO your_app_user;
-- GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO your_app_user;

-- Create a trigger to update timestamps
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ language 'plpgsql';

-- Add updated_at trigger to orders table
CREATE TRIGGER update_orders_updated_at 
    BEFORE UPDATE ON orders 
    FOR EACH ROW 
    EXECUTE FUNCTION update_updated_at_column();

-- Useful queries for monitoring

-- Query to check today's data collection
-- SELECT 
--     symbol,
--     COUNT(*) as records,
--     MIN(timestamp) as first_record,
--     MAX(timestamp) as last_record
-- FROM spot_prices 
-- WHERE DATE(timestamp) = CURRENT_DATE 
-- GROUP BY symbol;

-- Query to check PCR trends
-- SELECT 
--     symbol,
--     pcr,
--     signal,
--     timestamp
-- FROM divergence 
-- WHERE DATE(timestamp) = CURRENT_DATE 
-- ORDER BY timestamp DESC;

-- Query to check option chain for current strikes
-- SELECT 
--     symbol,
--     strike,
--     option_type,
--     price,
--     oi,
--     timestamp
-- FROM latest_option_chain 
-- WHERE symbol = 'NIFTY' 
-- ORDER BY strike, option_type;
