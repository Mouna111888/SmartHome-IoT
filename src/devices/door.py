
import json
import time
import random
import paho.mqtt.client as mqtt
from datetime import datetime, timezone

# Identifiant du capteur
DEVICE_ID = "door_01"

# Configuration MQTT
BROKER = "localhost"
PORT = 1883
TOPIC = "smarthome/devices/door_01/telemetry"

# Creation du client MQTT
client = mqtt.Client(
    mqtt.CallbackAPIVersion.VERSION2
)

# Connexion au broker
client.connect(BROKER, PORT, 60)
client.loop_start()

print("Door sensor connected to MQTT!")

try:
    while True:
        # Simulation de l'etat de la porte
        door_state = random.choice(["OPEN", "CLOSED"])

        # Creation du message JSON
        data = {
            "device_id": DEVICE_ID,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "state": door_state
        }

        message = json.dumps(data)

        # Envoi du message vers MQTT
        client.publish(TOPIC, message, qos=1)

        print("Message sent:", message)

        time.sleep(5)

except KeyboardInterrupt:
    print("Door sensor stopped.")

finally:
    client.loop_stop()
    client.disconnect()
