# db.py
import oracledb

DB_CONFIG = {
    "user": "shopsystem",
    "password": "ShopSystem2025",
    "dsn": "localhost:1522/XEPDB1"
}

def get_connection():
    return oracledb.connect(
        user=DB_CONFIG["user"],
        password=DB_CONFIG["password"],
        dsn=DB_CONFIG["dsn"]
    )