import cv2
from telegram import Bot, InputFile
from telegram.error import TelegramError
from ultralytics import YOLO
import datetime
import os
import time

# ===== CONFIGURATION =====
VIDEO_PATH = "vioence1.mp4"  # Use a short test video (5-10 seconds)
BOT_TOKEN = '7518944631:AAHT1SuO8C-UB3Tjgp2CVCM-jBguR7BoWdE'
CHAT_ID = '1931920633'
MODEL_PATH = "best.pt"
CONFIDENCE_THRESHOLD = 0.3  # Lowered for testing
ALERT_COOLDOWN = 5  # Reduced for testing

# ===== DEBUGGING SETUP =====
def debug_print(message):
    timestamp = datetime.datetime.now().strftime("%H:%M:%S")
    print(f"[{timestamp}] {message}")

# ===== INITIALIZATION =====
debug_print("Initializing Telegram bot...")
try:
    bot = Bot(token=BOT_TOKEN)
    bot.send_message(chat_id=CHAT_ID, text="🔔 Violence detector activated!")
    debug_print("✅ Telegram connection verified")
except TelegramError as e:
    debug_print(f"❌ Telegram failed: {str(e)}")
    exit()

debug_print("Loading YOLO model...")
model = YOLO(MODEL_PATH)
os.makedirs("detections", exist_ok=True)

# ===== DETECTION FUNCTIONS =====
def process_detection(frame, confidence):
    """Handles saving and sending detection to Telegram"""
    try:
        # Resize for Telegram compatibility
        resized_frame = cv2.resize(frame, (640, 480))

        # Create filename and save
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        filename = f"detection_{timestamp}.jpg"
        filepath = os.path.join("detections", filename)

        cv2.imwrite(filepath, resized_frame)
        time.sleep(0.5)  # Let the file fully write to disk

        if not os.path.exists(filepath) or os.path.getsize(filepath) == 0:
            raise FileNotFoundError("File was not saved correctly or is empty")

        debug_print(f"💾 Saved to {filepath} ({os.path.getsize(filepath)} bytes)")

        # Try sending with retries
        for attempt in range(3):
            try:
                with open(filepath, 'rb') as f:
                    bot.send_photo(
                        chat_id=CHAT_ID,
                        photo=InputFile(f),
                        caption=f"🚨 Violence detected!\nConfidence: {confidence:.2f}"
                    )
                debug_print("📤 Telegram alert sent")
                return True
            except Exception as e:
                debug_print(f"⚠️ Attempt {attempt+1} failed: {str(e)}")
                time.sleep(2)
        return False

    except Exception as e:
        debug_print(f"❌ Critical error in process_detection: {str(e)}")
        return False

# ===== MAIN LOOP =====
debug_print("Starting video capture...")
cap = cv2.VideoCapture(VIDEO_PATH)
frame_count = 0
detection_count = 0

while cap.isOpened():
    ret, frame = cap.read()
    frame_count += 1

    if not ret:
        debug_print("Video ended")
        break

    # Process every 3rd frame
    if frame_count % 3 != 0:
        continue

    results = model(frame, verbose=False)

    for det in results[0].boxes.data:
        x1, y1, x2, y2, conf, cls = map(float, det)

        if conf > CONFIDENCE_THRESHOLD and int(cls) == 0:
            detection_count += 1
            debug_print(f"👁️ Detection #{detection_count} at frame {frame_count} (conf: {conf:.2f})")

            # Draw bounding box on frame
            cv2.rectangle(frame, (int(x1), int(y1)), (int(x2), int(y2)), (0, 0, 255), 2)
            cv2.putText(frame, f"Violence {conf:.2f}", (int(x1), int(y1)-10),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)

            process_detection(frame, conf)

    # Show the debug view
    cv2.imshow("Debug View", frame)
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()
debug_print(f"Finished. Processed {frame_count} frames, found {detection_count} detections")
