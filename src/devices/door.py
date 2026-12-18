
import json
import time
import random
from datetime import datetime, timezone

DEVICE_ID = "door_01"

while True:
    door_state = random.choice(["OPEN", "CLOSED"])

    data = {
        "device_id": DEVICE_ID,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "state": door_state
    }

    print(json.dumps(data, indent=4))

    time.sleep(5)
