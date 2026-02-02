"""
Veritabanı Modülleri - SQLite
Teklif Asistanı için tüm veritabanı işlemleri
"""

import sqlite3
from datetime import datetime, timedelta
import json
import os

DATABASE_PATH = "database/teklif_sistemi.db"

def get_db():
    """Veritabanı bağlantısı döner"""
    os.makedirs("database", exist_ok=True)
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    """Veritabanı tablolarını oluşturur"""
    conn = get_db()
    cursor = conn.cursor()
    
    # Markalar tablosu
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS brands (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            purchase_discount REAL DEFAULT 0,
            profit_margin REAL DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    # Ürünler tablosu
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            brand_id INTEGER,
            product_code TEXT,
            name TEXT NOT NULL,
            size TEXT,
            unit TEXT DEFAULT 'Adet',
            list_price REAL DEFAULT 0,
            purchase_price REAL DEFAULT 0,
            sale_price REAL DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (brand_id) REFERENCES brands(id)
        )
    """)
    
    # Teklifler tablosu
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS quotes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            quote_number TEXT NOT NULL UNIQUE,
            customer_name TEXT,
            customer_email TEXT,
            customer_phone TEXT,
            customer_whatsapp TEXT,
            items_json TEXT,
            unpriced_items_json TEXT,
            subtotal REAL DEFAULT 0,
            vat_rate REAL DEFAULT 20,
            vat_amount REAL DEFAULT 0,
            total REAL DEFAULT 0,
            status TEXT DEFAULT 'pending',
            pdf_path TEXT,
            notes TEXT,
            admin_notes TEXT,
            approved_by TEXT,
            approved_at TIMESTAMP,
            sent_at TIMESTAMP,
            sent_via TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            expires_at TIMESTAMP
        )
    """)
    
    # Ayarlar tablosu
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS settings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            key TEXT NOT NULL UNIQUE,
            value TEXT,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    # E-posta ayarları tablosu
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS email_settings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            smtp_host TEXT DEFAULT 'smtp.gmail.com',
            smtp_port INTEGER DEFAULT 587,
            username TEXT,
            password TEXT,
            from_email TEXT,
            from_name TEXT DEFAULT 'Sahin Yatirim',
            admin_email TEXT,
            is_active INTEGER DEFAULT 0,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    # Varsayılan ayarları ekle
    default_settings = [
        ('company_name', 'Sahin Yatirim'),
        ('company_address', 'Sancak, Trabzon Cd. No:211 D:36, 61220 Yomra/Trabzon'),
        ('company_phone', '+90 552 214 4888'),
        ('company_email', 'info@sahinyatirim.com'),
        ('vat_rate', '20'),
        ('default_profit_margin', '15'),
        ('quote_validity_days', '15'),
        ('auto_delete_days', '45'),
    ]
    
    for key, value in default_settings:
        cursor.execute("INSERT OR IGNORE INTO settings (key, value) VALUES (?, ?)", (key, value))
    
    conn.commit()
    conn.close()
    print("Veritabani hazir!")

# ==================== MARKA İŞLEMLERİ ====================

def get_brands():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM brands ORDER BY name")
    brands = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return brands

def get_brand(brand_id: int):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM brands WHERE id = ?", (brand_id,))
    brand = cursor.fetchone()
    conn.close()
    return dict(brand) if brand else None

def create_brand(name: str, purchase_discount: float = 0, profit_margin: float = 0):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO brands (name, purchase_discount, profit_margin)
        VALUES (?, ?, ?)
    """, (name, purchase_discount, profit_margin))
    brand_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return brand_id

def update_brand(brand_id: int, name: str = None, purchase_discount: float = None, profit_margin: float = None):
    conn = get_db()
    cursor = conn.cursor()
    updates = []
    params = []
    if name is not None:
        updates.append("name = ?")
        params.append(name)
    if purchase_discount is not None:
        updates.append("purchase_discount = ?")
        params.append(purchase_discount)
    if profit_margin is not None:
        updates.append("profit_margin = ?")
        params.append(profit_margin)
    updates.append("updated_at = CURRENT_TIMESTAMP")
    params.append(brand_id)
    cursor.execute(f"UPDATE brands SET {', '.join(updates)} WHERE id = ?", params)
    conn.commit()
    conn.close()

def delete_brand(brand_id: int):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM products WHERE brand_id = ?", (brand_id,))
    cursor.execute("DELETE FROM brands WHERE id = ?", (brand_id,))
    conn.commit()
    conn.close()

# ==================== ÜRÜN İŞLEMLERİ ====================

def get_products(brand_id: int = None):
    conn = get_db()
    cursor = conn.cursor()
    if brand_id:
        cursor.execute("""
            SELECT p.*, b.name as brand_name 
            FROM products p 
            LEFT JOIN brands b ON p.brand_id = b.id 
            WHERE p.brand_id = ?
            ORDER BY p.name
        """, (brand_id,))
    else:
        cursor.execute("""
            SELECT p.*, b.name as brand_name 
            FROM products p 
            LEFT JOIN brands b ON p.brand_id = b.id 
            ORDER BY b.name, p.name
        """)
    products = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return products

def search_products(query: str):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT p.*, b.name as brand_name 
        FROM products p 
        LEFT JOIN brands b ON p.brand_id = b.id 
        WHERE p.name LIKE ? OR p.product_code LIKE ? OR b.name LIKE ?
        ORDER BY b.name, p.name
    """, (f"%{query}%", f"%{query}%", f"%{query}%"))
    products = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return products

def create_product(brand_id: int, name: str, product_code: str = None, size: str = None, 
                   unit: str = "Adet", list_price: float = 0):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT purchase_discount, profit_margin FROM brands WHERE id = ?", (brand_id,))
    brand = cursor.fetchone()
    purchase_price = list_price * (1 - (brand['purchase_discount'] / 100)) if brand else list_price
    sale_price = purchase_price * (1 + (brand['profit_margin'] / 100)) if brand else list_price
    cursor.execute("""
        INSERT INTO products (brand_id, product_code, name, size, unit, list_price, purchase_price, sale_price)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (brand_id, product_code, name, size, unit, list_price, purchase_price, sale_price))
    product_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return product_id

def recalculate_prices(brand_id: int):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT purchase_discount, profit_margin FROM brands WHERE id = ?", (brand_id,))
    brand = cursor.fetchone()
    if brand:
        cursor.execute("SELECT id, list_price FROM products WHERE brand_id = ?", (brand_id,))
        products = cursor.fetchall()
        for product in products:
            purchase_price = product['list_price'] * (1 - (brand['purchase_discount'] / 100))
            sale_price = purchase_price * (1 + (brand['profit_margin'] / 100))
            cursor.execute("""
                UPDATE products 
                SET purchase_price = ?, sale_price = ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (purchase_price, sale_price, product['id']))
    conn.commit()
    conn.close()

# ==================== TEKLİF İŞLEMLERİ ====================

def generate_quote_number():
    conn = get_db()
    cursor = conn.cursor()
    year = datetime.now().year
    cursor.execute("SELECT COUNT(*) FROM quotes WHERE quote_number LIKE ?", (f"TEK-{year}-%",))
    count = cursor.fetchone()[0] + 1
    conn.close()
    return f"TEK-{year}-{count:04d}"

def create_quote(customer_name: str, customer_email: str, customer_phone: str, 
                 customer_whatsapp: str, items: list, unpriced_items: list,
                 subtotal: float, vat_rate: float, vat_amount: float, total: float,
                 notes: str = None):
    conn = get_db()
    cursor = conn.cursor()
    quote_number = generate_quote_number()
    expires_at = datetime.now() + timedelta(days=45)
    cursor.execute("""
        INSERT INTO quotes (
            quote_number, customer_name, customer_email, customer_phone, customer_whatsapp,
            items_json, unpriced_items_json, subtotal, vat_rate, vat_amount, total,
            status, notes, expires_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'pending', ?, ?)
    """, (
        quote_number, customer_name, customer_email, customer_phone, customer_whatsapp,
        json.dumps(items, ensure_ascii=False), json.dumps(unpriced_items, ensure_ascii=False),
        subtotal, vat_rate, vat_amount, total, notes, expires_at
    ))
    quote_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return {"quote_id": quote_id, "quote_number": quote_number}

def get_quotes(status: str = None):
    conn = get_db()
    cursor = conn.cursor()
    if status:
        cursor.execute("SELECT * FROM quotes WHERE status = ? ORDER BY created_at DESC", (status,))
    else:
        cursor.execute("SELECT * FROM quotes ORDER BY created_at DESC")
    quotes = []
    for row in cursor.fetchall():
        quote = dict(row)
        quote['items'] = json.loads(quote['items_json']) if quote['items_json'] else []
        quote['unpriced_items'] = json.loads(quote['unpriced_items_json']) if quote['unpriced_items_json'] else []
        quotes.append(quote)
    conn.close()
    return quotes

def get_quote(quote_id: int):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM quotes WHERE id = ?", (quote_id,))
    row = cursor.fetchone()
    conn.close()
    if row:
        quote = dict(row)
        quote['items'] = json.loads(quote['items_json']) if quote['items_json'] else []
        quote['unpriced_items'] = json.loads(quote['unpriced_items_json']) if quote['unpriced_items_json'] else []
        return quote
    return None

def approve_quote(quote_id: int, admin_notes: str = None, approved_by: str = "admin"):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
        UPDATE quotes 
        SET status = 'approved', approved_by = ?, approved_at = CURRENT_TIMESTAMP, admin_notes = ?
        WHERE id = ?
    """, (approved_by, admin_notes, quote_id))
    conn.commit()
    conn.close()

def reject_quote(quote_id: int, admin_notes: str = None):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("UPDATE quotes SET status = 'rejected', admin_notes = ? WHERE id = ?", (admin_notes, quote_id))
    conn.commit()
    conn.close()

def mark_quote_sent(quote_id: int, sent_via: str = "email"):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("UPDATE quotes SET status = 'sent', sent_at = CURRENT_TIMESTAMP, sent_via = ? WHERE id = ?", (sent_via, quote_id))
    conn.commit()
    conn.close()

def update_quote_pdf(quote_id: int, pdf_path: str):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("UPDATE quotes SET pdf_path = ? WHERE id = ?", (pdf_path, quote_id))
    conn.commit()
    conn.close()

def delete_expired_quotes():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT id, pdf_path FROM quotes WHERE created_at < datetime('now', '-45 days')")
    expired = cursor.fetchall()
    for quote in expired:
        if quote['pdf_path'] and os.path.exists(quote['pdf_path']):
            try:
                os.remove(quote['pdf_path'])
            except:
                pass
        cursor.execute("DELETE FROM quotes WHERE id = ?", (quote['id'],))
    conn.commit()
    conn.close()
    return len(expired)

# ==================== AYARLAR ====================

def get_setting(key: str, default=None):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT value FROM settings WHERE key = ?", (key,))
    row = cursor.fetchone()
    conn.close()
    return row['value'] if row else default

def set_setting(key: str, value: str):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("INSERT OR REPLACE INTO settings (key, value, updated_at) VALUES (?, ?, CURRENT_TIMESTAMP)", (key, value))
    conn.commit()
    conn.close()

def get_all_settings():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT key, value FROM settings")
    settings = {row['key']: row['value'] for row in cursor.fetchall()}
    conn.close()
    return settings

def get_email_settings():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM email_settings ORDER BY id DESC LIMIT 1")
    row = cursor.fetchone()
    conn.close()
    return dict(row) if row else None

def save_email_settings(smtp_host: str, smtp_port: int, username: str, password: str,
                       from_email: str, from_name: str, admin_email: str, is_active: bool):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM email_settings")
    cursor.execute("""
        INSERT INTO email_settings (smtp_host, smtp_port, username, password, from_email, from_name, admin_email, is_active)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (smtp_host, smtp_port, username, password, from_email, from_name, admin_email, 1 if is_active else 0))
    conn.commit()
    conn.close()

# ==================== İSTATİSTİKLER ====================

def get_dashboard_stats():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM brands")
    brand_count = cursor.fetchone()[0]
    cursor.execute("SELECT COUNT(*) FROM products")
    product_count = cursor.fetchone()[0]
    cursor.execute("SELECT COUNT(*) FROM quotes")
    quote_count = cursor.fetchone()[0]
    cursor.execute("SELECT COUNT(*) FROM quotes WHERE status = 'pending'")
    pending_count = cursor.fetchone()[0]
    cursor.execute("SELECT COUNT(*) FROM quotes WHERE status = 'approved'")
    approved_count = cursor.fetchone()[0]
    cursor.execute("SELECT COUNT(*) FROM quotes WHERE status = 'sent'")
    sent_count = cursor.fetchone()[0]
    conn.close()
    return {
        "brands": brand_count,
        "products": product_count,
        "quotes": quote_count,
        "pending": pending_count,
        "approved": approved_count,
        "sent": sent_count
    }

if __name__ == "__main__":
    init_db()
