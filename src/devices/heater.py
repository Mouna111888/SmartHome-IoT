import os

import json
import paho.mqtt.client as mqtt
from datetime import datetime, timezone

# Device identification
DEVICE_ID = "heater_01"

# MQTT configuration
BROKER = os.getenv("MQTT_BROKER", "localhost")
PORT = int(os.getenv("MQTT_PORT", "1883"))

COMMAND_TOPIC = "smarthome/devices/heater_01/command"
STATE_TOPIC = "smarthome/devices/heater_01/state"

# Initial heater state
heater_state = "OFF"


def publish_state(client):
    data = {
        "device_id": DEVICE_ID,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "state": heater_state
    }

    message = json.dumps(data)

    client.publish(STATE_TOPIC, message, qos=1)

    print("Heater state reported:", message)


def on_message(client, userdata, msg):
    global heater_state

    try:
        command = json.loads(msg.payload.decode("utf-8"))

        if command.get("command") == "ON":
            heater_state = "ON"

        elif command.get("command") == "OFF":
            heater_state = "OFF"

        else:
            print("Invalid command received")
            return

        print("Command executed:", heater_state)

        publish_state(client)

    except (json.JSONDecodeError, UnicodeDecodeError):
        print("Invalid JSON command received")


client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)

client.on_message = on_message

try:
    if os.getenv("MQTT_USERNAME") and os.getenv("MQTT_PASSWORD"):
        client.username_pw_set(
            os.getenv("MQTT_USERNAME"),
            os.getenv("MQTT_PASSWORD")
        )

    client.connect(BROKER, PORT, 60)

    client.subscribe(COMMAND_TOPIC, qos=1)

    print("Heater actuator connected to MQTT!")
    print("Waiting for commands...")

    client.loop_forever()

except KeyboardInterrupt:
    print("\nHeater actuator stopped.")

except Exception as error:
    print("MQTT error:", error)

finally:
    client.disconnect()
