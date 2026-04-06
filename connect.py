import snowflake.connector
import os
from dotenv import load_dotenv

load_dotenv()  # loads your .env file

def get_connection():
    conn = snowflake.connector.connect(
        account=os.getenv("SNOWFLAKE_ACCOUNT"),
        user=os.getenv("SNOWFLAKE_USER"),
        password=os.getenv("SNOWFLAKE_PASSWORD"),
        database=os.getenv("SNOWFLAKE_DATABASE"),
        warehouse=os.getenv("SNOWFLAKE_WAREHOUSE"),
        role=os.getenv("SNOWFLAKE_ROLE"),
        schema=os.getenv("SNOWFLAKE_SCHEMA")
    )
    return conn

# Test the connection
if __name__ == "__main__":
    try:
        conn = get_connection()
        print("✅ Connected to Snowflake successfully!")
        conn.close()
    except Exception as e:
        print(f"❌ Connection failed: {e}")