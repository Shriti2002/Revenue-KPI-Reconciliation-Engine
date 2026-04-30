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


USE olist_revenue_kpi;




--- 3. geolocation data ---
CREATE TABLE geolocation (
    geo_id INT IDENTITY(1,1) PRIMARY KEY,
    geolocation_zip_code_prefix INT,
    geolocation_lat FLOAT, -- Changed to FLOAT to handle large decimals
    geolocation_lng FLOAT,
    geolocation_city VARCHAR(100),
    geolocation_state VARCHAR(5)
);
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
-- 2. Clear out the reviews so we can start fresh with the clean data
TRUNCATE TABLE order_reviews;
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

---Master query ----
USE olist_revenue_kpi;
GO

CREATE VIEW vw_Master_Sales_Analytics AS
SELECT 
    o.order_id,
    o.customer_id,
    o.order_status,
    o.order_purchase_timestamp,
    oi.product_id,
    oi.seller_id,
    oi.price AS item_price,
    oi.freight_value,
    (oi.price + oi.freight_value) AS total_order_value, -- Total revenue per item
    p.product_category_name AS category_portuguese,
    t.product_category_name_english AS category_english,
    DATEDIFF(day, o.order_purchase_timestamp, o.order_delivered_customer_date) AS delivery_days_actual,
    DATEDIFF(day, o.order_purchase_timestamp, o.order_estimated_delivery_date) AS delivery_days_estimated
FROM orders o
JOIN order_items oi ON o.order_id = oi.order_id
JOIN products p ON oi.product_id = p.product_id
LEFT JOIN product_category_name_translation t ON p.product_category_name = t.product_category_name;
GO


--- Which are the Top 5 most profitable English categories in our marketplace?---
SELECT TOP 5 
    category_english, 
    SUM(total_order_value) AS total_revenue,
    COUNT(order_id) AS total_units_sold
FROM vw_Master_Sales_Analytics
WHERE order_status = 'delivered' -- Only counting successful sales
GROUP BY category_english
ORDER BY total_revenue DESC;


---Question 1: The Payment Gap (Audit)
---The Problem: In a marketplace, "Revenue Drift" happens when the amount billed to the customer (Price + Freight) doesn't match the actual cash collected.
---The Goal: Find the orders that are "Unbalanced."
---The SQL Logic: We need to compare two different worlds: the Order Items world (what we charged) and the Payments world (what we received).---

USE olist_revenue_kpi;

-- Finding the 'Revenue Drift'
SELECT 
    m.order_id,
    m.booked_revenue,
    p.collected_cash,
    (p.collected_cash - m.booked_revenue) AS drift_amount
FROM (
    -- Grouping items by order
    SELECT order_id, SUM(item_price + freight_value) AS booked_revenue 
    FROM vw_Master_Sales_Analytics 
    GROUP BY order_id
) m
JOIN (
    -- Grouping payments by order
    SELECT order_id, SUM(payment_value) AS collected_cash 
    FROM order_payments 
    GROUP BY order_id
) p ON m.order_id = p.order_id
WHERE ABS(p.collected_cash - m.booked_revenue) > 0.05 -- Ignoring rounding pennies
ORDER BY drift_amount DESC;

---2. Installment Risk (Credit Exposure)
---The Goal: Does high-installment debt (buying a blender in 12 parts) lead to more canceled orders?
SELECT 
    category_english,
    AVG(CAST(payment_installments AS FLOAT)) AS avg_installments,
    -- Count of canceled orders / Total orders
    SUM(CASE WHEN order_status = 'canceled' THEN 1 ELSE 0 END) * 100.0 / COUNT(*) AS cancellation_rate
FROM vw_Master_Sales_Analytics m
JOIN order_payments p ON m.order_id = p.order_id
WHERE category_english IS NOT NULL
GROUP BY category_english
HAVING COUNT(*) > 100 -- Only categories with significant volume
ORDER BY avg_installments DESC;

---3. Voucher Impact (Promo Efficiency)
---The Goal: Are vouchers making people buy more (Higher AOV), or are they just subsidizing small, cheap orders?
SELECT 
    CASE WHEN p.payment_type = 'voucher' THEN 'Voucher User' ELSE 'Standard User' END AS user_segment,
    COUNT(DISTINCT m.order_id) AS total_orders,
    AVG(total_order_value) AS avg_order_value_AOV
FROM vw_Master_Sales_Analytics m
JOIN order_payments p ON m.order_id = p.order_id
GROUP BY CASE WHEN p.payment_type = 'voucher' THEN 'Voucher User' ELSE 'Standard User' END;

---4. Revenue Concentration (Pareto/80-20 Rule)
---The Goal: Does a small number of "Super Products" carry the whole business? This proves you understand Portfolio Risk.
WITH ProductSales AS (
    SELECT 
        product_id, 
        SUM(price) AS total_revenue,
        -- Calculate percentage of total revenue for each product
        SUM(SUM(price)) OVER() AS grand_total
    FROM order_items
    GROUP BY product_id
),
RankedSales AS (
    SELECT 
        product_id,
        total_revenue,
        -- Running total percentage
        SUM(total_revenue) OVER(ORDER BY total_revenue DESC) / grand_total AS cumulative_revenue_pct
    FROM ProductSales
)
SELECT 
    (SELECT COUNT(*) FROM RankedSales WHERE cumulative_revenue_pct <= 0.80) AS products_driving_80pct_revenue,
    (SELECT COUNT(*) FROM RankedSales) AS total_unique_products;

---Question 5: Payment Method Velocity (Efficiency)
---The Problem: A business wants to know which payment method converts a "Browsing Customer" into a "Paying Customer" the fastest.
---The Goal: Measure the time between order_purchase_timestamp and order_approved_at.
---The SQL Logic: We will calculate the average approval time in minutes for each payment type.

SELECT 
    p.payment_type,
    AVG(DATEDIFF(MINUTE, o.order_purchase_timestamp, o.order_approved_at)) AS avg_approval_time_minutes,
    COUNT(o.order_id) AS total_transactions
FROM orders o
JOIN order_payments p ON o.order_id = p.order_id
WHERE o.order_approved_at IS NOT NULL
GROUP BY p.payment_type
ORDER BY avg_approval_time_minutes ASC;


---Domain 2: Logistics & Supply Chain (The COO's View)
---Goal: Find where the "Promises" are breaking and how to save shipping costs.

--- Question 6: The Business Problem: Customers forgive high prices, but they hate broken promises. If Olist says "10 days" and takes "15 days," they lose a customer for life.
---The Goal: Identify which states have the worst "Promise Gap."

SELECT 
    c.customer_state,
    COUNT(*) AS total_orders,
    SUM(CASE WHEN o.order_delivered_customer_date > o.order_estimated_delivery_date THEN 1 ELSE 0 END) AS late_orders,
    ROUND(SUM(CASE WHEN o.order_delivered_customer_date > o.order_estimated_delivery_date THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 2) AS late_rate_pct
FROM orders o
JOIN customers c ON o.customer_id = c.customer_id
WHERE o.order_status = 'delivered' 
  AND o.order_delivered_customer_date IS NOT NULL
GROUP BY c.customer_state
ORDER BY late_rate_pct DESC;

---Question 7 : Carrier Efficiency (The Hand-off Audit)
---The Business Problem: If a delivery is late, who do we fire? The Seller (who didn't pack it) or the Carrier (who didn't drive it)?
---The Goal: Split the "Time to Delivery" into two clear buckets.

SELECT 
    -- Time from Payment to giving it to the Mailman
    AVG(DATEDIFF(HOUR, order_approved_at, order_delivered_carrier_date)) / 24.0 AS avg_days_seller_handling, 
    -- Time the Mailman spent on the road
    AVG(DATEDIFF(HOUR, order_delivered_carrier_date, order_delivered_customer_date)) / 24.0 AS avg_days_transit_time
FROM orders
WHERE order_status = 'delivered'
  AND order_delivered_carrier_date IS NOT NULL
  AND order_delivered_customer_date IS NOT NULL;

--- Question 8 : Geographic Bottlenecks (The "Black Holes")
---The Business Problem: National averages hide local disasters. We need to find the specific cities where packages go to "die."
---The Goal: Find cities with high volume (>50 orders) that have the worst delivery times.

SELECT TOP 10
    c.customer_city,
    c.customer_state,
    COUNT(*) AS order_volume,
    AVG(DATEDIFF(DAY, o.order_purchase_timestamp, o.order_delivered_customer_date)) AS avg_delivery_days
FROM orders o
JOIN customers c ON o.customer_id = c.customer_id
WHERE o.order_status = 'delivered'
  AND o.order_delivered_customer_date IS NOT NULL
GROUP BY c.customer_city, c.customer_state
HAVING COUNT(*) > 50 
ORDER BY avg_delivery_days DESC;


--- Question 9 :Shipping-to-Price Ratio (Revenue Killers)
---The Business Problem: If a product costs $10 but shipping costs $15, the business model is broken for that item.
---The Goal: Identify categories where freight costs are eating the customer's budget.

SELECT 
    category_english,
    AVG(item_price) AS avg_item_price,
    AVG(freight_value) AS avg_freight,
    (AVG(freight_value) / AVG(item_price)) * 100 AS freight_ratio_pct
FROM vw_Master_Sales_Analytics
GROUP BY category_english
HAVING COUNT(*) > 100
ORDER BY freight_ratio_pct DESC;


--- Question 10 : Delivery Success vs. Distance
---The Business Problem: Does distance actually cause delays, or is it just bad infrastructure in specific seller hubs?
---The Goal: Compare Seller State vs. Customer State delivery times.

SELECT 
    s.seller_state,
    c.customer_state,
    AVG(DATEDIFF(DAY, o.order_purchase_timestamp, o.order_delivered_customer_date)) AS avg_delivery_days,
    COUNT(*) AS transaction_volume
FROM orders o
JOIN customers c ON o.customer_id = c.customer_id
JOIN order_items oi ON o.order_id = oi.order_id
JOIN sellers s ON oi.seller_id = s.seller_id
WHERE o.order_status = 'delivered'
GROUP BY s.seller_state, c.customer_state
HAVING COUNT(*) > 500 -- Looking for major shipping lanes
ORDER BY avg_delivery_days DESC;

---  Domain 3: Customer Behavior & Marketing (The CMO's View)
--- Goal: Identify the "Whales" and stop the "Churn."

--- Question 11 : RFM Segmentation (The "Golden" Metric)
---The Problem: We treat all customers the same, but they aren't. A "Champion" who spends $1000 every month needs a different strategy than a "Hibernating" customer who hasn't bought anything in a year.
---The Goal: Score customers from 1-5 based on Recency (how long ago), Frequency (how many times), and Monetary (how much money)

WITH Customer_Stats AS (
    SELECT 
        customer_unique_id,
        DATEDIFF(DAY, MAX(order_purchase_timestamp), '2018-09-03') AS recency, -- Using max date in dataset
        COUNT(order_id) AS frequency,
        SUM(total_order_value) AS monetary
    FROM vw_Master_Sales_Analytics m
    JOIN customers c ON m.customer_id = c.customer_id
    GROUP BY customer_unique_id
)
SELECT 
    customer_unique_id,
    recency, frequency, monetary,
    NTILE(5) OVER(ORDER BY recency DESC) AS R_Score, -- 5 is most recent
    NTILE(5) OVER(ORDER BY frequency ASC) AS F_Score, -- 5 is most frequent
    NTILE(5) OVER(ORDER BY monetary ASC) AS M_Score   -- 5 is biggest spender
FROM Customer_Stats
ORDER BY M_Score DESC, R_Score DESC;

--- Question 12 : Repeat Purchase Rate (The "Stickiness" Audit)
---The Problem: If 100% of your customers only buy once, your business is a "leaky bucket."
----The Goal: Calculate the percentage of customers who have placed more than one order.

SELECT 
    SUM(CASE WHEN order_count > 1 THEN 1 ELSE 0 END) * 100.0 / COUNT(*) AS repeat_purchase_rate_pct
FROM (
    SELECT customer_unique_id, COUNT(order_id) AS order_count
    FROM orders o
    JOIN customers c ON o.customer_id = c.customer_id
    GROUP BY customer_unique_id
) AS customer_orders;


--- Question 13 : Review Sentiment vs. Speed (The "Mood" Correlator)
--- The Problem: Does a 1-star review mean the product was bad, or was the customer just angry it arrived 2 days late?
--- The Goal: Correlate review scores with the "Delivery Gap" (Actual vs. Estimated).

SELECT 
    review_score,
    AVG(DATEDIFF(DAY, order_estimated_delivery_date, order_delivered_customer_date)) AS avg_days_past_estimate
FROM order_reviews r
JOIN orders o ON r.order_id = o.order_id
WHERE o.order_delivered_customer_date IS NOT NULL
GROUP BY review_score
ORDER BY review_score DESC;

--- Question 14 : The "Silent" Churn (The Growth Killer)
---The Problem: When a first-time customer gets a 1-star experience and leaves, we don't just lose $50; we lose the $500 they would have spent over the next year.
--- The Goal: Find customers whose only experience was a 1-star review and never returned.

SELECT 
    COUNT(DISTINCT c.customer_unique_id) AS victims_of_silent_churn,
    AVG(m.total_order_value) AS lost_potential_avg_value
FROM order_reviews r
JOIN orders o ON r.order_id = o.order_id
JOIN customers c ON o.customer_id = c.customer_id
JOIN vw_Master_Sales_Analytics m ON o.order_id = m.order_id
WHERE r.review_score = 1
AND c.customer_unique_id NOT IN (
    -- Customers who bought again later
    SELECT customer_unique_id 
    FROM orders o2 
    JOIN customers c2 ON o2.customer_id = c2.customer_id
    WHERE o2.order_purchase_timestamp > o.order_purchase_timestamp
);


--- Question 15 : Customer Density Map (Market Saturation)
--- The Problem: We sell a lot in São Paulo, but are there other cities where our top categories are starting to explode?
--- The Goal: Rank cities by their "Revenue per Customer" for the top category (Health & Beauty).

SELECT 
    customer_city,
    COUNT(DISTINCT customer_unique_id) AS total_customers,
    SUM(total_order_value) AS total_revenue,
    SUM(total_order_value) / COUNT(DISTINCT customer_unique_id) AS revenue_per_customer
FROM vw_Master_Sales_Analytics m
JOIN customers c ON m.customer_id = c.customer_id
WHERE category_english = 'health_beauty'
GROUP BY customer_city
HAVING COUNT(DISTINCT customer_unique_id) > 20
ORDER BY revenue_per_customer DESC;

-- Domain 4: Product & Seller Performance (The Category Manager's View)
-- Goal: Clean the marketplace of bad actors and promote winners.

-- Question 16 : Category Cannibalization
-- The Problem: Did customers shift to English-named categories and abandon others?
-- The Goal: Compare month-over-month revenue growth per category.
SELECT 
    t.product_category_name_english,
    FORMAT(o.order_purchase_timestamp, 'yyyy-MM') AS month_yr,
    SUM(oi.price) AS monthly_revenue,
    LAG(SUM(oi.price)) OVER(PARTITION BY t.product_category_name_english ORDER BY FORMAT(o.order_purchase_timestamp, 'yyyy-MM')) AS prev_month_rev
FROM order_items oi
JOIN orders o ON oi.order_id = o.order_id
JOIN products p ON oi.product_id = p.product_id
JOIN product_category_name_translation t ON p.product_category_name = t.product_category_name
GROUP BY t.product_category_name_english, FORMAT(o.order_purchase_timestamp, 'yyyy-MM');

-- Question 17 : Seller Lead Time vs. Ratings
-- The Problem: Do slow-shipping sellers directly cause lower review scores?
-- The Goal: Correlate shipping delay hours to average seller ratings.
SELECT 
    oi.seller_id,
    AVG(DATEDIFF(HOUR, o.order_approved_at, o.order_delivered_carrier_date)) AS avg_shipping_delay_hours,
    AVG(CAST(r.review_score AS FLOAT)) AS avg_seller_rating
FROM order_items oi
JOIN orders o ON oi.order_id = o.order_id
JOIN order_reviews r ON o.order_id = r.order_id
WHERE o.order_delivered_carrier_date IS NOT NULL
GROUP BY oi.seller_id
HAVING COUNT(oi.order_id) > 10
ORDER BY avg_shipping_delay_hours ASC;

-- Question 18 : Under-Categorized Gems
-- The Problem: Products with NULL categories stay hidden from customer search filters.
-- The Goal: Identify total revenue currently sitting in "Unknown" categories.
SELECT 
    p.product_id,
    SUM(oi.price) AS lost_tagged_revenue
FROM products p
JOIN order_items oi ON p.product_id = oi.product_id
WHERE p.product_category_name IS NULL
GROUP BY p.product_id
ORDER BY lost_tagged_revenue DESC;

-- Question 19 : Market Basket Analysis (Pairing)
-- The Problem: We need to know what to recommend next (Cross-selling).
-- The Goal: Find the top 2 categories most frequently bought in the same order.
SELECT TOP 10
    p1.product_category_name AS category_a,
    p2.product_category_name AS category_b,
    COUNT(*) AS times_bought_together
FROM order_items oi1
JOIN order_items oi2 ON oi1.order_id = oi2.order_id AND oi1.product_id < oi2.product_id
JOIN products p1 ON oi1.product_id = p1.product_id
JOIN products p2 ON oi2.product_id = p2.product_id
GROUP BY p1.product_category_name, p2.product_category_name
ORDER BY times_bought_together DESC;

-- Question 20 : Product Longevity
-- The Problem: Are we relying on "Viral" products that die quickly?
-- The Goal: Find products active across multiple months vs one-hit wonders.
SELECT 
    product_id,
    COUNT(DISTINCT FORMAT(order_purchase_timestamp, 'yyyy-MM')) AS months_active,
    SUM(price) AS total_lifetime_revenue
FROM order_items oi
JOIN orders o ON oi.order_id = o.order_id
GROUP BY product_id
HAVING COUNT(DISTINCT FORMAT(order_purchase_timestamp, 'yyyy-MM')) >= 1
ORDER BY months_active DESC;


-- Domain 5: Advanced & Predictive Analytics (The FAANG Tier)
-- Goal: Use data to predict the future and automate solutions.

-- Question 21 : ETA Prediction Variance
-- The Problem: Averages hide risk. We need to know how "unpredictable" our shipping is.
-- The Goal: Calculate Standard Deviation of delivery errors by state.
SELECT 
    customer_state,
    STDEV(DATEDIFF(DAY, order_estimated_delivery_date, order_delivered_customer_date)) AS prediction_error_variance,
    AVG(DATEDIFF(DAY, order_estimated_delivery_date, order_delivered_customer_date)) AS avg_bias
FROM orders o
JOIN customers c ON o.customer_id = c.customer_id
WHERE order_delivered_customer_date IS NOT NULL
GROUP BY customer_state;

-- Question 22 : Price Elasticity Proxy
-- The Goal: Determine if price volatility affects sales volume.
SELECT 
    product_id,
    AVG(price) AS avg_price,
    STDEV(price) AS price_volatility,
    COUNT(order_id) AS sales_volume
FROM order_items
GROUP BY product_id
HAVING COUNT(order_id) > 20 AND STDEV(price) > 0
ORDER BY price_volatility DESC;

-- Question 23 : The "Return" Predictor (Text Analysis)
-- The Goal: Use Portuguese keywords in reviews to flag quality issues.
SELECT 
    category_english,
    COUNT(*) AS negative_flag_count
FROM vw_Master_Sales_Analytics m
JOIN order_reviews r ON m.order_id = r.order_id
WHERE r.review_comment_message LIKE '%estornado%' -- Refunded
   OR r.review_comment_message LIKE '%quebrado%'  -- Broken
   OR r.review_comment_message LIKE '%errado%'    -- Wrong
GROUP BY category_english
ORDER BY negative_flag_count DESC;

-- Question 24 : Seller Concentration Risk
-- The Goal: Find if one seller dominates a whole category (80/20 risk).
SELECT 
    category_english,
    COUNT(DISTINCT seller_id) AS seller_count,
    MAX(total_rev) / SUM(total_rev) * 100 AS top_seller_dominance_pct
FROM (
    SELECT category_english, seller_id, SUM(item_price) as total_rev
    FROM vw_Master_Sales_Analytics
    GROUP BY category_english, seller_id
) t
GROUP BY category_english
ORDER BY top_seller_dominance_pct DESC;


-- Domain 6: Data Engineering & Governance (The Data Architect Tier)
-- Goal: Prove you can handle "Big Data" problems.


-- Question 25 : SCD Type 2 (History Tracking)
-- The Problem: We need to know when a seller's physical location changes.
-- The Goal: Identify sellers who have changed their registered state.
SELECT seller_id, COUNT(DISTINCT seller_state) as location_changes
FROM sellers
GROUP BY seller_id
HAVING COUNT(DISTINCT seller_state) > 1;

-- Question 26 : Incremental Load Logic
-- The Concept: Simulate pulling only "New" data based on the last known timestamp.
-- This is how you would optimize a pipeline to not reload the whole DB every day.
DECLARE @LastLoadDate DATETIME = '2018-08-01';
SELECT * FROM orders 
WHERE order_purchase_timestamp > @LastLoadDate;

-- Question 27 : Data Quality Heatmap (Outliers)
-- The Problem: Dirty data (impossible dates) ruins averages.
-- The Goal: Find delivery times that are physically impossible (negative or > 1 year).
SELECT 
    order_id, 
    DATEDIFF(DAY, order_purchase_timestamp, order_delivered_customer_date) AS outlier_days
FROM orders
WHERE DATEDIFF(DAY, order_purchase_timestamp, order_delivered_customer_date) > 365 
OR DATEDIFF(DAY, order_purchase_timestamp, order_delivered_customer_date) < 0;