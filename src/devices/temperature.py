import os

import json
import time
import random
import paho.mqtt.client as mqtt
from datetime import datetime, timezone

# Identifiant du capteur
DEVICE_ID = "temperature_01"

# Configuration MQTT
BROKER = os.getenv("MQTT_BROKER", "localhost")
PORT = int(os.getenv("MQTT_PORT", "1883"))
TOPIC = "smarthome/devices/temperature_01/telemetry"

# Création du client MQTT
client = mqtt.Client(
    mqtt.CallbackAPIVersion.VERSION2
)

# Connexion au broker
if os.getenv("MQTT_USERNAME") and os.getenv("MQTT_PASSWORD"):
    client.username_pw_set(
        os.getenv("MQTT_USERNAME"),
        os.getenv("MQTT_PASSWORD")
    )

client.connect(BROKER, PORT, 60)
client.loop_start()

print("Temperature sensor connected to MQTT!")

try:
    while True:
        temperature = round(random.uniform(18, 30), 2)

        data = {
            "device_id": DEVICE_ID,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "temperature": temperature
        }

        message = json.dumps(data)

        # Envoi du message vers MQTT
        client.publish(TOPIC, message, qos=1)

        print("Message sent:", message)

        time.sleep(5)

except KeyboardInterrupt:
    print("Temperature sensor stopped.")

finally:
    client.loop_stop()
    client.disconnect()
