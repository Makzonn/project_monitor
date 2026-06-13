
import pyodbc
import os
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(__file__), 'prices.accdb')

CONN_STR = (
    r'DRIVER={Microsoft Access Driver (*.mdb, *.accdb)};'
    rf'DBQ={DB_PATH};'
)


def get_connection():
    try:
        conn = pyodbc.connect(
            CONN_STR,
            autocommit=False
        )
        return conn
    except Exception as e:
        print(f"Ошибка подключения к Access: {e}")
        raise


def init_db():
    conn = get_connection()
    cursor = conn.cursor()

    #USERS
    try:
        cursor.execute("""
            CREATE TABLE Users (
                id COUNTER PRIMARY KEY,
                username TEXT(80) NOT NULL,
                user_password TEXT(120) NOT NULL,
                telegram_id TEXT(50)
            )
        """)

        cursor.execute("""
            CREATE UNIQUE INDEX idx_username
            ON Users (username)
        """)

    except pyodbc.Error:
        pass

    #PRODUCTS
    try:
        cursor.execute("""
            CREATE TABLE Products (
                id COUNTER PRIMARY KEY,
                user_id INTEGER NOT NULL,
                url LONGTEXT NOT NULL,
                marketplace TEXT(50),
                last_price DOUBLE,
                created_at DATETIME
            )
        """)
    except pyodbc.Error:
        pass

    #PRICE HISTORY
    try:
        cursor.execute("""
            CREATE TABLE PriceHistory (
                id COUNTER PRIMARY KEY,
                product_id INTEGER NOT NULL,
                price DOUBLE NOT NULL,
                created_at DATETIME
            )
        """)
    except pyodbc.Error:
        pass

    #FOREIGN KEYS
    try:
        cursor.execute("""
            ALTER TABLE Products
            ADD CONSTRAINT fk_products_user
            FOREIGN KEY (user_id)
            REFERENCES Users(id)
        """)
    except:
        pass

    try:
        cursor.execute("""
            ALTER TABLE PriceHistory
            ADD CONSTRAINT fk_pricehistory_product
            FOREIGN KEY (product_id)
            REFERENCES Products(id)
        """)
    except:
        pass

    conn.commit()
    conn.close()

# USERS

def create_user(username, password):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        "INSERT INTO Users (username, user_password) VALUES (?, ?)",
        (username, password)
    )

    conn.commit()

    cursor.execute("SELECT @@IDENTITY")
    user_id = cursor.fetchval()

    conn.close()

    return user_id


def get_user_by_credentials(username, password):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        """
        SELECT id, username, user_password, telegram_id
        FROM Users
        WHERE username=? AND user_password=?
        """,
        (username, password)
    )

    row = cursor.fetchone()

    conn.close()

    if row:
        return {
            'id': row[0],
            'username': row[1],
            'password': row[2],
            'telegram_id': row[3]
        }

    return None


def get_user_by_id(user_id):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        "SELECT id, username, telegram_id FROM Users WHERE id=?",
        (user_id,)
    )

    row = cursor.fetchone()

    conn.close()

    if row:
        return {
            'id': row[0],
            'username': row[1],
            'telegram_id': row[2]
        }

    return None


def update_telegram_id(user_id, telegram_id):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        "UPDATE Users SET telegram_id=? WHERE id=?",
        (telegram_id, user_id)
    )

    conn.commit()
    conn.close()


def user_exists(username):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        "SELECT COUNT(*) FROM Users WHERE username=?",
        (username,)
    )

    count = cursor.fetchval()

    conn.close()

    return count > 0

# PRODUCTS

def add_product(user_id, url, marketplace, last_price):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO Products
        (user_id, url, marketplace, last_price, created_at)
        VALUES (?, ?, ?, ?, ?)
    """, (
        user_id,
        url,
        marketplace,
        last_price,
        datetime.now()
    ))

    conn.commit()

    cursor.execute("SELECT @@IDENTITY")
    product_id = cursor.fetchval()

    conn.close()

    return product_id


def get_products_by_user(user_id):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT id, url, last_price
        FROM Products
        WHERE user_id=?
        ORDER BY created_at DESC
    """, (user_id,))

    rows = cursor.fetchall()

    conn.close()

    products = []

    for r in rows:
        products.append({
            'id': r[0],
            'url': r[1],
            'last_price': r[2]
        })

    return products


def get_product(product_id):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT id, user_id, url, last_price
        FROM Products
        WHERE id=?
    """, (product_id,))

    row = cursor.fetchone()

    conn.close()

    if row:
        return {
            'id': row[0],
            'user_id': row[1],
            'url': row[2],
            'last_price': row[3]
        }

    return None


def delete_product(product_id, user_id):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        "DELETE FROM PriceHistory WHERE product_id=?",
        (product_id,)
    )

    cursor.execute(
        "DELETE FROM Products WHERE id=? AND user_id=?",
        (product_id, user_id)
    )

    conn.commit()
    conn.close()


def update_product_price(product_id, new_price):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        "UPDATE Products SET last_price=? WHERE id=?",
        (new_price, product_id)
    )

    conn.commit()
    conn.close()


def get_all_products():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT id, user_id, url, last_price
        FROM Products
    """)

    rows = cursor.fetchall()

    conn.close()

    products = []

    for r in rows:
        products.append({
            'id': r[0],
            'user_id': r[1],
            'url': r[2],
            'last_price': r[3]
        })

    return products

# PRICE HISTORY

def add_price_history(product_id, price):
    conn = get_connection()

    try:
        cursor = conn.cursor()

        cursor.execute("""
            INSERT INTO PriceHistory
            (product_id, price, created_at)
            VALUES (?, ?, ?)
        """, (
            int(product_id),
            float(price),
            datetime.now()
        ))

        conn.commit()

        print(
            f"История цены сохранена: "
            f"product_id={product_id}, "
            f"price={price}"
        )

    except Exception as e:
        print(f"Ошибка записи PriceHistory: {e}")
        conn.rollback()
        raise

    finally:
        conn.close()


def get_price_history(product_id, days=30):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT price, created_at
        FROM PriceHistory
        WHERE product_id=?
        ORDER BY created_at ASC
    """, (product_id,))

    rows = cursor.fetchall()

    conn.close()

    history = []

    for r in rows:
        history.append({
            'price': r[0],
            'timestamp': r[1]
        })

    return history


def get_last_price_history(product_id):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT TOP 1 price
        FROM PriceHistory
        WHERE product_id=?
        ORDER BY created_at DESC
    """, (product_id,))

    row = cursor.fetchone()

    conn.close()

    if row:
        return row[0]

    return None


def get_user_telegram_id(user_id):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        "SELECT telegram_id FROM Users WHERE id=?",
        (user_id,)
    )

    row = cursor.fetchone()

    conn.close()

    if row:
        return row[0]

    return None

