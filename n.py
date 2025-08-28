from flask import Flask, Response, render_template_string, request, redirect, url_for, session
import mss
import cv2
import numpy as np
import pyautogui
import hashlib
import time

app = Flask(__name__)
app.secret_key = "supersecretkey"

# ---------------- Password ----------------
PASSWORD_HASH = hashlib.sha256("1".encode()).hexdigest()
def check_password(pw):
    return hashlib.sha256(pw.encode()).hexdigest() == PASSWORD_HASH

# ---------------- Video Feed ----------------
def generate_frames():
    with mss.mss() as sct:
        monitor = sct.monitors[1]  # Use primary monitor
        screen_width = monitor['width']
        screen_height = monitor['height']

        while True:
            # Capture screenshot
            img = np.array(sct.grab(monitor))
            frame = cv2.resize(img, (1280, 720))

            # Get cursor position
            cursor_x, cursor_y = pyautogui.position()

            # Scale cursor position to resized frame
            scaled_x = int(cursor_x * 1280 / screen_width)
            scaled_y = int(cursor_y * 720 / screen_height)

            # Draw a green dot as the cursor
            cv2.circle(frame, (scaled_x, scaled_y), 8, (0, 255, 0), -1)

            # Encode as JPEG
            ret, buffer = cv2.imencode('.jpg', frame, [int(cv2.IMWRITE_JPEG_QUALITY), 90])
            yield (b'--frame\r\n'
                   b'Content-Type: image/jpeg\r\n\r\n' + buffer.tobytes() + b'\r\n')
            time.sleep(0.04)  # ~25 FPS

# ---------------- Routes ----------------
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        pw = request.form.get("password", "")
        if check_password(pw):
            session["logged_in"] = True
            return redirect("/")
        return "<h3 style='text-align:center;color:red;'>Wrong password</h3>"
    return """
    <div style='display:flex;flex-direction:column;align-items:center;justify-content:center;height:100vh;background:#111;'>
        <h2 style='color:#eee;'>🔒 Enter Password</h2>
        <form method='post'>
            <input type='password' name='password' placeholder='Password' style='padding:12px;font-size:16px;border-radius:6px;border:none;margin-top:10px;'/>
            <br>
            <input type='submit' value='Login' style='padding:12px 20px;margin-top:10px;font-size:16px;border-radius:6px;border:none;background:#333;color:#eee;cursor:pointer;'/>
        </form>
    </div>
    """

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

@app.route("/")
def index():
    if "logged_in" not in session:
        return redirect(url_for("login"))
    return render_template_string(INDEX_HTML)

@app.route("/video_feed")
def video_feed():
    if "logged_in" not in session:
        return redirect(url_for("login"))
    return Response(generate_frames(), mimetype='multipart/x-mixed-replace; boundary=frame')

# ---------------- HTML Template ----------------
INDEX_HTML = """
<!DOCTYPE html>
<html>
<head>
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Live Screen</title>
<style>
body { margin:0; padding:0; font-family:Arial; text-align:center; background:#121212; color:#eee; }
h1 { margin-top:20px; }
img { width:95%; max-width:700px; border:2px solid #444; border-radius:10px; margin-top:10px; }
footer { position:fixed; bottom:10px; width:100%; font-size:0.9em; color:#888; }
button { position: absolute; right: 20px; top: 20px; padding: 8px 12px; background: #333; color: #eee; border: none; border-radius: 6px; cursor: pointer; }
</style>
</head>
<body>
<h1>💻 Live Screen</h1>
<button onclick="window.location.href='/logout'">Logout</button>
<img id="screen" src="{{ url_for('video_feed') }}">
<footer>📡 Dynamic IP Handled • Cursor Included</footer>
</body>
</html>
"""

# ---------------- Session Security ----------------
app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE='Lax',
    SESSION_COOKIE_SECURE=False  # Set to True if using HTTPS
)

# ---------------- Run the App ----------------
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
