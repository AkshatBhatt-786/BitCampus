from dataclasses import dataclass, field
from typing import Optional, Dict, Any, Iterable
import datetime as dt
import hashlib


@dataclass
class Block:
    index: int
    timestamp: str
    amount: float
    category: str
    description: str
    previous_hash: str
    hash: str = field(init=False)
    next: Optional["Block"] = field(default=None, repr=False)

    def __post_init__(self):
        self.hash = self.calculate_hash()

    def calculate_hash(self) -> str:
        payload = f"{self.index}|{self.timestamp}|{self.amount}|{self.category}|{self.description}|{self.previous_hash}"
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()
    
    def payload_dict(self) -> Dict[str, Any]:
        return {
            "timestamp": self.timestamp,
            "amount": self.amount,
            "category": self.category,
            "description": self.description
        }

class LinkedListBlockchain:

    def __init__(self):
        self.head: Optional["Block"] = None
        self.tail: Optional[Block] = None
        self._length: int = 0;

    def __len__(self):
        return self._length

    def create_genesis(self) -> Block:
        if self.head is not None:
            return self.head
        genesis = Block(
            index=0,
            timestamp=dt.datetime.now(dt.timezone.utc).isoformat(),
            amount=0.0,
            category="GENESIS",
            description="First Block",
            previous_hash="0"
        )
        self.head = self.tail = genesis
        self._length = 1
        return genesis
    
    def add_block(self, amount: float, category: str, desc: str) -> Block:
        if self.head is None:
            self.create_genesis()
        assert self.tail is not None
        block = Block(
            index=self.tail.index + 1,
            timestamp=dt.datetime.now(dt.timezone.utc).isoformat(),
            amount=amount,
            category=category,
            description=desc,
            previous_hash=self.tail.hash
        )
        self.tail.next = block
        self.tail = block
        self._length += 1
        return block
    
    def iter_blocks(self) -> Iterable[Block]:
        curr = self.head
        while curr is not None:
            yield curr
            curr = curr.next
    

    def is_valid(self) -> bool:
        prev: Optional[Block] = None
        for b in self.iter_blocks():
            if b.hash != b.calculate_hash():
                return False
            if prev is not None:  # ✅ Only check these for non-genesis blocks
                if b.previous_hash != prev.hash or b.index != prev.index + 1:
                    return False
            prev = b
        return True

    
    def balance(self) -> float:
        total = 0.0
        for b in self.iter_blocks():
            total += b.amount
        return total


