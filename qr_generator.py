import qrcode

data = "FIT_HUB_MEMBER"

qr = qrcode.make(data)

qr.save("static/images/gym_qr.png")

print("QR Code Generated")