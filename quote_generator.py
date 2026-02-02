"""
Quote Generator - PDF Teklif Oluşturucu
Profesyonel PDF teklifleri oluşturur
"""

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm, cm
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, Image
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from datetime import datetime
import os
from typing import List, Dict, Optional

class QuoteGenerator:
    """PDF Teklif Oluşturucu"""
    
    def __init__(self):
        self.page_width, self.page_height = A4
        self.margin = 20 * mm
        
        # Register fonts if available
        try:
            # Try to register DejaVu fonts for Turkish characters
            font_paths = [
                '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',
                '/usr/share/fonts/dejavu/DejaVuSans.ttf',
                'C:/Windows/Fonts/arial.ttf'
            ]
            for path in font_paths:
                if os.path.exists(path):
                    pdfmetrics.registerFont(TTFont('DejaVu', path))
                    self.font_name = 'DejaVu'
                    break
            else:
                self.font_name = 'Helvetica'
        except:
            self.font_name = 'Helvetica'
    
    def generate_pdf(self, quote_number: str, customer_name: str, customer_email: str,
                     customer_phone: str, items: List[Dict], unpriced_items: List[Dict],
                     subtotal: float, vat_rate: float, vat_amount: float, total: float,
                     company_info: Dict, output_path: str) -> str:
        """
        PDF teklif oluştur
        """
        
        # Ensure directory exists
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        
        doc = SimpleDocTemplate(
            output_path,
            pagesize=A4,
            rightMargin=self.margin,
            leftMargin=self.margin,
            topMargin=self.margin,
            bottomMargin=self.margin
        )
        
        elements = []
        styles = getSampleStyleSheet()
        
        # Custom styles
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontName=self.font_name,
            fontSize=24,
            textColor=colors.HexColor('#1e3a5f'),
            spaceAfter=10,
            alignment=1  # Center
        )
        
        subtitle_style = ParagraphStyle(
            'CustomSubtitle',
            parent=styles['Normal'],
            fontName=self.font_name,
            fontSize=10,
            textColor=colors.HexColor('#666666'),
            spaceAfter=20,
            alignment=1
        )
        
        heading_style = ParagraphStyle(
            'CustomHeading',
            parent=styles['Heading2'],
            fontName=self.font_name,
            fontSize=14,
            textColor=colors.HexColor('#1e3a5f'),
            spaceBefore=20,
            spaceAfter=10
        )
        
        normal_style = ParagraphStyle(
            'CustomNormal',
            parent=styles['Normal'],
            fontName=self.font_name,
            fontSize=10,
            textColor=colors.HexColor('#333333')
        )
        
        # ==================== HEADER ====================
        company_name = company_info.get('company_name', 'Sahin Yatirim')
        elements.append(Paragraph(company_name.upper(), title_style))
        elements.append(Paragraph("B2B Tesisat Malzemeleri", subtitle_style))
        elements.append(Spacer(1, 10))
        
        # ==================== QUOTE INFO ====================
        date_str = datetime.now().strftime('%d.%m.%Y')
        
        info_data = [
            ['Teklif No:', quote_number, 'Tarih:', date_str],
            ['Musteri:', customer_name, 'Telefon:', customer_phone],
            ['E-posta:', customer_email, '', '']
        ]
        
        info_table = Table(info_data, colWidths=[60, 140, 60, 140])
        info_table.setStyle(TableStyle([
            ('FONTNAME', (0, 0), (-1, -1), self.font_name),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('TEXTCOLOR', (0, 0), (0, -1), colors.HexColor('#1e3a5f')),
            ('TEXTCOLOR', (2, 0), (2, -1), colors.HexColor('#1e3a5f')),
            ('FONTNAME', (0, 0), (0, -1), self.font_name),
            ('FONTNAME', (2, 0), (2, -1), self.font_name),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
            ('TOPPADDING', (0, 0), (-1, -1), 8),
        ]))
        elements.append(info_table)
        elements.append(Spacer(1, 20))
        
        # ==================== PRICED ITEMS TABLE ====================
        elements.append(Paragraph("Fiyatlandirilan Urunler", heading_style))
        
        if items:
            table_data = [['Urun Adi', 'Marka', 'Olcu', 'Miktar', 'Birim Fiyat', 'Toplam']]
            
            for item in items:
                table_data.append([
                    item.get('name', '-')[:40],
                    item.get('brand', '-')[:15],
                    item.get('size', '-')[:10],
                    str(item.get('quantity', 1)),
                    f"{item.get('unit_price', 0):.2f} TL",
                    f"{item.get('total_price', 0):.2f} TL"
                ])
            
            items_table = Table(table_data, colWidths=[120, 60, 50, 40, 70, 70])
            items_table.setStyle(TableStyle([
                ('FONTNAME', (0, 0), (-1, -1), self.font_name),
                ('FONTSIZE', (0, 0), (-1, 0), 10),
                ('FONTSIZE', (0, 1), (-1, -1), 9),
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1e3a5f')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
                ('ALIGN', (3, 0), (-1, -1), 'CENTER'),
                ('ALIGN', (4, 1), (-1, -1), 'RIGHT'),
                ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#dddddd')),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
                ('TOPPADDING', (0, 0), (-1, -1), 8),
                ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f5f5f5')]),
            ]))
            elements.append(items_table)
        else:
            elements.append(Paragraph("Fiyatlandirilabilecek urun bulunamadi.", normal_style))
        
        elements.append(Spacer(1, 20))
        
        # ==================== UNPRICED ITEMS ====================
        if unpriced_items:
            elements.append(Paragraph("Fiyat Verilemeyen Urunler", heading_style))
            
            unpriced_data = [['Urun Adi', 'Marka', 'Olcu', 'Durum']]
            for item in unpriced_items:
                unpriced_data.append([
                    item.get('name', '-')[:45],
                    item.get('brand', '-')[:15],
                    item.get('size', '-')[:10],
                    'Fiyat Alinacak'
                ])
            
            unpriced_table = Table(unpriced_data, colWidths=[150, 80, 70, 100])
            unpriced_table.setStyle(TableStyle([
                ('FONTNAME', (0, 0), (-1, -1), self.font_name),
                ('FONTSIZE', (0, 0), (-1, 0), 10),
                ('FONTSIZE', (0, 1), (-1, -1), 9),
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#f39c12')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
                ('BACKGROUND', (-1, 1), (-1, -1), colors.HexColor('#fff3cd')),
                ('TEXTCOLOR', (-1, 1), (-1, -1), colors.HexColor('#856404')),
                ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#dddddd')),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
                ('TOPPADDING', (0, 0), (-1, -1), 8),
            ]))
            elements.append(unpriced_table)
            elements.append(Spacer(1, 20))
        
        # ==================== SUMMARY ====================
        summary_data = [
            ['Ara Toplam:', f"{subtotal:.2f} TL"],
            [f'KDV (%{int(vat_rate)}):', f"{vat_amount:.2f} TL"],
            ['GENEL TOPLAM:', f"{total:.2f} TL"]
        ]
        
        summary_table = Table(summary_data, colWidths=[320, 100])
        summary_table.setStyle(TableStyle([
            ('FONTNAME', (0, 0), (-1, -1), self.font_name),
            ('FONTSIZE', (0, 0), (-1, 1), 11),
            ('FONTSIZE', (0, 2), (-1, 2), 14),
            ('ALIGN', (0, 0), (0, -1), 'RIGHT'),
            ('ALIGN', (1, 0), (1, -1), 'RIGHT'),
            ('TEXTCOLOR', (0, 2), (-1, 2), colors.HexColor('#1e3a5f')),
            ('FONTNAME', (0, 2), (-1, 2), self.font_name),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 10),
            ('TOPPADDING', (0, 0), (-1, -1), 10),
            ('LINEABOVE', (0, 2), (-1, 2), 2, colors.HexColor('#1e3a5f')),
        ]))
        elements.append(summary_table)
        elements.append(Spacer(1, 30))
        
        # ==================== VALIDITY NOTE ====================
        validity_style = ParagraphStyle(
            'Validity',
            parent=styles['Normal'],
            fontName=self.font_name,
            fontSize=9,
            textColor=colors.HexColor('#856404'),
            backColor=colors.HexColor('#fff3cd'),
            borderPadding=10
        )
        elements.append(Paragraph(
            "Bu teklif 15 gun suresiyle gecerlidir. Fiyatlara KDV dahildir.",
            validity_style
        ))
        elements.append(Spacer(1, 30))
        
        # ==================== FOOTER ====================
        footer_style = ParagraphStyle(
            'Footer',
            parent=styles['Normal'],
            fontName=self.font_name,
            fontSize=9,
            textColor=colors.HexColor('#666666'),
            alignment=1
        )
        
        company_address = company_info.get('company_address', 'Sancak, Trabzon Cd. No:211 D:36, 61220 Yomra/Trabzon')
        company_phone = company_info.get('company_phone', '+90 552 214 4888')
        company_email = company_info.get('company_email', 'info@sahinyatirim.com')
        
        elements.append(Paragraph(f"Adres: {company_address}", footer_style))
        elements.append(Paragraph(f"Tel: {company_phone} | E-posta: {company_email}", footer_style))
        elements.append(Paragraph("www.sahinyatirim.com", footer_style))
        
        # Build PDF
        doc.build(elements)
        
        return output_path


# Singleton instance
_quote_generator = None

def get_quote_generator() -> QuoteGenerator:
    global _quote_generator
    if _quote_generator is None:
        _quote_generator = QuoteGenerator()
    return _quote_generator
