"""
PDF Parser - Fiyat Listesi ve Müşteri PDF'lerini Parse Eder
"""

import pdfplumber
import re
from typing import List, Dict, Optional

class PDFParser:
    """PDF dosyalarını parse eden sınıf"""
    
    def __init__(self):
        self.category_keywords = [
            'PATENT', 'RAKOR', 'DİRSEK', 'BORU', 'VANA', 'MUSLUK',
            'RADYATÖR', 'KOMBİ', 'TESİSAT', 'FİTTİNGS', 'BAĞLANTI'
        ]
    
    def parse_price_list_pdf(self, pdf_path: str, brand_id: int = None) -> List[Dict]:
        """
        Fiyat listesi PDF'ini parse et
        """
        products = []
        current_category = ""
        
        try:
            with pdfplumber.open(pdf_path) as pdf:
                for page in pdf.pages:
                    text = page.extract_text()
                    if not text:
                        continue
                    
                    lines = text.split('\n')
                    
                    for line in lines:
                        line = line.strip()
                        if not line:
                            continue
                        
                        # Kategori tespiti
                        if self._is_category_line(line):
                            current_category = self._clean_category_name(line)
                            continue
                        
                        # Ürün satırı tespiti
                        product = self._parse_product_line(line, current_category)
                        if product:
                            products.append(product)
                    
                    # Tablo varsa tabloyu da parse et
                    tables = page.extract_tables()
                    for table in tables:
                        table_products = self._parse_table(table, current_category)
                        products.extend(table_products)
        
        except Exception as e:
            print(f"PDF parse hatası: {e}")
        
        return products
    
    def parse_customer_pdf(self, pdf_path: str) -> List[Dict]:
        """
        Müşteri tarafından gönderilen PDF'i parse et
        Ürün listesini çıkar
        """
        items = []
        
        try:
            with pdfplumber.open(pdf_path) as pdf:
                for page in pdf.pages:
                    text = page.extract_text()
                    if not text:
                        continue
                    
                    lines = text.split('\n')
                    
                    for line in lines:
                        line = line.strip()
                        if not line or len(line) < 3:
                            continue
                        
                        # Ürün bilgisi çıkar
                        item = self._extract_item_from_line(line)
                        if item:
                            items.append(item)
                    
                    # Tablo varsa
                    tables = page.extract_tables()
                    for table in tables:
                        for row in table:
                            if row and len(row) > 0:
                                # İlk sütun genellikle ürün adı
                                name = str(row[0]).strip() if row[0] else ""
                                if name and len(name) > 2:
                                    quantity = 1
                                    # Miktar sütunu varsa
                                    for cell in row[1:]:
                                        if cell:
                                            try:
                                                qty = int(float(str(cell).replace(',', '.')))
                                                if 0 < qty < 10000:
                                                    quantity = qty
                                                    break
                                            except:
                                                pass
                                    
                                    items.append({
                                        'name': name,
                                        'quantity': quantity
                                    })
        
        except Exception as e:
            print(f"Müşteri PDF parse hatası: {e}")
        
        # Duplicate kaldır
        seen = set()
        unique_items = []
        for item in items:
            key = item['name'].lower()
            if key not in seen:
                seen.add(key)
                unique_items.append(item)
        
        return unique_items
    
    def _is_category_line(self, line: str) -> bool:
        """Satırın kategori olup olmadığını kontrol et"""
        line_upper = line.upper()
        
        # Çok kısa satırlar kategori değil
        if len(line) < 3:
            return False
        
        # Fiyat içeriyorsa kategori değil
        if re.search(r'\d+[.,]\d{2}', line):
            return False
        
        # Kategori anahtar kelimesi içeriyor mu
        for keyword in self.category_keywords:
            if keyword in line_upper:
                # Ve tamamen büyük harf mi
                if line.upper() == line:
                    return True
        
        return False
    
    def _clean_category_name(self, line: str) -> str:
        """Kategori adını temizle"""
        # Sayıları ve özel karakterleri kaldır
        cleaned = re.sub(r'[0-9]', '', line)
        cleaned = re.sub(r'[^\w\s]', '', cleaned)
        return cleaned.strip()
    
    def _parse_product_line(self, line: str, category: str) -> Optional[Dict]:
        """Ürün satırını parse et"""
        
        # Fiyat pattern'i
        price_match = re.search(r'(\d+[.,]\d{2})\s*(?:TL|₺)?$', line)
        if not price_match:
            return None
        
        price_str = price_match.group(1).replace(',', '.')
        try:
            price = float(price_str)
        except:
            return None
        
        # Fiyatı çıkar
        name_part = line[:price_match.start()].strip()
        
        # Ürün kodu ve isim ayır
        product_code = None
        name = name_part
        size = None
        
        # Ürün kodu pattern'i (örn: BGZ-001, FRT-123)
        code_match = re.match(r'^([A-Z]{2,5}[-]?\d{2,5})\s+(.+)$', name_part)
        if code_match:
            product_code = code_match.group(1)
            name = code_match.group(2).strip()
        
        # Ölçü çıkar (örn: 1/2", 3/4", 20mm)
        size_match = re.search(r'(\d+/\d+"|[\d,]+\s*mm|\d+"|\d+\s*pn)', name, re.IGNORECASE)
        if size_match:
            size = size_match.group(1).strip()
        
        if len(name) < 2:
            return None
        
        return {
            'product_code': product_code,
            'name': name,
            'size': size,
            'category': category,
            'list_price': price,
            'unit': 'Adet'
        }
    
    def _parse_table(self, table: List, category: str) -> List[Dict]:
        """Tablo verilerini parse et"""
        products = []
        
        if not table or len(table) < 2:
            return products
        
        # Header row bul
        header_row = table[0] if table[0] else []
        header_lower = [str(h).lower() if h else '' for h in header_row]
        
        # Sütun indexlerini bul
        name_idx = -1
        price_idx = -1
        code_idx = -1
        size_idx = -1
        
        for i, h in enumerate(header_lower):
            if any(k in h for k in ['ürün', 'ad', 'açıklama', 'malzeme', 'product', 'name']):
                name_idx = i
            elif any(k in h for k in ['fiyat', 'price', 'tutar', 'tl']):
                price_idx = i
            elif any(k in h for k in ['kod', 'code', 'no']):
                code_idx = i
            elif any(k in h for k in ['ölçü', 'çap', 'size', 'boyut', 'mm']):
                size_idx = i
        
        # Eğer header bulunamadıysa, varsayılan kullan
        if name_idx == -1:
            name_idx = 0
        if price_idx == -1:
            price_idx = len(header_row) - 1 if header_row else 1
        
        # Data rows
        for row in table[1:]:
            if not row:
                continue
            
            try:
                name = str(row[name_idx]).strip() if name_idx < len(row) and row[name_idx] else ''
                
                if not name or len(name) < 2:
                    continue
                
                price = 0
                if price_idx < len(row) and row[price_idx]:
                    price_str = str(row[price_idx]).replace(',', '.').replace('TL', '').replace('₺', '').strip()
                    try:
                        price = float(re.sub(r'[^\d.]', '', price_str))
                    except:
                        pass
                
                product_code = None
                if code_idx >= 0 and code_idx < len(row) and row[code_idx]:
                    product_code = str(row[code_idx]).strip()
                
                size = None
                if size_idx >= 0 and size_idx < len(row) and row[size_idx]:
                    size = str(row[size_idx]).strip()
                
                if price > 0:
                    products.append({
                        'product_code': product_code,
                        'name': name,
                        'size': size,
                        'category': category,
                        'list_price': price,
                        'unit': 'Adet'
                    })
            
            except Exception as e:
                continue
        
        return products
    
    def _extract_item_from_line(self, line: str) -> Optional[Dict]:
        """Satırdan ürün bilgisi çıkar"""
        
        # Çok kısa satırları atla
        if len(line) < 5:
            return None
        
        # Header satırlarını atla
        skip_words = ['tarih', 'sayfa', 'telefon', 'fax', 'adres', 'email', 
                      'toplam', 'ara', 'kdv', 'genel', 'not:', 'iban']
        if any(w in line.lower() for w in skip_words):
            return None
        
        # Miktar bul
        quantity = 1
        qty_match = re.search(r'(\d+)\s*(adet|ad|pcs|piece)', line, re.IGNORECASE)
        if qty_match:
            quantity = int(qty_match.group(1))
        else:
            # Satır sonunda veya başında sayı varsa miktar olabilir
            qty_match2 = re.search(r'^(\d+)\s+', line)
            if qty_match2:
                potential_qty = int(qty_match2.group(1))
                if 1 <= potential_qty <= 9999:
                    quantity = potential_qty
                    line = line[qty_match2.end():]
        
        # İsmi temizle
        name = line.strip()
        
        # Fiyat bilgisini kaldır
        name = re.sub(r'\d+[.,]\d{2}\s*(TL|₺)?', '', name)
        
        # Miktar bilgisini kaldır
        name = re.sub(r'\d+\s*(adet|ad|pcs|piece)', '', name, flags=re.IGNORECASE)
        
        # Temizle
        name = ' '.join(name.split())
        
        if len(name) < 3:
            return None
        
        return {
            'name': name,
            'quantity': quantity
        }


# Eski fonksiyonlar için uyumluluk
def parse_price_list_pdf(pdf_path: str) -> List[Dict]:
    parser = PDFParser()
    return parser.parse_price_list_pdf(pdf_path)

def parse_customer_pdf(pdf_path: str) -> List[Dict]:
    parser = PDFParser()
    return parser.parse_customer_pdf(pdf_path)
