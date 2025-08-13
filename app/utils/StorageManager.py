from utils import EncryptionManager
from utils import blockchain as bc
import datetime as dt
import base64
import json
import os
import sys
import yaml

class StorageManager:
    def __init__(self, path: str, fmt: str, enc: EncryptionManager.EncryptionManager):
        self.path = path
        self.fmt = fmt.lower()
        self.enc = enc

        if self.fmt not in {"json", "yaml"}:
            raise ValueError("fmt must be 'json' or 'yaml'")
    
    def dump(self, chain):
        encrypted_blocks = []
        for b in chain.iter_blocks():
            payload_enc = self.enc.encrypt_obj(b.payload_dict())
            encrypted_blocks.append(
                {
                    "index": b.index,
                    "previous_hash": b.previous_hash,
                    "hash": b.hash,
                    "payload": payload_enc
                }
            )
            doc = {
                "version": 1,
                "kdf": {
                    "algo": "PBKDF2HMAC-SHA256",
                    "iterations": self.enc.iterations,
                    "salt_b64": base64.b64encode(self.enc.salt).decode("utf-8")
                },
                "blocks": encrypted_blocks
            }
            if self.fmt == "json":
                with open(self.path, "w", encoding="utf-8") as f:
                    json.dump(doc, f, indent=2, ensure_ascii=False)
            else:
                with open(self.path, "w", encoding="utf-8") as f:
                    yaml.safe_dump(doc, f, sort_keys=False, allow_unicode=True)

    def load(self) -> bc.LinkedListBlockchain:
        if not os.path.exists(self.path):
            raise FileNotFoundError(self.path)
        if self.fmt == "json":
            with open(self.path, "r", encoding="utf-8") as f:
                doc = json.load(f)
        else:
            with open(self.path, "r", encoding="utf-8") as f:
                doc = yaml.safe_load(f)
            
        salt_b64 = doc.get("kdf", {}).get("salt_b64")
        if not salt_b64:
            raise ValueError("Vault missing KDF salt")
        salt = base64.b64decode(salt_b64)
        if salt != self.enc.salt:
            raise ValueError("Encryption salt mismatch. Reopen vault with correct salt.")
    
        chain = bc.LinkedListBlockchain()
        head_b = None
        prev = None
        for item in doc.get("blocks", []):
            payload = self.enc.decrypt_obj(item["payload"]) if item.get("payload") else {}
            b = bc.Block(
                index=int(item["index"]),
                timestamp=payload.get("timestamp", dt.datetime.now(dt.timezone.utc).isoformat()),
                amount=float(payload.get("amount", 0.0)),
                category=str(payload.get("category", "")),
                description=str(payload.get("description", "")),
                previous_hash=item["previous_hash"]
            )
            if b.hash != item["hash"]:
                raise ValueError("Integrity error: Hash mismatch in stored block")
            if head_b is None:
                head_b = b
                chain.head = chain.tail = b
                chain._length = 1
            else:
                assert chain.tail is not None
                chain.tail.next = b
                chain.tail = b
                chain._length += 1
            
            prev = b
        return chain

