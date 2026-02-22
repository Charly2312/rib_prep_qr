import time
import hmac
import hashlib
import base64
import qrcode
from datetime import datetime
from PIL import Image
import os
from dotenv import load_dotenv

load_dotenv()  # Load environment variables from .env file

SECRET_KEY = bytes.fromhex(os.getenv("SECRET_KEY"))
EVENT_ID = "RIB_PREP_ATTENDANCE"

def generate_token():
    timestamp = int(time.time())
    message = f"{EVENT_ID}:{timestamp}".encode()

    signature = hmac.new(
        SECRET_KEY,
        message,
        hashlib.sha256
    ).hexdigest()

    token = f"{EVENT_ID}:{timestamp}:{signature}"
    return token


# def generate_qr(token):
#     qr = qrcode.make(token)
#     qr.save("attendance_qr.png")

while True:
    token = generate_token()
    url = f"http://127.0.0.1:5000/checkin?token={token}"

    qr = qrcode.make(url)
    qr.save("attendance_qr.png")

    print(f"Token: {token}")
    print(f"Form URL: {url}")
    print(f"Generated at: {datetime.now()}")
    print("---")
    time.sleep(60)