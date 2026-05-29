from reportlab.pdfgen import canvas

def generate_invoice(name, amount):

    c = canvas.Canvas("invoice.pdf")

    c.drawString(100,750,"Gym Membership Invoice")

    c.drawString(100,700,"Member: "+name)

    c.drawString(100,650,"Amount Paid: ₹"+str(amount))

    c.save()