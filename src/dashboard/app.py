
from flask import Flask, jsonify, request
from pathlib import Path
from datetime import datetime, timezone
import sqlite3
import json
import paho.mqtt.client as mqtt


# =====================================
# 1. Flask Application
# =====================================

app = Flask(__name__)


# =====================================
# 2. Project Configuration
# =====================================

BASE_DIR = Path(__file__).resolve().parents[2]
DB_PATH = BASE_DIR / "database" / "smarthome.db"

BROKER = "localhost"
PORT = 1883

MQTT_CONNECTED = False


# =====================================
# 3. MQTT Client
# =====================================

client = mqtt.Client(
    mqtt.CallbackAPIVersion.VERSION2,
    client_id="smarthome_flask"
)


def on_connect(client, userdata, flags, reason_code, properties):
    global MQTT_CONNECTED

    if reason_code == 0:
        MQTT_CONNECTED = True
        print("Flask connected to MQTT Broker!")

    else:
        MQTT_CONNECTED = False
        print("MQTT connection failed:", reason_code)


def on_disconnect(client, userdata, disconnect_flags, reason_code, properties):
    global MQTT_CONNECTED

    MQTT_CONNECTED = False
    print("Flask disconnected from MQTT Broker.")


client.on_connect = on_connect
client.on_disconnect = on_disconnect


# =====================================
# 4. Database Connection
# =====================================

def get_database_connection():
    return sqlite3.connect(DB_PATH)


# =====================================
# 5. Home Page
# =====================================

@app.route("/")
def home():
    return """
    <h1>Smart Home IoT Dashboard</h1>
    <p>Flask Backend is running!</p>
    <p>MQTT communication enabled.</p>
    """


# =====================================
# 6. System Status API
# =====================================

@app.route("/api/status")
def status():
    try:
        with get_database_connection() as connection:
            connection.execute("SELECT 1")

        return jsonify({
            "status": "success",
            "database": "connected",
            "mqtt": "connected" if MQTT_CONNECTED else "disconnected"
        })

    except sqlite3.Error as error:
        return jsonify({
            "status": "error",
            "message": str(error)
        }), 500


# =====================================
# 7. Send Command to an Actuator
# =====================================

@app.route("/api/devices/<device_id>/command", methods=["POST"])
def send_command(device_id):

    # Only allow known actuators
    allowed_devices = ["lamp_01", "heater_01"]

    if device_id not in allowed_devices:
        return jsonify({
            "status": "error",
            "message": "Unknown actuator"
        }), 404

    if not MQTT_CONNECTED:
        return jsonify({
            "status": "error",
            "message": "MQTT broker is not connected"
        }), 503

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "status": "error",
            "message": "Invalid JSON body"
        }), 400

    command = data.get("command")

    if command not in ["ON", "OFF"]:
        return jsonify({
            "status": "error",
            "message": "Command must be ON or OFF"
        }), 400

    # Create command message
    message = {
        "device_id": device_id,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "command": command
    }

    topic = f"smarthome/devices/{device_id}/command"

    try:
        result = client.publish(
            topic,
            json.dumps(message),
            qos=1
        )

        if result.rc != mqtt.MQTT_ERR_SUCCESS:
            return jsonify({
                "status": "error",
                "message": "Failed to publish command"
            }), 500

        return jsonify({
            "status": "success",
            "message": "Command sent successfully",
            "device_id": device_id,
            "command": command,
            "topic": topic
        }), 200

    except Exception as error:
        return jsonify({
            "status": "error",
            "message": str(error)
        }), 500


# =====================================
# 8. Start Application
# =====================================

if __name__ == "__main__":

    try:
        client.connect(BROKER, PORT, 60)
        client.loop_start()

    except Exception as error:
        print("MQTT startup error:", error)

    try:
        print("Starting Smart Home Flask Backend...")
        app.run(host="0.0.0.0", port=5000, debug=False)

    finally:
        client.loop_stop()
        client.disconnect()
