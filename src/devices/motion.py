import json
import time
import random
import paho.mqtt.client as mqtt
from datetime import datetime, timezone

DEVICE_ID = "motion_01"

BROKER = "localhost"
PORT = 1883
TOPIC = "smarthome/devices/motion_01/telemetry"

client = mqtt.Client(
    mqtt.CallbackAPIVersion.VERSION2
)

client.connect(BROKER, PORT, 60)
client.loop_start()

print("Motion sensor connected to MQTT!")

try:
    while True:
        motion = random.choice([True, False])

        data = {
            "device_id": DEVICE_ID,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "motion_detected": motion
        }

        message = json.dumps(data)

        client.publish(TOPIC, message, qos=1)

        print("Message sent:", message)

        time.sleep(5)

except KeyboardInterrupt:
    print("Motion sensor stopped.")

finally:
    client.loop_stop()
    client.disconnect()
