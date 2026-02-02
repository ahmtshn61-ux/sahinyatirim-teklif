"""
Teklif Asistanı - Ana Uygulama
Şahin Yatırım B2B Teklif Sistemi
"""

from fastapi import FastAPI, HTTPException, UploadFile, File, Form, Request, BackgroundTasks
from fastapi.responses import HTMLResponse, FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional
import os
import shutil
from datetime import datetime
import json

# Local imports
import database as db
from pdf_parser import PDFParser
from quote_generator import QuoteGenerator
from email_service import EmailService, init_email_service, get_email_service

# Create FastAPI app
app = FastAPI(title="Teklif Asistanı", description="Şahin Yatırım B2B Teklif Sistemi")

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Create directories
os.makedirs("uploads/price_lists", exist_ok=True)
os.makedirs("uploads/customer_pdfs", exist_ok=True)
os.makedirs("uploads/quotes", exist_ok=True)
os.makedirs("database", exist_ok=True)

# Initialize database
db.init_db()

# PDF Parser and Quote Generator
pdf_parser = PDFParser()
quote_generator = QuoteGenerator()

# ==================== PYDANTIC MODELS ====================

class BrandCreate(BaseModel):
    name: str
    purchase_discount: float = 0
    profit_margin: float = 0

class BrandUpdate(BaseModel):
    name: Optional[str] = None
    purchase_discount: Optional[float] = None
    profit_margin: Optional[float] = None

class ProductCreate(BaseModel):
    brand_id: int
    name: str
    product_code: Optional[str] = None
    size: Optional[str] = None
    unit: str = "Adet"
    list_price: float = 0

class QuoteItem(BaseModel):
    name: str
    brand: Optional[str] = None
    size: Optional[str] = None
    quantity: int = 1
    unit_price: float = 0
    total_price: float = 0

class UnpricedItem(BaseModel):
    name: str
    brand: Optional[str] = None
    size: Optional[str] = None
    quantity: int = 1

class QuoteCreate(BaseModel):
    customer_name: str
    customer_email: str
    customer_phone: str
    customer_whatsapp: Optional[str] = None
    notes: Optional[str] = None
    items: List[dict]
    unpriced_items: List[dict]
    subtotal: float
    vat_rate: float = 20
    vat_amount: float
    total: float

class QuoteApprove(BaseModel):
    admin_notes: Optional[str] = None
    send_email: bool = True

class EmailSettings(BaseModel):
    smtp_host: str = "smtp.gmail.com"
    smtp_port: int = 587
    username: str
    password: str
    from_email: str
    from_name: str = "Şahin Yatırım"
    admin_email: str
    is_active: bool = True

class SettingsUpdate(BaseModel):
    company_name: Optional[str] = None
    company_address: Optional[str] = None
    company_phone: Optional[str] = None
    company_email: Optional[str] = None
    vat_rate: Optional[str] = None
    default_profit_margin: Optional[str] = None

# ==================== HOMEPAGE ====================

@app.get("/", response_class=HTMLResponse)
async def homepage():
    with open("frontend/index.html", "r", encoding="utf-8") as f:
        return f.read()

@app.get("/admin", response_class=HTMLResponse)
async def admin_page():
    with open("frontend/admin.html", "r", encoding="utf-8") as f:
        return f.read()

# ==================== BRAND ENDPOINTS ====================

@app.get("/api/brands")
async def get_brands():
    return db.get_brands()

@app.get("/api/brands/{brand_id}")
async def get_brand(brand_id: int):
    brand = db.get_brand(brand_id)
    if not brand:
        raise HTTPException(status_code=404, detail="Marka bulunamadı")
    return brand

@app.post("/api/admin/brands")
async def create_brand(brand: BrandCreate):
    try:
        brand_id = db.create_brand(brand.name, brand.purchase_discount, brand.profit_margin)
        return {"brand_id": brand_id, "message": "Marka eklendi"}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.put("/api/admin/brands/{brand_id}")
async def update_brand(brand_id: int, brand: BrandUpdate):
    existing = db.get_brand(brand_id)
    if not existing:
        raise HTTPException(status_code=404, detail="Marka bulunamadı")
    
    db.update_brand(brand_id, brand.name, brand.purchase_discount, brand.profit_margin)
    
    # Recalculate prices if discount or margin changed
    if brand.purchase_discount is not None or brand.profit_margin is not None:
        db.recalculate_prices(brand_id)
    
    return {"message": "Marka güncellendi"}

@app.delete("/api/admin/brands/{brand_id}")
async def delete_brand(brand_id: int):
    existing = db.get_brand(brand_id)
    if not existing:
        raise HTTPException(status_code=404, detail="Marka bulunamadı")
    
    db.delete_brand(brand_id)
    return {"message": "Marka silindi"}

# ==================== PRODUCT ENDPOINTS ====================

@app.get("/api/products")
async def get_products(brand_id: int = None):
    return db.get_products(brand_id)

@app.get("/api/products/search")
async def search_products(q: str):
    return db.search_products(q)

@app.post("/api/admin/products")
async def create_product(product: ProductCreate):
    product_id = db.create_product(
        product.brand_id, product.name, product.product_code,
        product.size, product.unit, product.list_price
    )
    return {"product_id": product_id, "message": "Ürün eklendi"}

@app.post("/api/admin/brands/{brand_id}/upload-pricelist")
async def upload_pricelist(brand_id: int, file: UploadFile = File(...)):
    """Excel veya PDF fiyat listesi yükle"""
    brand = db.get_brand(brand_id)
    if not brand:
        raise HTTPException(status_code=404, detail="Marka bulunamadı")
    
    # Save file
    filename = f"{brand_id}_{datetime.now().strftime('%Y%m%d%H%M%S')}_{file.filename}"
    filepath = f"uploads/price_lists/{filename}"
    
    with open(filepath, "wb") as f:
        shutil.copyfileobj(file.file, f)
    
    # Parse file and add products
    try:
        if file.filename.endswith('.pdf'):
            products = pdf_parser.parse_price_list_pdf(filepath, brand_id)
        else:
            # Excel handling would go here
            products = []
        
        added = 0
        for p in products:
            db.create_product(
                brand_id=brand_id,
                name=p.get('name', ''),
                product_code=p.get('product_code'),
                size=p.get('size'),
                unit=p.get('unit', 'Adet'),
                list_price=p.get('list_price', 0)
            )
            added += 1
        
        return {"message": f"{added} ürün eklendi", "file": filename}
    
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Dosya işlenemedi: {str(e)}")

# ==================== PDF PROCESSING ====================

@app.post("/api/process-pdf")
async def process_customer_pdf(file: UploadFile = File(...)):
    """Müşteri PDF'ini işle ve fiyatları hesapla"""
    
    # Save file
    filename = f"{datetime.now().strftime('%Y%m%d%H%M%S')}_{file.filename}"
    filepath = f"uploads/customer_pdfs/{filename}"
    
    with open(filepath, "wb") as f:
        shutil.copyfileobj(file.file, f)
    
    try:
        # Parse PDF
        extracted_items = pdf_parser.parse_customer_pdf(filepath)
        
        # Match with database and calculate prices
        priced_items = []
        unpriced_items = []
        
        for item in extracted_items:
            # Search for product in database
            search_results = db.search_products(item.get('name', ''))
            
            if search_results:
                # Found a match
                product = search_results[0]
                quantity = item.get('quantity', 1)
                unit_price = product['sale_price']
                total_price = unit_price * quantity
                
                priced_items.append({
                    'name': product['name'],
                    'brand': product.get('brand_name', ''),
                    'size': product.get('size', ''),
                    'quantity': quantity,
                    'unit_price': unit_price,
                    'total_price': total_price
                })
            else:
                # No match found
                unpriced_items.append({
                    'name': item.get('name', ''),
                    'brand': item.get('brand', ''),
                    'size': item.get('size', ''),
                    'quantity': item.get('quantity', 1)
                })
        
        # Calculate totals
        subtotal = sum(item['total_price'] for item in priced_items)
        vat_rate = float(db.get_setting('vat_rate', '20'))
        vat_amount = subtotal * (vat_rate / 100)
        total = subtotal + vat_amount
        
        return {
            'priced_items': priced_items,
            'unpriced_items': unpriced_items,
            'subtotal': subtotal,
            'vat_rate': vat_rate,
            'vat_amount': vat_amount,
            'total': total
        }
    
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"PDF işlenemedi: {str(e)}")

# ==================== QUOTE ENDPOINTS ====================

@app.get("/api/quotes")
async def get_quotes(status: str = None):
    return db.get_quotes(status)

@app.get("/api/quotes/{quote_id}")
async def get_quote(quote_id: int):
    quote = db.get_quote(quote_id)
    if not quote:
        raise HTTPException(status_code=404, detail="Teklif bulunamadı")
    return quote

@app.post("/api/quotes")
async def create_quote(quote: QuoteCreate, background_tasks: BackgroundTasks):
    """Yeni teklif talebi oluştur (ONAY BEKLİYOR durumunda)"""
    result = db.create_quote(
        customer_name=quote.customer_name,
        customer_email=quote.customer_email,
        customer_phone=quote.customer_phone,
        customer_whatsapp=quote.customer_whatsapp,
        items=quote.items,
        unpriced_items=quote.unpriced_items,
        subtotal=quote.subtotal,
        vat_rate=quote.vat_rate,
        vat_amount=quote.vat_amount,
        total=quote.total,
        notes=quote.notes
    )
    
    # Admin'e bildirim gönder (background task)
    email_settings = db.get_email_settings()
    if email_settings and email_settings.get('is_active'):
        background_tasks.add_task(
            send_admin_notification,
            result['quote_number'],
            quote.customer_name,
            quote.customer_email,
            quote.customer_phone,
            quote.total
        )
    
    return {
        "quote_id": result['quote_id'],
        "quote_number": result['quote_number'],
        "message": "Teklif talebiniz alındı. İncelendikten sonra size e-posta ile bildirilecektir."
    }

@app.post("/api/admin/quotes/{quote_id}/approve")
async def approve_quote(quote_id: int, data: QuoteApprove, background_tasks: BackgroundTasks):
    """Teklifi onayla ve müşteriye gönder"""
    quote = db.get_quote(quote_id)
    if not quote:
        raise HTTPException(status_code=404, detail="Teklif bulunamadı")
    
    if quote['status'] != 'pending':
        raise HTTPException(status_code=400, detail="Bu teklif zaten işlenmiş")
    
    # Onayı kaydet
    db.approve_quote(quote_id, data.admin_notes)
    
    # PDF oluştur
    pdf_path = f"uploads/quotes/{quote['quote_number']}.pdf"
    company_info = db.get_all_settings()
    
    quote_generator.generate_pdf(
        quote_number=quote['quote_number'],
        customer_name=quote['customer_name'],
        customer_email=quote['customer_email'],
        customer_phone=quote['customer_phone'],
        items=quote['items'],
        unpriced_items=quote['unpriced_items'],
        subtotal=quote['subtotal'],
        vat_rate=quote['vat_rate'],
        vat_amount=quote['vat_amount'],
        total=quote['total'],
        company_info=company_info,
        output_path=pdf_path
    )
    
    db.update_quote_pdf(quote_id, pdf_path)
    
    # E-posta gönder
    if data.send_email:
        email_settings = db.get_email_settings()
        if email_settings and email_settings.get('is_active'):
            background_tasks.add_task(
                send_quote_email,
                quote_id,
                quote['customer_email'],
                quote['customer_name'],
                quote['quote_number'],
                quote['total'],
                pdf_path
            )
    
    return {
        "message": "Teklif onaylandı",
        "pdf_path": pdf_path,
        "email_sent": data.send_email
    }

@app.post("/api/admin/quotes/{quote_id}/reject")
async def reject_quote(quote_id: int, admin_notes: str = None):
    """Teklifi reddet"""
    quote = db.get_quote(quote_id)
    if not quote:
        raise HTTPException(status_code=404, detail="Teklif bulunamadı")
    
    db.reject_quote(quote_id, admin_notes)
    return {"message": "Teklif reddedildi"}

@app.get("/api/admin/quotes/{quote_id}/pdf")
async def download_quote_pdf(quote_id: int):
    """Teklif PDF'ini indir"""
    quote = db.get_quote(quote_id)
    if not quote:
        raise HTTPException(status_code=404, detail="Teklif bulunamadı")
    
    pdf_path = quote.get('pdf_path')
    if not pdf_path or not os.path.exists(pdf_path):
        # Generate PDF if not exists
        pdf_path = f"uploads/quotes/{quote['quote_number']}.pdf"
        company_info = db.get_all_settings()
        
        quote_generator.generate_pdf(
            quote_number=quote['quote_number'],
            customer_name=quote['customer_name'],
            customer_email=quote['customer_email'],
            customer_phone=quote['customer_phone'],
            items=quote['items'],
            unpriced_items=quote['unpriced_items'],
            subtotal=quote['subtotal'],
            vat_rate=quote['vat_rate'],
            vat_amount=quote['vat_amount'],
            total=quote['total'],
            company_info=company_info,
            output_path=pdf_path
        )
        db.update_quote_pdf(quote_id, pdf_path)
    
    return FileResponse(pdf_path, filename=f"{quote['quote_number']}.pdf")

@app.post("/api/admin/quotes/{quote_id}/send-email")
async def send_quote_email_manual(quote_id: int, background_tasks: BackgroundTasks):
    """Teklifi manuel olarak e-posta ile gönder"""
    quote = db.get_quote(quote_id)
    if not quote:
        raise HTTPException(status_code=404, detail="Teklif bulunamadı")
    
    pdf_path = quote.get('pdf_path')
    if not pdf_path or not os.path.exists(pdf_path):
        raise HTTPException(status_code=400, detail="Önce teklifi onaylayın")
    
    email_settings = db.get_email_settings()
    if not email_settings or not email_settings.get('is_active'):
        raise HTTPException(status_code=400, detail="E-posta ayarları yapılmamış")
    
    background_tasks.add_task(
        send_quote_email,
        quote_id,
        quote['customer_email'],
        quote['customer_name'],
        quote['quote_number'],
        quote['total'],
        pdf_path
    )
    
    return {"message": "E-posta gönderiliyor..."}

# ==================== SETTINGS ENDPOINTS ====================

@app.get("/api/admin/settings")
async def get_settings():
    return db.get_all_settings()

@app.put("/api/admin/settings")
async def update_settings(settings: SettingsUpdate):
    if settings.company_name:
        db.set_setting('company_name', settings.company_name)
    if settings.company_address:
        db.set_setting('company_address', settings.company_address)
    if settings.company_phone:
        db.set_setting('company_phone', settings.company_phone)
    if settings.company_email:
        db.set_setting('company_email', settings.company_email)
    if settings.vat_rate:
        db.set_setting('vat_rate', settings.vat_rate)
    if settings.default_profit_margin:
        db.set_setting('default_profit_margin', settings.default_profit_margin)
    
    return {"message": "Ayarlar güncellendi"}

@app.get("/api/admin/email-settings")
async def get_email_settings():
    settings = db.get_email_settings()
    if settings and settings.get('password'):
        settings['password'] = '********'  # Hide password
    return settings or {}

@app.post("/api/admin/email-settings")
async def save_email_settings(settings: EmailSettings):
    db.save_email_settings(
        smtp_host=settings.smtp_host,
        smtp_port=settings.smtp_port,
        username=settings.username,
        password=settings.password,
        from_email=settings.from_email,
        from_name=settings.from_name,
        admin_email=settings.admin_email,
        is_active=settings.is_active
    )
    return {"message": "E-posta ayarları kaydedildi"}

@app.post("/api/admin/email-settings/test")
async def test_email_settings():
    """E-posta ayarlarını test et"""
    settings = db.get_email_settings()
    if not settings:
        raise HTTPException(status_code=400, detail="E-posta ayarları yapılmamış")
    
    try:
        email_service = EmailService(
            smtp_host=settings['smtp_host'],
            smtp_port=settings['smtp_port'],
            username=settings['username'],
            password=settings['password'],
            from_email=settings['from_email'],
            from_name=settings['from_name']
        )
        
        # Send test email to admin
        result = email_service.send_notification_to_admin(
            admin_email=settings['admin_email'],
            customer_name="Test Müşteri",
            customer_email="test@test.com",
            customer_phone="0532 XXX XX XX",
            quote_number="TEST-001",
            total_amount=1000.00
        )
        
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"E-posta gönderilemedi: {str(e)}")

# ==================== DASHBOARD ====================

@app.get("/api/admin/dashboard")
async def get_dashboard():
    stats = db.get_dashboard_stats()
    return stats

# ==================== CLEANUP ====================

@app.post("/api/admin/cleanup")
async def cleanup_expired_quotes():
    """45 günden eski teklifleri temizle"""
    deleted = db.delete_expired_quotes()
    return {"message": f"{deleted} eski teklif silindi"}

# ==================== HELPER FUNCTIONS ====================

async def send_admin_notification(quote_number, customer_name, customer_email, customer_phone, total):
    """Admin'e yeni teklif bildirimi gönder"""
    settings = db.get_email_settings()
    if not settings or not settings.get('is_active'):
        return
    
    try:
        email_service = EmailService(
            smtp_host=settings['smtp_host'],
            smtp_port=settings['smtp_port'],
            username=settings['username'],
            password=settings['password'],
            from_email=settings['from_email'],
            from_name=settings['from_name']
        )
        
        email_service.send_notification_to_admin(
            admin_email=settings['admin_email'],
            customer_name=customer_name,
            customer_email=customer_email,
            customer_phone=customer_phone,
            quote_number=quote_number,
            total_amount=total
        )
    except Exception as e:
        print(f"Admin bildirim hatası: {e}")

async def send_quote_email(quote_id, customer_email, customer_name, quote_number, total, pdf_path):
    """Müşteriye teklif e-postası gönder"""
    settings = db.get_email_settings()
    if not settings or not settings.get('is_active'):
        return
    
    try:
        email_service = EmailService(
            smtp_host=settings['smtp_host'],
            smtp_port=settings['smtp_port'],
            username=settings['username'],
            password=settings['password'],
            from_email=settings['from_email'],
            from_name=settings['from_name']
        )
        
        result = email_service.send_quote_email(
            to_email=customer_email,
            customer_name=customer_name,
            quote_number=quote_number,
            total_amount=total,
            pdf_path=pdf_path
        )
        
        if result['success']:
            db.mark_quote_sent(quote_id, 'email')
    except Exception as e:
        print(f"E-posta gönderim hatası: {e}")

# Run with: uvicorn main:app --host 0.0.0.0 --port 8000
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
