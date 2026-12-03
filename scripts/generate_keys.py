"""Génère la paire de clés VAPID (pour les notifications push).

Usage : python scripts/generate_keys.py

- La clé PUBLIQUE est écrite automatiquement dans docs/config.js
- La clé PRIVÉE s'affiche : copie-la dans le secret GitHub VAPID_PRIVATE_KEY
  (ne la mets JAMAIS dans un fichier du dépôt).
"""
import base64
import pathlib
import re

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ec


def b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


key = ec.generate_private_key(ec.SECP256R1())
private_raw = key.private_numbers().private_value.to_bytes(32, "big")
public_raw = key.public_key().public_bytes(
    serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint
)
private_b64 = b64url(private_raw)
public_b64 = b64url(public_raw)

config = pathlib.Path(__file__).resolve().parent.parent / "docs" / "config.js"
text = config.read_text(encoding="utf-8")
text = re.sub(r'VAPID_PUBLIC_KEY:\s*"[^"]*"', f'VAPID_PUBLIC_KEY: "{public_b64}"', text)
config.write_text(text, encoding="utf-8")

print("✅ Clé publique écrite dans docs/config.js")
print()
print("🔐 Copie cette clé PRIVÉE dans le secret GitHub  VAPID_PRIVATE_KEY :")
print(private_b64)
