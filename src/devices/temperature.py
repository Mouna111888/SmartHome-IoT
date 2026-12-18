
import json
import time
import random
from datetime import datetime, timezone

import paho.mqtt.client as mqtt

# Configuration du capteur
DEVICE_ID = "temperature_01"

# Configuration MQTT
BROKER = "localhost"
PORT = 1883
TOPIC = "smarthome/devices/temperature_01/telemetry"

# Creation du client MQTT
client = mqtt.Client(
    mqtt.CallbackAPIVersion.VERSION2,
    client_id=DEVICE_ID
)

try:
    # Connexion au broker
    client.connect(BROKER, PORT, 60)
    client.loop_start()

    print("Temperature sensor started...")
    print("Connected to MQTT broker")

    while True:
        # Generation de la temperature
        temperature = round(random.uniform(18, 30), 2)

        # Creation du message JSON
        data = {
            "device_id": DEVICE_ID,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "temperature": temperature
        }

        # Conversion en JSON
        message = json.dumps(data)

        # Publication MQTT
        result = client.publish(TOPIC, message)

        if result.rc == mqtt.MQTT_ERR_SUCCESS:
            print("Message sent:", message)
        else:
            print("Error publishing message")

        time.sleep(5)

except KeyboardInterrupt:
    print("\nTemperature sensor stopped.")

except Exception as error:
    print("Error:", error)

finally:
    client.loop_stop()
    client.disconnect()
