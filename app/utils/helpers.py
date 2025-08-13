import sys
import os
import datetime as dt
from utils.blockchain import LinkedListBlockchain, Block
from typing import List, Optional
import rich.box as box
from rich.table import Table
from rich.console import Console
from rich.panel import Panel

console = Console()

def human_time(iso: str) -> str:
    try:
        return dt.datetime.fromisoformat(iso).astimezone().strftime("%Y-%m-%d %H:%M:%S")
    except Exception:
        return iso

def show_chain_table(chain: LinkedListBlockchain):
    table = Table(title="BitCampus - Expense Ledger", box=box.SIMPLE_HEAVY)
    table.add_column("#", justify="right")
    table.add_column("Time")
    table.add_column("Amount")
    table.add_column("Category")
    table.add_column("Description")
    table.add_column("Prev Hash (8)")
    table.add_column("Hash (8)")

    for b in chain.iter_blocks():
        table.add_row(
            str(b.index),
            human_time(b.timestamp),
            f"{b.amount:.2f}",
            b.category,
            b.description,
            b.previous_hash[:8],
            b.hash[:8]
        )
    console.print(table)
    console.print(Panel.fit(f"[bold]Balance:[/bold] {chain.balance():.2f} | [bold]Valid:[/bold] {chain.is_valid()}"))

def filter_blocks(
    chain: LinkedListBlockchain,
    start_date=None,
    end_date=None,
    category=None,
    min_amount=None,
    max_amount=None,
    text=None
) -> List[Block]:
    def in_range(b: Block) -> bool:
        ok = True
        if start_date:
            ok &= b.timestamp >= start_date
        if end_date:
            ok &= b.timestamp <= end_date
        if category:
            ok &= (b.category.lower() == category.lower())
        if min_amount is not None:
            ok &= (b.amount >= min_amount)
        if max_amount is not None:
            ok &= (b.amount <= max_amount)
        if text:
            t = text.lower()
            ok &= (t in b.description.lower() or t in b.category.lower())
        return bool(ok)

    return [b for b in chain.iter_blocks() if in_range(b)]
