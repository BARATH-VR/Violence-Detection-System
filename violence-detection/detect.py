import cv2
from twilio.rest import Client
from ultralytics import YOLO
import datetime
import os
import time
import requests

# ===== CONFIGURATION =====
VIDEO_PATH = "vioence1.mp4"
MODEL_PATH = "best.pt"
CONFIDENCE_THRESHOLD = 0.5
ALERT_COOLDOWN = 30  # seconds
IMG_FOLDER = "detections"
DJANGO_API_URL = "http://127.0.0.1:8000/api/upload/"

# Twilio setup
TWILIO_ACCOUNT_SID = os.getenv('TWILIO_ACCOUNT_SID')
TWILIO_AUTH_TOKEN = os.getenv('TWILIO_AUTH_TOKEN')
TWILIO_FROM_PHONE = os.getenv('TWILIO_FROM_PHONE', '+1234567890')  # Set via environment variable
TO_PHONE = os.getenv('TO_PHONE', )#  # Set via environment variable 
client = Client(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN)
print("✅ Twilio client initialized")

# YOLO and storage
model = YOLO(MODEL_PATH)
os.makedirs(IMG_FOLDER, exist_ok=True)
last_alert_time = 0

# ===== TWILIO CALL FUNCTION =====
def make_call_alert():
    try:
        call = client.calls.create(
            twiml='<Response><Say voice="alice">Alert! Violence has been detected. Please check immediately.</Say></Response>',
            from_=TWILIO_FROM_PHONE,
            to=TO_PHONE
        )
        print(f"📞 Call initiated: SID {call.sid}")
        return True
    except Exception as e:
        print(f"❌ Failed to make call: {e}")
        return False

# ===== SIMPLIFIED DJANGO UPLOAD FUNCTION =====
def upload_to_django(img_path):
    try:
        with open(img_path, "rb") as img_file:
            files = {"images": img_file}  # <-- this key must match your Django model field name
            response = requests.post("http://127.0.0.1:8000/api/upload/", files=files)
            if response.status_code == 201:
                print("📤 Image uploaded to Django successfully.")
            else:
                print(f"❌ Upload failed: {response.status_code}, {response.text}")
    except Exception as e:
        print(f"❌ Exception during Django upload: {e}")

# ===== SAVE + ALERT + UPLOAD =====
def save_and_alert(frame, confidence):
    global last_alert_time

    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"detection_{timestamp}.jpg"
    filepath = os.path.join(IMG_FOLDER, filename)

    try:
        cv2.imwrite(filepath, frame)
        print(f"📸 Image saved: {filepath}")
        upload_to_django(filepath)
    except Exception as e:
        print(f"❌ Failed to save/upload image: {e}")
        return False

    if (time.time() - last_alert_time) > ALERT_COOLDOWN:
        try:
            message = client.messages.create(
                body=f"🚨 Violence detected!\nConfidence: {confidence:.2f}\nTime: {timestamp}",
                from_=TWILIO_FROM_PHONE,
                to=TO_PHONE
            )
            print(f"📨 SMS sent: SID {message.sid}")
            make_call_alert()
            last_alert_time = time.time()
            return True
        except Exception as e:
            print(f"❌ Failed to send SMS/call: {e}")
    return False

# ===== MAIN DETECTION LOOP =====
cap = cv2.VideoCapture(VIDEO_PATH)
if not cap.isOpened():
    print(f"❌ Couldn't open video: {VIDEO_PATH}")
    exit()

print("🔍 Starting detection... (Press Q to quit)")

while cap.isOpened():
    ret, frame = cap.read()
    if not ret:
        break

    results = model(frame, verbose=False)

    for det in results[0].boxes.data:
        x1, y1, x2, y2, conf, cls = map(float, det)

        if conf > CONFIDENCE_THRESHOLD and int(cls) == 0:
            cv2.rectangle(frame, (int(x1), int(y1)), (int(x2), int(y2)), (0, 0, 255), 2)
            cv2.putText(frame, f"Violence {conf:.2f}", (int(x1), int(y1)-10),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)

            save_and_alert(frame, conf)

    cv2.imshow("🔍 Violence Detection", frame)
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()
print("🛑 Detection stopped")
