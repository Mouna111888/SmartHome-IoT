import os

import json
from datetime import datetime, timezone

import paho.mqtt.client as mqtt


# MQTT Configuration
BROKER = os.getenv("MQTT_BROKER", "localhost")
PORT = int(os.getenv("MQTT_PORT", "1883"))

# Topics
INPUT_TOPIC = "smarthome/devices/+/telemetry"
OUTPUT_TOPIC = "smarthome/platform/telemetry"


def on_connect(client, userdata, flags, reason_code, properties):
    if reason_code == 0:
        print("Gateway connected to MQTT Broker!")

        client.subscribe(INPUT_TOPIC, qos=1)

        print("Gateway subscribed to:", INPUT_TOPIC)

    else:
        print("Gateway connection failed:", reason_code)


def on_message(client, userdata, msg):
    try:
        # Decode incoming message
        payload = msg.payload.decode("utf-8")

        # Convert JSON into Python dictionary
        data = json.loads(payload)

        if not isinstance(data, dict):
            raise ValueError("Message must be a JSON object")

        # Validate required fields
        device_id = data.get("device_id")
        timestamp = data.get("timestamp")

        if not device_id or not timestamp:
            raise ValueError("Missing device_id or timestamp")

        # Add Edge processing information
        data["gateway_received_at"] = datetime.now(
            timezone.utc
        ).isoformat()

        # Convert processed data back to JSON
        processed_message = json.dumps(data)

        # Forward message to the platform
        result = client.publish(
            OUTPUT_TOPIC,
            processed_message,
            qos=1
        )

        if result.rc == mqtt.MQTT_ERR_SUCCESS:
            print(f"Message processed from {device_id}")
            print("Forwarded to:", OUTPUT_TOPIC)
            print("Data:", processed_message)

        else:
            print("Message forwarding failed:", result.rc)

    except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as error:
        print("Invalid message received by Gateway:", error)


# Create MQTT client
client = mqtt.Client(
    mqtt.CallbackAPIVersion.VERSION2,
    client_id="smarthome_gateway"
)

client.on_connect = on_connect
client.on_message = on_message


# Start Gateway
try:
    if os.getenv("MQTT_USERNAME") and os.getenv("MQTT_PASSWORD"):
        client.username_pw_set(
            os.getenv("MQTT_USERNAME"),
            os.getenv("MQTT_PASSWORD")
        )

    client.connect(BROKER, PORT, 60)

    print("Smart Home Gateway started...")

    client.loop_forever()

except KeyboardInterrupt:
    print("\nGateway stopped.")

except Exception as error:
    print("Gateway error:", error)

finally:
    client.disconnect()
