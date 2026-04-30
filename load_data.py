import pandas as pd
from sqlalchemy import create_engine
import urllib
import os

# 1. THE CONNECTION
params = urllib.parse.quote_plus(
    r'DRIVER={ODBC Driver 18 for SQL Server};'
    r'SERVER=DESKTOP-DJDVPFU;'
    r'DATABASE=olist_revenue_kpi;'
    r'Trusted_Connection=yes;'
    r'Encrypt=yes;'
    r'TrustServerCertificate=yes;' 
)
engine = create_engine(f"mssql+pyodbc:///?odbc_connect={params}")

# 2. File-to-Table Mapping
data_dir = "data"
files_to_load = {
    'olist_orders_dataset.csv': 'orders',
    'olist_customers_dataset.csv': 'customers',
    'olist_geolocation_dataset.csv': 'geolocation',
    'olist_order_items_dataset.csv': 'order_items',
    'olist_order_payments_dataset.csv': 'order_payments',
    'olist_order_reviews_dataset.csv': 'order_reviews',
    'olist_products_dataset.csv': 'products',
    'olist_sellers_dataset.csv': 'sellers',
    'product_category_name_translation.csv': 'product_category_name_translation'
}

# 3. Execution Loop
for file_name, table_name in files_to_load.items():
    path = os.path.join(data_dir, file_name)
    
    if os.path.exists(path):
        print(f"🚀 Loading {file_name}...")
        df = pd.read_csv(path)
        
        # --- THE MASTER CLEANER ---
        
        # Remove duplicates based on Primary Keys before uploading
        if table_name == 'order_reviews':
            df = df.drop_duplicates(subset=['review_id'])
        elif table_name == 'products':
            df = df.drop_duplicates(subset=['product_id'])
            # Fix typos
            df.columns = [c.replace('product_name_lenght', 'product_name_length')
                           .replace('product_description_lenght', 'product_description_length') 
                           for c in df.columns]
        elif table_name == 'sellers':
            df = df.drop_duplicates(subset=['seller_id'])
        elif table_name == 'product_category_name_translation':
            df = df.drop_duplicates(subset=['product_category_name'])
        elif table_name == 'customers':
            df = df.drop_duplicates(subset=['customer_id'])
        elif table_name == 'orders':
            df = df.drop_duplicates(subset=['order_id'])

        try:
            df.to_sql(table_name, schema='dbo', con=engine, if_exists='append', index=False)
            print(f"✅ Success: {len(df)} rows added to {table_name}.\n")
        except Exception as e:
            print(f"❌ Error in {table_name}: {e}\n")
    else:
        print(f"⚠️ Missing file: {path}")

print("🏆 DATA LOAD COMPLETE.")