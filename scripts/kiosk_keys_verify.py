#!/usr/bin/env python3 

from pathlib import Path
from cryptography.fernet import Fernet

values = {}
for line in Path(".env").read_text().splitlines():
    if "=" in line and not line.lstrip().startswith("#"):
        key, value = line.split("=", 1)
        values[key.strip()] = value.strip()

for key in ("KIOSK_SESSION_SECRET", "KIOSK_TOKEN_ENCRYPTION_KEY"):
    print(f"{key}: {'PRESENT' if values.get(key) else 'MISSING'}")

try:
    Fernet(values["KIOSK_TOKEN_ENCRYPTION_KEY"].encode())
    print("Fernet encryption key: VALID")
except Exception:
    print("Fernet encryption key: INVALID")

