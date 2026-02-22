from flask import Flask, request, jsonify
import time
import hmac
import hashlib

app = Flask(__name__)

SECRET_KEY = bytes.fromhex(os.getenv("SECRET_KEY"))
VALID_WINDOW = 60  # seconds


def verify_token(token):
    try:
        event_id, timestamp, signature = token.split(":")
        timestamp = int(timestamp)

        # Check expiry
        current_time = int(time.time())
        if current_time - timestamp > VALID_WINDOW:
            return False, "QR expired"

        # Recompute signature
        message = f"{event_id}:{timestamp}".encode()
        expected_signature = hmac.new(
            SECRET_KEY,
            message,
            hashlib.sha256
        ).hexdigest()

        if not hmac.compare_digest(expected_signature, signature):
            return False, "Invalid signature"

        return True, "Valid QR"

    except Exception:
        return False, "Malformed QR"


@app.route("/verify", methods=["POST"])
def verify():
    token = request.json.get("token")
    valid, message = verify_token(token)

    if valid:
        return jsonify({"status": "success", "message": message})
    else:
        return jsonify({"status": "error", "message": message}), 400


if __name__ == "__main__":
    app.run(debug=True)