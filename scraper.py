"""
scraper.py - Bank data loader for Armenian Bank Voice Agent

To add a new bank in the future:
1. Create a new folder or files in bank_data/ following the naming convention:
   bankname_credits.txt
   bankname_deposits.txt
   bankname_branches.txt
2. That's it - the loader picks them up automatically.

No code changes needed to add new banks.
"""

import os

# Bank display names - maps filename prefix to full bank name
# Add new banks here when you add new data files
BANK_NAMES = {
    "mellat": "Mellat Bank",
    "ameriabank": "Ameriabank",
    "inecobank": "Inecobank",
    # To add a new bank, just add a line like:
    # "acba": "ACBA Bank",
    # "ardshin": "Ardshinbank",
}

# Topic display names - maps filename suffix to topic label
TOPIC_NAMES = {
    "credits": "Credits and Loans",
    "deposits": "Deposits and Savings",
    "branches": "Branch Locations",
}

DATA_DIR = "bank_data"


def build_bank_context() -> str:
    """
    Loads all bank data txt files and builds a single context string.
    Files are grouped by bank for clarity.
    Automatically picks up any new bank files added to bank_data/ folder.
    """
    if not os.path.exists(DATA_DIR):
        raise FileNotFoundError(
            f"Bank data folder '{DATA_DIR}' not found. "
            "Please create it and add bank data txt files."
        )

    # Group files by bank prefix
    bank_files: dict[str, list[str]] = {}

    for filename in sorted(os.listdir(DATA_DIR)):
        if not filename.endswith(".txt"):
            continue
        parts = filename.replace(".txt", "").split("_", 1)
        if len(parts) < 2:
            continue
        bank_prefix = parts[0]
        if bank_prefix not in bank_files:
            bank_files[bank_prefix] = []
        bank_files[bank_prefix].append(filename)

    if not bank_files:
        raise ValueError(
            f"No txt files found in '{DATA_DIR}'. "
            "Please add bank data files."
        )

    all_sections = []

    for bank_prefix in sorted(bank_files.keys()):
        bank_name = BANK_NAMES.get(bank_prefix, bank_prefix.upper())
        bank_sections = [f"\n{'='*60}"]
        bank_sections.append(f"BANK: {bank_name}")
        bank_sections.append(f"{'='*60}\n")

        for filename in sorted(bank_files[bank_prefix]):
            topic_key = filename.replace(".txt", "").split("_", 1)[-1]
            topic_name = TOPIC_NAMES.get(topic_key, topic_key.upper())

            filepath = os.path.join(DATA_DIR, filename)
            text = open(filepath, encoding="utf-8").read().strip()

            bank_sections.append(f"--- {bank_name}: {topic_name} ---")
            bank_sections.append(text)
            bank_sections.append("")

        all_sections.append("\n".join(bank_sections))

    return "\n".join(all_sections)


def get_bank_list() -> list[str]:
    """Returns list of banks currently loaded."""
    if not os.path.exists(DATA_DIR):
        return []
    banks = set()
    for filename in os.listdir(DATA_DIR):
        if filename.endswith(".txt"):
            prefix = filename.split("_")[0]
            banks.add(BANK_NAMES.get(prefix, prefix))
    return sorted(list(banks))


if __name__ == "__main__":
    context = build_bank_context()
    banks = get_bank_list()
    print(f"Loaded banks: {', '.join(banks)}")
    print(f"Total context size: {len(context):,} characters")
    print("\nPreview (first 500 chars):")
    print(context[:500])