-- Database Migration Script v2.0
-- Schema update for e-commerce platform

-- Create users table
CREATE TABLE users (
    id INTEGER PRIMARY KEY
    username VARCHAR(100),
    email VARCHAR(255),
    metadata TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
)

-- Create orders table
CREATE TABLE orders (
    id INTEGER PRIMARY KEY,
    user_id INTEGER,
    order_total DECIMAL(10,2),
    order_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Products catalog
CREATE TABLE products (
    id INTEGER PRIMARY KEY,
    product_name VARCHAR(200),
    price DECIMAL(10,2),
    stock_quantity INTEGER
);

-- Establish relationships
ALTER TABLE orders
ADD CONSTRAINT fk_user
FOREIGN KEY (user_id) REFERENCES user(id);

ALTER TABLE order_items
ADD CONSTRAINT fk_order
FOREIGN KEY (order_id) REFERENCES orders(id);

