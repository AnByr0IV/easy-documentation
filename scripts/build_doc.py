from pathlib import Path

# Repository root (parent of scripts/)
ROOT_DIR = Path(__file__).resolve().parent.parent

# Input and output directories
OUTPUT_DIR = ROOT_DIR / "output"
OUTPUT_FILE = OUTPUT_DIR / "CAN_Reference.md"

# Discover all CAN guides
guide_files = sorted(ROOT_DIR.rglob("can_guide.md"))

# Create "/output" directory if it doesn't exist
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# Collate docs
with OUTPUT_FILE.open("w", encoding="utf-8") as master:
    master.write("# CAN Reference\n\n")

    for guide in guide_files:
        relative_path = guide.relative_to(ROOT_DIR)

        master.write(f"\n<!-- Source: {relative_path} -->\n\n")
        master.write(guide.read_text(encoding="utf-8"))
        master.write("\n\n---\n\n")

print(f"Collated {len(guide_files)} CAN guides.")
print(f"Output: {OUTPUT_FILE}")