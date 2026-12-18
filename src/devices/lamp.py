import os

import json
import paho.mqtt.client as mqtt
from datetime import datetime, timezone

# Identifiant de l'actionneur
DEVICE_ID = "lamp_01"

# Configuration MQTT
BROKER = os.getenv("MQTT_BROKER", "localhost")
PORT = int(os.getenv("MQTT_PORT", "1883"))

COMMAND_TOPIC = "smarthome/devices/lamp_01/command"
STATE_TOPIC = "smarthome/devices/lamp_01/state"

# Etat initial de la lampe
lamp_state = "OFF"


# Publication de l'etat reel de la lampe
def publish_state(client):
    data = {
        "device_id": DEVICE_ID,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "state": lamp_state
    }

    message = json.dumps(data)
    client.publish(STATE_TOPIC, message, qos=1)

    print("Lamp state reported:", message)


# Reception des commandes MQTT
def on_message(client, userdata, msg):
    global lamp_state

    try:
        command = json.loads(msg.payload.decode())

        if command.get("command") == "ON":
            lamp_state = "ON"

        elif command.get("command") == "OFF":
            lamp_state = "OFF"

        else:
            print("Invalid command received")
            return

        print("Command executed:", lamp_state)

        # Retour de l'etat apres execution
        publish_state(client)

    except (json.JSONDecodeError, UnicodeDecodeError):
        print("Invalid JSON command received")


# Creation du client MQTT
client = mqtt.Client(
    mqtt.CallbackAPIVersion.VERSION2
)

client.on_message = on_message

try:
    if os.getenv("MQTT_USERNAME") and os.getenv("MQTT_PASSWORD"):
        client.username_pw_set(
            os.getenv("MQTT_USERNAME"),
            os.getenv("MQTT_PASSWORD")
        )

    client.connect(BROKER, PORT, 60)

    # Ecoute des commandes
    client.subscribe(COMMAND_TOPIC, qos=1)

    print("Lamp actuator connected to MQTT!")
    print("Waiting for commands...")

    client.loop_forever()

except KeyboardInterrupt:
    print("\nLamp actuator stopped.")

except Exception as error:
    print("MQTT error:", error)

finally:
    client.disconnect()
