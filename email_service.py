"""
E-posta Gönderim Servisi
Teklif PDF'lerini müşterilere e-posta ile gönderir
"""

import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders
import os
from datetime import datetime

class EmailService:
    def __init__(self, smtp_host: str, smtp_port: int, username: str, password: str, from_email: str, from_name: str = "Şahin Yatırım"):
        self.smtp_host = smtp_host
        self.smtp_port = smtp_port
        self.username = username
        self.password = password
        self.from_email = from_email
        self.from_name = from_name
    
    def send_quote_email(self, to_email: str, customer_name: str, quote_number: str, total_amount: float, pdf_path: str) -> dict:
        """
        Teklif PDF'ini müşteriye e-posta ile gönderir
        """
        try:
            # E-posta oluştur
            msg = MIMEMultipart()
            msg['From'] = f"{self.from_name} <{self.from_email}>"
            msg['To'] = to_email
            msg['Subject'] = f"Teklifiniz Hazır - {quote_number} | Şahin Yatırım"
            
            # HTML içerik
            html_body = f"""
            <!DOCTYPE html>
            <html>
            <head>
                <meta charset="UTF-8">
            </head>
            <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
                <div style="max-width: 600px; margin: 0 auto; padding: 20px;">
                    <div style="background: linear-gradient(135deg, #1e3a5f 0%, #2d5a87 100%); padding: 30px; text-align: center; border-radius: 10px 10px 0 0;">
                        <h1 style="color: white; margin: 0;">ŞAHİN YATIRIM</h1>
                        <p style="color: #87CEEB; margin: 10px 0 0 0;">B2B Tesisat Malzemeleri</p>
                    </div>
                    
                    <div style="background: #f9f9f9; padding: 30px; border: 1px solid #ddd;">
                        <h2 style="color: #1e3a5f; margin-top: 0;">Sayın {customer_name},</h2>
                        
                        <p>Talebiniz doğrultusunda hazırlanan teklifimiz ekte sunulmuştur.</p>
                        
                        <div style="background: white; border: 2px solid #1e3a5f; border-radius: 10px; padding: 20px; margin: 20px 0;">
                            <table style="width: 100%; border-collapse: collapse;">
                                <tr>
                                    <td style="padding: 10px; border-bottom: 1px solid #eee;"><strong>Teklif No:</strong></td>
                                    <td style="padding: 10px; border-bottom: 1px solid #eee; text-align: right;">{quote_number}</td>
                                </tr>
                                <tr>
                                    <td style="padding: 10px; border-bottom: 1px solid #eee;"><strong>Tarih:</strong></td>
                                    <td style="padding: 10px; border-bottom: 1px solid #eee; text-align: right;">{datetime.now().strftime('%d.%m.%Y')}</td>
                                </tr>
                                <tr>
                                    <td style="padding: 10px;"><strong>Toplam Tutar:</strong></td>
                                    <td style="padding: 10px; text-align: right; font-size: 1.3em; color: #1e3a5f; font-weight: bold;">{total_amount:,.2f} TL</td>
                                </tr>
                            </table>
                        </div>
                        
                        <p style="color: #666;">📎 Detaylı teklif PDF olarak ekte yer almaktadır.</p>
                        
                        <div style="background: #fff3cd; border: 1px solid #ffc107; border-radius: 5px; padding: 15px; margin: 20px 0;">
                            <p style="margin: 0; color: #856404;"><strong>⏰ Teklif Geçerlilik:</strong> Bu teklif 15 gün süreyle geçerlidir.</p>
                        </div>
                        
                        <p>Herhangi bir sorunuz olursa bizimle iletişime geçmekten çekinmeyin.</p>
                        
                        <p style="margin-top: 30px;">
                            Saygılarımızla,<br>
                            <strong>Şahin Yatırım Ekibi</strong>
                        </p>
                    </div>
                    
                    <div style="background: #1e3a5f; padding: 20px; text-align: center; border-radius: 0 0 10px 10px;">
                        <p style="color: white; margin: 0 0 10px 0;">
                            📍 Sancak, Trabzon Cd. No:211 D:36, 61220 Yomra/Trabzon
                        </p>
                        <p style="color: white; margin: 0 0 10px 0;">
                            📞 +90 552 214 4888 | ✉️ info@sahinyatirim.com
                        </p>
                        <p style="color: #87CEEB; margin: 0;">
                            🌐 www.sahinyatirim.com
                        </p>
                    </div>
                </div>
            </body>
            </html>
            """
            
            msg.attach(MIMEText(html_body, 'html', 'utf-8'))
            
            # PDF ekle
            if os.path.exists(pdf_path):
                with open(pdf_path, 'rb') as f:
                    pdf_attachment = MIMEBase('application', 'pdf')
                    pdf_attachment.set_payload(f.read())
                    encoders.encode_base64(pdf_attachment)
                    pdf_attachment.add_header(
                        'Content-Disposition',
                        f'attachment; filename="{quote_number}.pdf"'
                    )
                    msg.attach(pdf_attachment)
            
            # SMTP bağlantısı ve gönderim
            with smtplib.SMTP(self.smtp_host, self.smtp_port) as server:
                server.starttls()
                server.login(self.username, self.password)
                server.send_message(msg)
            
            return {
                "success": True,
                "message": f"E-posta başarıyla gönderildi: {to_email}"
            }
            
        except Exception as e:
            return {
                "success": False,
                "message": f"E-posta gönderilemedi: {str(e)}"
            }
    
    def send_notification_to_admin(self, admin_email: str, customer_name: str, customer_email: str, customer_phone: str, quote_number: str, total_amount: float) -> dict:
        """
        Yeni teklif talebi geldiğinde admin'e bildirim gönderir
        """
        try:
            msg = MIMEMultipart()
            msg['From'] = f"{self.from_name} <{self.from_email}>"
            msg['To'] = admin_email
            msg['Subject'] = f"🔔 Yeni Teklif Talebi - {quote_number}"
            
            html_body = f"""
            <!DOCTYPE html>
            <html>
            <head>
                <meta charset="UTF-8">
            </head>
            <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
                <div style="max-width: 600px; margin: 0 auto; padding: 20px;">
                    <div style="background: #28a745; padding: 20px; text-align: center; border-radius: 10px 10px 0 0;">
                        <h1 style="color: white; margin: 0;">🔔 YENİ TEKLİF TALEBİ</h1>
                    </div>
                    
                    <div style="background: #f9f9f9; padding: 30px; border: 1px solid #ddd;">
                        <h2 style="color: #28a745; margin-top: 0;">Teklif Detayları</h2>
                        
                        <div style="background: white; border-radius: 10px; padding: 20px; margin: 20px 0; box-shadow: 0 2px 5px rgba(0,0,0,0.1);">
                            <table style="width: 100%; border-collapse: collapse;">
                                <tr>
                                    <td style="padding: 10px; border-bottom: 1px solid #eee;"><strong>Teklif No:</strong></td>
                                    <td style="padding: 10px; border-bottom: 1px solid #eee;">{quote_number}</td>
                                </tr>
                                <tr>
                                    <td style="padding: 10px; border-bottom: 1px solid #eee;"><strong>Müşteri:</strong></td>
                                    <td style="padding: 10px; border-bottom: 1px solid #eee;">{customer_name}</td>
                                </tr>
                                <tr>
                                    <td style="padding: 10px; border-bottom: 1px solid #eee;"><strong>E-posta:</strong></td>
                                    <td style="padding: 10px; border-bottom: 1px solid #eee;"><a href="mailto:{customer_email}">{customer_email}</a></td>
                                </tr>
                                <tr>
                                    <td style="padding: 10px; border-bottom: 1px solid #eee;"><strong>Telefon:</strong></td>
                                    <td style="padding: 10px; border-bottom: 1px solid #eee;"><a href="tel:{customer_phone}">{customer_phone}</a></td>
                                </tr>
                                <tr>
                                    <td style="padding: 10px;"><strong>Toplam Tutar:</strong></td>
                                    <td style="padding: 10px; font-size: 1.3em; color: #28a745; font-weight: bold;">{total_amount:,.2f} TL</td>
                                </tr>
                            </table>
                        </div>
                        
                        <div style="text-align: center; margin-top: 30px;">
                            <p style="color: #666;">Admin paneline giriş yaparak teklifi inceleyebilir ve onaylayabilirsiniz.</p>
                        </div>
                    </div>
                    
                    <div style="background: #1e3a5f; padding: 15px; text-align: center; border-radius: 0 0 10px 10px;">
                        <p style="color: white; margin: 0;">Şahin Yatırım Teklif Sistemi</p>
                    </div>
                </div>
            </body>
            </html>
            """
            
            msg.attach(MIMEText(html_body, 'html', 'utf-8'))
            
            with smtplib.SMTP(self.smtp_host, self.smtp_port) as server:
                server.starttls()
                server.login(self.username, self.password)
                server.send_message(msg)
            
            return {
                "success": True,
                "message": f"Admin bildirimi gönderildi: {admin_email}"
            }
            
        except Exception as e:
            return {
                "success": False,
                "message": f"Admin bildirimi gönderilemedi: {str(e)}"
            }


# Singleton instance için
_email_service = None

def get_email_service():
    global _email_service
    return _email_service

def init_email_service(smtp_host: str, smtp_port: int, username: str, password: str, from_email: str, from_name: str = "Şahin Yatırım"):
    global _email_service
    _email_service = EmailService(smtp_host, smtp_port, username, password, from_email, from_name)
    return _email_service
