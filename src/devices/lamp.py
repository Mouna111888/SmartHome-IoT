
import json
import time
from datetime import datetime, timezone

DEVICE_ID = "lamp_01"

lamp_state = "OFF"

while True:
    data = {
        "device_id": DEVICE_ID,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "state": lamp_state
    }

    print(json.dumps(data, indent=4))

    time.sleep(5)
