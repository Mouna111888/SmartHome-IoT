
import os
import hmac

from flask import Flask, jsonify, request, render_template, Response
from pathlib import Path
from datetime import datetime, timezone
import sqlite3
import json
import paho.mqtt.client as mqtt

app = Flask(__name__)


# =====================================
# 1. DASHBOARD AUTHENTICATION
# =====================================

@app.before_request
def require_authentication():

    username = os.getenv("DASHBOARD_USERNAME")
    password = os.getenv("DASHBOARD_PASSWORD")

    if not username or not password:
        return Response(
            "Dashboard credentials are not configured.",
            status=503
        )

    auth = request.authorization

    if (
        auth
        and hmac.compare_digest(auth.username or "", username)
        and hmac.compare_digest(auth.password or "", password)
    ):
        return None

    return Response(
        "Authentication required.",
        status=401,
        headers={
            "WWW-Authenticate": 'Basic realm="SmartHome Dashboard"'
        }
    )


# =====================================
# 2. CONFIGURATION
# =====================================

BASE_DIR = Path(__file__).resolve().parents[2]
DB_PATH = BASE_DIR / "database" / "smarthome.db"

MQTT_BROKER = os.getenv("MQTT_BROKER", "localhost")
MQTT_PORT = int(os.getenv("MQTT_PORT", "1883"))
MQTT_CONNECTED = False

client = mqtt.Client(
    mqtt.CallbackAPIVersion.VERSION2,
    client_id="smarthome_flask"
)


# =====================================
# 3. DATABASE FUNCTIONS
# =====================================

def get_database_connection():
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def current_timestamp():
    return datetime.now(timezone.utc).isoformat()


def log_event(event_type, message, device_id=None, severity="INFO"):
    with get_database_connection() as connection:
        connection.execute(
            """
            INSERT INTO events
            (event_type, message, device_id, severity, timestamp)
            VALUES (?, ?, ?, ?, ?)
            """,
            (event_type, message, device_id, severity, current_timestamp())
        )


# =====================================
# 4. MQTT CALLBACKS
# =====================================

def on_connect(client, userdata, flags, reason_code, properties):
    global MQTT_CONNECTED
    MQTT_CONNECTED = (reason_code == 0)

    if MQTT_CONNECTED:
        print("Flask connected to MQTT Broker!")
    else:
        print("MQTT connection failed:", reason_code)


def on_disconnect(client, userdata, disconnect_flags, reason_code, properties):
    global MQTT_CONNECTED
    MQTT_CONNECTED = False
    print("Flask disconnected from MQTT Broker.")


client.on_connect = on_connect
client.on_disconnect = on_disconnect


# =====================================
# 5. DASHBOARD HOME
# =====================================

@app.route("/")
def home():
    return render_template("index.html")


# =====================================
# 6. SYSTEM STATUS
# =====================================

@app.route("/api/status")
def status():
    database_status = "connected"

    try:
        with get_database_connection() as connection:
            connection.execute("SELECT 1")
    except sqlite3.Error:
        database_status = "disconnected"

    return jsonify({
        "status": "success",
        "mqtt": "connected" if MQTT_CONNECTED else "disconnected",
        "database": database_status
    })


# =====================================
# 7. GET DEVICES
# =====================================

@app.route("/api/devices")
def get_devices():
    device_ids = [
        "temperature_01",
        "motion_01",
        "door_01",
        "lamp_01",
        "heater_01"
    ]

    devices = {}

    try:
        with get_database_connection() as connection:
            for device_id in device_ids:

                if device_id in ["lamp_01", "heater_01"]:
                    topic = f"smarthome/devices/{device_id}/state"

                    row = connection.execute(
                        """
                        SELECT payload
                        FROM device_messages
                        WHERE device_id = ? AND topic = ?
                        ORDER BY id DESC
                        LIMIT 1
                        """,
                        (device_id, topic)
                    ).fetchone()

                else:
                    topic = f"smarthome/devices/{device_id}/telemetry"

                    row = connection.execute(
                        """
                        SELECT payload
                        FROM device_messages
                        WHERE device_id = ?
                        AND topic IN (?, 'smarthome/platform/telemetry')
                        ORDER BY id DESC
                        LIMIT 1
                        """,
                        (device_id, topic)
                    ).fetchone()

                if row:
                    try:
                        devices[device_id] = json.loads(row["payload"])
                    except (json.JSONDecodeError, TypeError):
                        devices[device_id] = None
                else:
                    devices[device_id] = None

        return jsonify({
            "status": "success",
            "devices": devices
        })

    except sqlite3.Error as error:
        return jsonify({
            "status": "error",
            "message": str(error)
        }), 500


# =====================================
# 8. CONTROL ACTUATORS
# =====================================

@app.route("/api/devices/<device_id>/command", methods=["POST"])
def send_command(device_id):
    allowed_devices = ["lamp_01", "heater_01"]

    if device_id not in allowed_devices:
        return jsonify({
            "status": "error",
            "message": "Unknown or unauthorized device"
        }), 404

    if not request.is_json:
        return jsonify({
            "status": "error",
            "message": "JSON request required"
        }), 400

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "status": "error",
            "message": "Invalid JSON data"
        }), 400

    command = data.get("command")

    if command not in ["ON", "OFF"]:
        return jsonify({
            "status": "error",
            "message": "Command must be ON or OFF"
        }), 400

    if not MQTT_CONNECTED:
        return jsonify({
            "status": "error",
            "message": "MQTT broker is not connected"
        }), 503

    timestamp = current_timestamp()

    payload = {
        "device_id": device_id,
        "timestamp": timestamp,
        "command": command
    }

    topic = f"smarthome/devices/{device_id}/command"

    try:
        result = client.publish(
            topic,
            json.dumps(payload),
            qos=1
        )

        if result.rc != mqtt.MQTT_ERR_SUCCESS:
            return jsonify({
                "status": "error",
                "message": "Failed to publish command"
            }), 500

        with get_database_connection() as connection:
            connection.execute(
                """
                INSERT INTO commands
                (device_id, command, source, timestamp, status)
                VALUES (?, ?, ?, ?, ?)
                """,
                (device_id, command, "MANUAL", timestamp, "PUBLISHED")
            )

        log_event(
            "MANUAL_COMMAND",
            f"{command} command sent to {device_id}",
            device_id
        )

        return jsonify({
            "status": "success",
            "message": f"{command} command sent to {device_id}",
            "command": command
        })

    except Exception as error:
        return jsonify({
            "status": "error",
            "message": str(error)
        }), 500


# =====================================
# 9. PRESENCE / ABSENCE MODE
# =====================================

@app.route("/api/mode", methods=["GET", "POST"])
def home_mode():

    if request.method == "GET":
        try:
            with get_database_connection() as connection:
                row = connection.execute(
                    "SELECT value FROM settings WHERE key = ?",
                    ("home_mode",)
                ).fetchone()

            mode = row["value"] if row else "PRESENCE"

            return jsonify({
                "status": "success",
                "mode": mode
            })

        except sqlite3.Error as error:
            return jsonify({
                "status": "error",
                "message": str(error)
            }), 500

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "status": "error",
            "message": "Invalid JSON data"
        }), 400

    mode = data.get("mode")

    if mode not in ["PRESENCE", "ABSENCE"]:
        return jsonify({
            "status": "error",
            "message": "Mode must be PRESENCE or ABSENCE"
        }), 400

    try:
        with get_database_connection() as connection:
            connection.execute(
                """
                INSERT INTO settings (key, value)
                VALUES (?, ?)
                ON CONFLICT(key)
                DO UPDATE SET value = excluded.value
                """,
                ("home_mode", mode)
            )

        log_event(
            "MODE_CHANGED",
            f"Home mode changed to {mode}"
        )

        return jsonify({
            "status": "success",
            "mode": mode,
            "message": f"Home mode changed to {mode}"
        })

    except sqlite3.Error as error:
        return jsonify({
            "status": "error",
            "message": str(error)
        }), 500


# =====================================
# 10. EVENTS HISTORY
# =====================================

@app.route("/api/events")
def get_events():
    try:
        with get_database_connection() as connection:
            rows = connection.execute(
                """
                SELECT event_type, message, device_id, severity, timestamp
                FROM events
                ORDER BY id DESC
                LIMIT 20
                """
            ).fetchall()

        events = [dict(row) for row in rows]

        return jsonify({
            "status": "success",
            "events": events
        })

    except sqlite3.Error as error:
        return jsonify({
            "status": "error",
            "message": str(error)
        }), 500


# =====================================
# 11. START FLASK APPLICATION
# =====================================

if __name__ == "__main__":
    print("Starting Smart Home Flask Backend...")

    try:
        if os.getenv("MQTT_USERNAME") and os.getenv("MQTT_PASSWORD"):
            client.username_pw_set(
                os.getenv("MQTT_USERNAME"),
                os.getenv("MQTT_PASSWORD")
            )

        client.connect(MQTT_BROKER, MQTT_PORT, 60)
        client.loop_start()

    except Exception as error:
        print("Could not connect to MQTT Broker:", error)

    try:
        app.run(
            host="0.0.0.0",
            port=5000,
            debug=False
        )

    finally:
        client.loop_stop()
        client.disconnect()
