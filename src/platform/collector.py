
import json
import sqlite3
from pathlib import Path
from datetime import datetime, timezone

import paho.mqtt.client as mqtt


# Project paths
BASE_DIR = Path(__file__).resolve().parents[2]
DB_PATH = BASE_DIR / "database" / "smarthome.db"


# MQTT configuration
BROKER = "localhost"
PORT = 1883

TOPICS = [
    ("smarthome/devices/+/telemetry", 1),
    ("smarthome/devices/+/state", 1)
]


def initialize_database():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(DB_PATH) as connection:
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

    print("SQLite database initialized!")


def on_connect(client, userdata, flags, reason_code, properties):
    if reason_code == 0:
        print("Connected to MQTT Broker!")

        client.subscribe(TOPICS)

        for topic, qos in TOPICS:
            print("Subscribed to:", topic)

    else:
        print("MQTT connection failed:", reason_code)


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

        with sqlite3.connect(DB_PATH) as connection:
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

    except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as error:
        print("Invalid message received:", error)

    except sqlite3.Error as error:
        print("Database error:", error)


# Initialize database
initialize_database()


# Create MQTT client
client = mqtt.Client(
    mqtt.CallbackAPIVersion.VERSION2,
    client_id="smarthome_collector"
)

client.on_connect = on_connect
client.on_message = on_message


# Connect to MQTT Broker
try:
    client.connect(BROKER, PORT, 60)

    print("Smart Home Collector started...")

    client.loop_forever()

except KeyboardInterrupt:
    print("\nCollector stopped.")

except Exception as error:
    print("Collector error:", error)

finally:
    client.disconnect()
