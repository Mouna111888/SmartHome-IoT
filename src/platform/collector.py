import os

import json
import sqlite3
from pathlib import Path
from datetime import datetime, timezone

import paho.mqtt.client as mqtt


# =====================================
# 1. PROJECT CONFIGURATION
# =====================================

BASE_DIR = Path(__file__).resolve().parents[2]
DB_PATH = BASE_DIR / "database" / "smarthome.db"

BROKER = os.getenv("MQTT_BROKER", "localhost")
PORT = int(os.getenv("MQTT_PORT", "1883"))

TOPICS = [
    ("smarthome/platform/telemetry", 1),
    ("smarthome/devices/+/state", 1)
]


# =====================================
# 2. DATABASE CONNECTION
# =====================================

def get_connection():
    connection = sqlite3.connect(DB_PATH)
    return connection


# =====================================
# 3. INITIALIZE DATABASE
# =====================================

def initialize_database():

    DB_PATH.parent.mkdir(parents=True, exist_ok=True)

    with get_connection() as connection:

        connection.execute("""
            CREATE TABLE IF NOT EXISTS device_messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                device_id TEXT NOT NULL,
                topic TEXT NOT NULL,
                timestamp TEXT NOT NULL,
                payload TEXT NOT NULL,
                received_at TEXT NOT NULL
            )
        """)

        connection.execute("""
            CREATE TABLE IF NOT EXISTS settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            )
        """)

        connection.execute("""
            INSERT OR IGNORE INTO settings (key, value)
            VALUES ('home_mode', 'PRESENCE')
        """)

        connection.execute("""
            CREATE TABLE IF NOT EXISTS commands (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                device_id TEXT NOT NULL,
                command TEXT NOT NULL,
                source TEXT NOT NULL,
                timestamp TEXT NOT NULL,
                status TEXT NOT NULL
            )
        """)

        connection.execute("""
            CREATE TABLE IF NOT EXISTS events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                event_type TEXT NOT NULL,
                message TEXT NOT NULL,
                device_id TEXT,
                severity TEXT NOT NULL,
                timestamp TEXT NOT NULL
            )
        """)

    print("SQLite database initialized!")
    print("Settings, commands and events tables ready.")


# =====================================
# 4. HOME MODE
# =====================================

def get_home_mode():

    with get_connection() as connection:

        row = connection.execute("""
            SELECT value
            FROM settings
            WHERE key = 'home_mode'
        """).fetchone()

    if row:
        return row[0]

    return "PRESENCE"


# =====================================
# 5. EVENT LOGGING
# =====================================

def log_event(event_type, message, device_id, severity="INFO"):

    timestamp = datetime.now(timezone.utc).isoformat()

    with get_connection() as connection:

        connection.execute("""
            INSERT INTO events
            (event_type, message, device_id, severity, timestamp)
            VALUES (?, ?, ?, ?, ?)
        """, (
            event_type,
            message,
            device_id,
            severity,
            timestamp
        ))

    print(f"EVENT: {event_type} - {message}")


# =====================================
# 6. COMMAND LOGGING
# =====================================

def log_command(device_id, command, source):

    timestamp = datetime.now(timezone.utc).isoformat()

    with get_connection() as connection:

        connection.execute("""
            INSERT INTO commands
            (device_id, command, source, timestamp, status)
            VALUES (?, ?, ?, ?, ?)
        """, (
            device_id,
            command,
            source,
            timestamp,
            "PUBLISHED"
        ))


# =====================================
# 7. SEND AUTOMATIC COMMAND
# =====================================

def send_automatic_command(client, device_id, command):

    payload = {
        "device_id": device_id,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "command": command
    }

    topic = f"smarthome/devices/{device_id}/command"

    try:

        result = client.publish(
            topic,
            json.dumps(payload),
            qos=1
        )

        if result.rc == mqtt.MQTT_ERR_SUCCESS:

            log_command(
                device_id,
                command,
                "AUTOMATION"
            )

            log_event(
                "AUTOMATIC_COMMAND",
                f"{device_id} automatically received {command}",
                device_id
            )

            print(f"Automatic command sent: {device_id} -> {command}")

        else:

            print("Failed to publish automatic command.")

            log_event(
                "COMMAND_FAILED",
                f"Could not send {command} to {device_id}",
                device_id,
                "ERROR"
            )

    except Exception as error:

        print("Automatic command error:", error)


# =====================================
# 8. GET LATEST REPORTED STATE
# =====================================

def get_latest_state(device_id):

    topic = f"smarthome/devices/{device_id}/state"

    with get_connection() as connection:

        row = connection.execute("""
            SELECT payload
            FROM device_messages
            WHERE device_id = ?
            AND topic = ?
            ORDER BY id DESC
            LIMIT 1
        """, (device_id, topic)).fetchone()

    if row:

        try:
            return json.loads(row[0]).get("state")

        except (json.JSONDecodeError, TypeError):
            return None

    return None


# =====================================
# 9. AUTOMATION: MOTION + PRESENCE
# =====================================

def check_motion_automation(client, data):

    mode = get_home_mode()

    motion_detected = data.get("motion_detected")

    if mode != "PRESENCE":
        return

    if motion_detected is not True:
        return

    lamp_state = get_latest_state("lamp_01")

    if lamp_state != "ON":

        print("Motion detected in PRESENCE mode!")

        send_automatic_command(
            client,
            "lamp_01",
            "ON"
        )


# =====================================
# 10. AUTOMATION: DOOR + ABSENCE
# =====================================

def check_door_automation(data):

    mode = get_home_mode()

    door_state = data.get("state")

    if mode != "ABSENCE":
        return

    if door_state != "OPEN":
        return

    # Check the previous door reading to avoid
    # generating the same alert every few seconds.

    with get_connection() as connection:

        row = connection.execute("""
            SELECT payload
            FROM device_messages
            WHERE device_id = 'door_01'
            AND topic = 'smarthome/platform/telemetry'
            ORDER BY id DESC
            LIMIT 1
        """).fetchone()

    previous_state = None

    if row:

        try:
            previous_state = json.loads(row[0]).get("state")

        except (json.JSONDecodeError, TypeError):
            previous_state = None

    if previous_state != "OPEN":

        log_event(
            "SECURITY_ALERT",
            "Door opened while home mode is ABSENCE!",
            "door_01",
            "WARNING"
        )

        print("SECURITY ALERT: Door opened while ABSENCE mode is active!")


# =====================================
# 11. MQTT CONNECTION
# =====================================

def on_connect(client, userdata, flags, reason_code, properties):

    if reason_code == 0:

        print("Connected to MQTT Broker!")

        client.subscribe(TOPICS)

        for topic, qos in TOPICS:
            print("Subscribed to:", topic)

    else:

        print("MQTT connection failed:", reason_code)


# =====================================
# 12. RECEIVE AND PROCESS MESSAGES
# =====================================

def on_message(client, userdata, msg):

    try:

        payload = msg.payload.decode("utf-8")
        data = json.loads(payload)

        if not isinstance(data, dict):
            raise ValueError("JSON message must be an object")

        device_id = data.get("device_id")
        timestamp = data.get("timestamp")

        if not device_id or not timestamp:
            raise ValueError("Missing device_id or timestamp")

        received_at = datetime.now(timezone.utc).isoformat()

        # Door automation must check the previous
        # reading before saving the current one.
        if device_id == "door_01" and msg.topic == "smarthome/platform/telemetry":
            check_door_automation(data)

        # Save the message in SQLite.
        with get_connection() as connection:

            connection.execute("""
                INSERT INTO device_messages
                (device_id, topic, timestamp, payload, received_at)
                VALUES (?, ?, ?, ?, ?)
            """, (
                device_id,
                msg.topic,
                timestamp,
                payload,
                received_at
            ))

        print(f"Message stored from {device_id}: {payload}")

        # Motion automation.
        if device_id == "motion_01" and msg.topic == "smarthome/platform/telemetry":

            check_motion_automation(client, data)

    except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as error:

        print("Invalid message received:", error)

    except sqlite3.Error as error:

        print("Database error:", error)

    except Exception as error:

        print("Message processing error:", error)


# =====================================
# 13. START COLLECTOR
# =====================================

initialize_database()

client = mqtt.Client(
    mqtt.CallbackAPIVersion.VERSION2,
    client_id="smarthome_collector"
)

client.on_connect = on_connect
client.on_message = on_message

try:
    if os.getenv("MQTT_USERNAME") and os.getenv("MQTT_PASSWORD"):
        client.username_pw_set(
            os.getenv("MQTT_USERNAME"),
            os.getenv("MQTT_PASSWORD")
        )

    client.connect(BROKER, PORT, 60)

    print("Smart Home Collector started...")
    print("Home mode:", get_home_mode())

    client.loop_forever()

except KeyboardInterrupt:

    print("\nCollector stopped.")

except Exception as error:

    print("Collector error:", error)

finally:

    client.disconnect()
