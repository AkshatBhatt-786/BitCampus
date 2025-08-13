# ─── Core Utilities ──────────────────────────────────────────────
import os
import sys
import json
import yaml
import base64
from datetime import datetime

# ─── Third-Party Libraries ───────────────────────────────────────
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.align import Align
from rich.padding import Padding
from rich.tree import Tree
from rich.traceback import install
import rich.box as rich_box
import questionary
import pwinput as pw
import pyfiglet

# ─── Project Modules ─────────────────────────────────────────────
from utils.blockchain import LinkedListBlockchain
from utils.helpers import show_chain_table, filter_blocks, human_time
from utils.EncryptionManager import EncryptionManager
from utils.StorageManager import StorageManager


DEFAULT_JSON = "budget.vault.json"
DEFAULT_YAML = "budget.vault.yaml"

console = Console()
install(console=console)

def print_header():
    ascii_art = pyfiglet.figlet_format("BITCAMPUS", font="slant")
    console.print(Panel.fit(f"[bold cyan]{ascii_art}[/bold cyan]\n[white]Blockchain Budget Ledger[/white]",
                            border_style="bright_blue", padding=(1, 2)))

def print_menu_title(title: str):
    console.rule(f"[bold green]{title}[/bold green]")

def open_or_create_vault():
    print_menu_title("Open/Create BudgetChain Vault")

    fmt = questionary.select(
        "Choose storage format:", choices=["json", "yaml"], default="json"
    ).ask()
    path_default = DEFAULT_JSON if fmt == "json" else DEFAULT_YAML
    path = questionary.text("Vault file path:", default=path_default).ask()

    new_file = not os.path.exists(path)

    if new_file:
        console.print(Panel.fit("[green]Creating new vault[/green]", border_style="green"))
        pwd = pw.pwinput("Create password: ")
        confirm = pw.pwinput("Confirm password: ")
        if pwd != confirm:
            console.print("[red]Passwords do not match.[/red]")
            sys.exit(1)
        enc = EncryptionManager(password=pwd)
        store = StorageManager(path, fmt, enc)
        chain = LinkedListBlockchain()
        chain.create_genesis()
        store.dump(chain)
        console.print(Panel.fit("[green]Vault created successfully![/green]", border_style="green"))
        return store, chain
    else:
        console.print(Panel.fit("[yellow]Opening existing vault[/yellow]", border_style="yellow"))
        # Load file to get salt first
        if fmt == "json":
            with open(path, "r", encoding="utf-8") as f:
                doc = json.load(f)
        else:
            with open(path, "r", encoding="utf-8") as f:
                doc = yaml.safe_load(f)
        salt_b64 = doc.get("kdf", {}).get("salt_b64")
        if not salt_b64:
            console.print("[red]Invalid vault: missing salt[/red]")
            sys.exit(1)
        salt = base64.b64decode(salt_b64)
        while True:
            pwd = pw.pwinput("Password: ")
            enc = EncryptionManager(password=pwd, salt=salt)
            store = StorageManager(path, fmt, enc)
            try:
                chain = store.load()
                break
            except ValueError as e:
                console.print(f"[red]{e}[/red]")
                retry = questionary.confirm("Try again?", default=True).ask()
                if not retry:
                    sys.exit(1)
        console.print(Panel.fit("[green]Vault opened successfully![/green]", border_style="green"))
        return store, chain

def add_entry(chain: LinkedListBlockchain):
    print_menu_title("Add Entry")
    amount = float(questionary.text("Amount (use negative for expense, positive for income):").ask())
    category = questionary.text("Category:").ask()
    description = questionary.text("Description:").ask()
    block = chain.add_block(amount, category, description)
    console.print(Panel.fit(f"[green]Added block #{block.index}[/green]", border_style="green"))

def list_entries(chain: LinkedListBlockchain):
    print_menu_title("All Entries")
    show_chain_table(chain)

def search_entries(chain: LinkedListBlockchain):
    print_menu_title("Search & Filter")
    sd = questionary.text("Start date (ISO) or blank:", default="").ask()
    ed = questionary.text("End date (ISO) or blank:", default="").ask()
    cat = questionary.text("Category (exact) or blank:", default="").ask()
    min_a = questionary.text("Min amount or blank:", default="").ask()
    max_a = questionary.text("Max amount or blank:", default="").ask()
    text = questionary.text("Search text or blank:", default="").ask()

    start_date = sd or None
    end_date = ed or None
    min_amount = float(min_a) if min_a.strip() else None
    max_amount = float(max_a) if max_a.strip() else None
    results = filter_blocks(chain, start_date, end_date, cat or None, min_amount, max_amount, text or None)

    if not results:
        console.print(Panel.fit("[yellow]No matching entries.[/yellow]", border_style="yellow"))
        return

    table = Table(title="Filtered Results", box=rich_box.SIMPLE_HEAVY)
    table.add_column("#", justify="right")
    table.add_column("Time")
    table.add_column("Amount")
    table.add_column("Category")
    table.add_column("Description")

    total = 0.0
    for b in results:
        table.add_row(str(b.index), human_time(b.timestamp), f"{b.amount:.2f}", b.category, b.description)
        total += b.amount
    console.print(table)
    console.print(Panel.fit(f"[bold]Subtotal:[/bold] {total:.2f} • [bold]{len(results)}[/bold] entries", border_style="cyan"))

def save_vault(store, chain: LinkedListBlockchain):
    store.dump(chain)
    console.print(Panel.fit("[green]Vault saved successfully.[/green]", border_style="green"))

def main():
    print_header()
    store, chain = open_or_create_vault()

    while True:
        console.print("\n")
        menu_tree = Tree("[bold blue]Main Menu[/bold blue]")
        menu_tree.add("Add entry")
        menu_tree.add("List all")
        menu_tree.add("Search / Filter")
        menu_tree.add("Validate chain")
        menu_tree.add("Save")
        menu_tree.add("Save & Exit")
        menu_tree.add("Exit (without save)")
        console.print(menu_tree)

        choice = questionary.select(
            "Choose action",
            choices=[
                "Add entry",
                "List all",
                "Search / Filter",
                "Validate chain",
                "Save",
                "Save & Exit",
                "Exit (without save)",
            ],
        ).ask()

        if choice == "Add entry":
            add_entry(chain)
        elif choice == "List all":
            list_entries(chain)
        elif choice == "Search / Filter":
            search_entries(chain)
        elif choice == "Validate chain":
            console.print(Panel.fit(f"Valid: {chain.is_valid()} | Balance: {chain.balance():.2f}", border_style="magenta"))
        elif choice == "Save":
            save_vault(store, chain)
        elif choice == "Save & Exit":
            save_vault(store, chain)
            break
        elif choice == "Exit (without save)":
            break

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        console.print("\n[red]Interrupted by user.[/red]")
        sys.exit(1)
