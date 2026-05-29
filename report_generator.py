import os
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter

def generate_members_report(members, filename="members_report_invoice.pdf"):
    filepath = os.path.join("static", filename)
    c = canvas.Canvas(filepath, pagesize=letter)
    width, height = letter
    
    c.setFont("Helvetica-Bold", 16)
    c.drawString(50, height - 50, "FIT_HUB - Members Report (Invoice Format)")
    
    c.setFont("Helvetica-Bold", 12)
    c.drawString(50, height - 80, "Name")
    c.drawString(200, height - 80, "Phone")
    c.drawString(350, height - 80, "Plan")
    c.drawString(450, height - 80, "Status")
    
    c.line(50, height - 85, width - 50, height - 85)
    
    c.setFont("Helvetica", 10)
    y = height - 105
    for m in members:
        name = str(m["name"])[:20] if m["name"] else "N/A"
        phone = str(m["phone"])[:15] if m["phone"] else "N/A"
        plan = str(m["plan"])[:15] if m["plan"] else "N/A"
        status = str(m["payment_status"])[:15] if m["payment_status"] else "N/A"
        
        c.drawString(50, y, name)
        c.drawString(200, y, phone)
        c.drawString(350, y, plan)
        c.drawString(450, y, status)
        y -= 25
        if y < 50:
            c.showPage()
            c.setFont("Helvetica", 10)
            y = height - 50
            
    c.save()
    return filepath

def generate_payments_report(payments, filename="payments_report_invoice.pdf"):
    filepath = os.path.join("static", filename)
    c = canvas.Canvas(filepath, pagesize=letter)
    width, height = letter
    
    c.setFont("Helvetica-Bold", 16)
    c.drawString(50, height - 50, "FIT_HUB - Payments Report (Invoice Format)")
    
    c.setFont("Helvetica-Bold", 12)
    c.drawString(50, height - 80, "Member ID")
    c.drawString(150, height - 80, "Amount")
    c.drawString(250, height - 80, "Date")
    c.drawString(400, height - 80, "Status")
    
    c.line(50, height - 85, width - 50, height - 85)
    
    c.setFont("Helvetica", 10)
    y = height - 105
    total = 0
    for p in payments:
        c.drawString(50, y, str(p["member_id"]) if p["member_id"] else "N/A")
        amt = p["amount"] if p["amount"] else 0
        c.drawString(150, y, f"Rs.{amt}")
        c.drawString(250, y, str(p["date"]) if p["date"] else "N/A")
        c.drawString(400, y, str(p["status"]) if p["status"] else "N/A")
        if isinstance(amt, (int, float)):
            total += amt
        y -= 25
        if y < 100:
            c.showPage()
            c.setFont("Helvetica", 10)
            y = height - 50
            
    c.line(50, y - 10, width - 50, y - 10)
    c.setFont("Helvetica-Bold", 12)
    c.drawString(50, y - 30, f"Total Revenue: Rs.{total}")
            
    c.save()
    return filepath
