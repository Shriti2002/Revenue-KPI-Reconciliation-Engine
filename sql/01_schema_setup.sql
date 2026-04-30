create Database olist_revenue_kpi;
Use olist_revenue_kpi;

--- 1. Orders Table creation ---
Create Table orders(
order_id varchar(50) Primary key,
customer_id varchar(50),
order_status varchar(20),
order_purchase_timestamp Datetime,
order_approved_at	datetime,
order_delivered_carrier_date datetime,	
order_delivered_customer_date	datetime,
order_estimated_delivery_date datetime);

--- 2. customers data ---

create table customers (
customer_id	Varchar(50) primary key,
customer_unique_id	varchar(50),
customer_zip_code_prefix int,
customer_city	varchar(50),
customer_state varchar (10)
);

--- 3. geolocation data ---
CREATE TABLE geolocation (
    geolocation_zip_code_prefix INT,             -- The link to Customers/Sellers
    geolocation_lat DECIMAL(10, 8),             -- Precise latitude (e.g., -23.545...)
    geolocation_lng DECIMAL(10, 8),             -- Precise longitude (e.g., -46.639...)
    geolocation_city VARCHAR(100),              -- City name
    geolocation_state VARCHAR(5)                -- State code
);

ALTER TABLE geolocation 
ADD geo_id INT IDENTITY(1,1);

--- 4.  order items ---
CREATE TABLE order_items (
    order_id VARCHAR(50),                       -- Links back to orders table
    order_item_id INT,                          -- Sequence of items in the order
    product_id VARCHAR(50),                     -- Links to products table
    seller_id VARCHAR(50),                      -- Links to sellers table
    shipping_limit_date DATETIME,               -- Seller's deadline to ship
    price DECIMAL(10, 2),                       -- The item cost (Booked Revenue)
    freight_value DECIMAL(10, 2)                -- The shipping cost paid
);

-- 1. Tell SQL the columns cannot be empty
ALTER TABLE order_items ALTER COLUMN order_id VARCHAR(50) NOT NULL;
ALTER TABLE order_items ALTER COLUMN order_item_id INT NOT NULL;
ALTER TABLE orders ALTER COLUMN order_id VARCHAR(50) NOT NULL;
ALTER TABLE customers ALTER COLUMN customer_id VARCHAR(50) NOT NULL;
ALTER TABLE geolocation ALTER COLUMN geo_id INT NOT NULL;

-- 2. Now add the Composite Primary Key
ALTER TABLE order_items 
ADD CONSTRAINT PK_order_items PRIMARY KEY (order_id, order_item_id);

-- Orders Table
ALTER TABLE orders ALTER COLUMN order_status VARCHAR(20) NOT NULL;
ALTER TABLE orders ALTER COLUMN order_purchase_timestamp DATETIME NOT NULL;

-- Customers Table
ALTER TABLE customers ALTER COLUMN customer_unique_id VARCHAR(50) NOT NULL;

-- Order Items Table (Crucial for Revenue math)
ALTER TABLE order_items ALTER COLUMN product_id VARCHAR(50) NOT NULL;
ALTER TABLE order_items ALTER COLUMN seller_id VARCHAR(50) NOT NULL;
ALTER TABLE order_items ALTER COLUMN price DECIMAL(10, 2) NOT NULL;

--- 5. Payments Table ---
CREATE TABLE order_payments (
    order_id VARCHAR(50) NOT NULL,              -- Links to orders
    payment_sequential INT NOT NULL,           -- Sequence (1, 2, 3...)
    payment_type VARCHAR(20) NOT NULL,         -- credit_card, boleto, etc.
    payment_installments INT NOT NULL,         -- Number of installments
    payment_value DECIMAL(10, 2) NOT NULL,     -- The actual money paid
    
    -- Composite Primary Key: Combination of order and sequence
    CONSTRAINT PK_order_payments PRIMARY KEY (order_id, payment_sequential)
);


--- 6. Reviews Data ---
CREATE TABLE order_reviews (
    review_id VARCHAR(50) PRIMARY KEY,          -- Unique ID for the review
    order_id VARCHAR(50) NOT NULL,               -- Links to the order
    review_score INT NOT NULL,                  -- 1 to 5 stars
    review_comment_title VARCHAR(255),          -- Can be NULL (optional)
    review_comment_message VARCHAR(MAX),        -- Can be NULL (optional)
    review_creation_date DATETIME NOT NULL,
    review_answer_timestamp DATETIME            -- When the seller replied
);

---7. Products ---
CREATE TABLE products (
    product_id VARCHAR(50) PRIMARY KEY,          -- Must be NOT NULL (Automatic)
    product_category_name VARCHAR(100),          -- Keep Nullable (some products are 'uncategorized')
    product_name_length INT,
    product_description_length INT,
    product_photos_qty INT,
    product_weight_g INT,                        -- Keep Nullable (don't break the import if missing)
    product_length_cm INT,
    product_height_cm INT,
    product_width_cm INT
);

--- 8. sellers data ---
CREATE TABLE sellers (
    seller_id VARCHAR(50) PRIMARY KEY,          -- The unique seller code
    seller_zip_code_prefix INT NOT NULL,        -- Links to geolocation
    seller_city VARCHAR(100),                   -- City (e.g., campinas)
    seller_state VARCHAR(5)                     -- State (e.g., SP)
);

--- 9. translation ---
CREATE TABLE product_category_name_translation (
    product_category_name VARCHAR(100) PRIMARY KEY, -- The Portuguese name
    product_category_name_english VARCHAR(100) NOT NULL -- The English translation
);