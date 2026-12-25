#!/usr/bin/env python3 

from pathlib import Path
import secrets
from cryptography.fernet import Fernet

env_path = Path(".env")

if not env_path.exists():
    raise SystemExit("ERROR: .env does not exist")

session_secret = secrets.token_urlsafe(48)
encryption_key = Fernet.generate_key().decode()

updates = {
    "KIOSK_SESSION_SECRET": session_secret,
    "KIOSK_TOKEN_ENCRYPTION_KEY": encryption_key,
}

lines = env_path.read_text().splitlines()
found = set()
output = []

for line in lines:
    stripped = line.strip()
    if "=" in stripped and not stripped.startswith("#"):
        key = stripped.split("=", 1)[0].strip()
        if key in updates:
            output.append(f"{key}={updates[key]}")
            found.add(key)
            continue
    output.append(line)

for key, value in updates.items():
    if key not in found:
        output.append(f"{key}={value}")

env_path.write_text("\n".join(output) + "\n")
env_path.chmod(0o600)

print("Updated both security keys in .env")
print("File permissions set to owner-only")

