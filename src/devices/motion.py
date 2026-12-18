
import json
import time
import random
from datetime import datetime, timezone

DEVICE_ID = "motion_01"

while True:
    motion = random.choice([True, False])

    data = {
        "device_id": DEVICE_ID,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "motion_detected": motion
    }

    print(json.dumps(data, indent=4))

    time.sleep(5)
