from pathlib import Path
from datetime import date
import subprocess
import yaml
import re
import posixpath

# ---------------------------------- Configs --------------------------------- #
ROOT_DIR = Path(__file__).resolve().parent.parent

ORDER_FILE = ROOT_DIR / "docs" / "guide-order.yaml"
METADATA_FILE = ROOT_DIR / "docs" / "metadata.yaml"
TEMPLATE_FILE = ROOT_DIR / "docs" / "template.typ"

OUTPUT_DIR = ROOT_DIR / "output"
OUTPUT_MD = OUTPUT_DIR / "CAN_Reference.md"
OUTPUT_PDF = OUTPUT_DIR / "CAN_Reference.pdf"

GUIDE_FILENAME = "can_guide.md"

# ---------------------------- Discover CAN Guides --------------------------- #
def discover_guides():
    """Find all can_guide.md files in the repository."""

    guides = []

    for path in ROOT_DIR.rglob(GUIDE_FILENAME):
        relative_path = path.relative_to(ROOT_DIR)

        # Ignore generated output and Git internals.
        if "output" in relative_path.parts or ".git" in relative_path.parts:
            continue

        guides.append(relative_path.as_posix())

    return sorted(guides)


# ------------------- Synchronise with current known guides ------------------ #
def synchronise_guide_order(discovered_guides):
    """
    Synchronise guide-order.yaml with discovered guides.

    - Preserve the order of existing guides.
    - Remove guides that no longer exist.
    - Append newly discovered guides alphabetically.
    - Reject duplicate entries.
    """

    if ORDER_FILE.exists():
        with ORDER_FILE.open("r", encoding="utf-8") as file:
            config = yaml.safe_load(file) or {}

        if not isinstance(config, dict):
            raise ValueError("Guide order YAML must contain a mapping.")

        ordered_guides = config.get("guides", [])

        if not isinstance(ordered_guides, list):
            raise ValueError("'guides' must be a YAML list.")

    else:
        ordered_guides = []

    # Validate existing entries.
    if any(not isinstance(guide, str) for guide in ordered_guides):
        raise ValueError("Every guide entry must be a string.")

    if len(ordered_guides) != len(set(ordered_guides)):
        raise ValueError("Duplicate guides found in guide-order.yaml.")

    # Keep only guides that still exist.
    discovered_set = set(discovered_guides)

    ordered_guides = [
        guide for guide in ordered_guides
        if guide in discovered_set
    ]

    # Append newly discovered guides.
    existing_set = set(ordered_guides)

    new_guides = [
        guide for guide in discovered_guides
        if guide not in existing_set
    ]

    ordered_guides.extend(new_guides)

    # Save updated ordering.
    ORDER_FILE.parent.mkdir(parents=True, exist_ok=True)

    with ORDER_FILE.open("w", encoding="utf-8") as file:
        yaml.safe_dump(
            {"guides": ordered_guides},
            file,
            sort_keys=False,
            allow_unicode=True
        )

    print(f"Guide ordering synchronised: {len(ordered_guides)} guides.")
    print(f"New guides added: {len(new_guides)}")

    return ordered_guides

def rebase_image_paths(markdown, guide_path):
    """Rebase image paths relative to the repository root."""

    guide_directory = Path(guide_path).parent.as_posix()

    pattern = re.compile(r'(!\[[^\]]*\]\()([^\s)]+)([^)]*\))')

    def replace_path(match):
        image_path = match.group(2)

        # Leave absolute URLs and absolute paths unchanged.
        if image_path.startswith(("http://", "https://", "data:", "/", "#")):
            return match.group(0)

        # Convert the guide-relative path into a repository-relative path.
        image_path = image_path.removeprefix("./")
        image_path = posixpath.normpath(
            posixpath.join(guide_directory, image_path)
        )

        return f"{match.group(1)}{image_path}{match.group(3)}"

    return pattern.sub(replace_path, markdown)



# ------------------------ collate guide into one doc ------------------------ #
def collate_guides(ordered_guides):
    """Combine guides according to the configured ordering."""

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    with OUTPUT_MD.open("w", encoding="utf-8") as master:
        master.write("# CAN Reference\n\n")

        for guide_path in ordered_guides:
            guide = ROOT_DIR / guide_path

            if not guide.is_file():
                raise FileNotFoundError(f"Missing CAN guide: {guide_path}")

            print(f"Adding: {guide_path}")

            markdown = guide.read_text(encoding="utf-8")

            # Rebase image paths for the combined master document.
            markdown = rebase_image_paths(markdown, guide_path)

            master.write(f"\n<!-- Source: {guide_path} -->\n\n")
            master.write(markdown)
            master.write("\n\n```{=typst}\n#pagebreak()\n```\n\n")

    print(f"Collated {len(ordered_guides)} guides.")
    print(f"Markdown output: {OUTPUT_MD}")

# --------------------- Generate PDF using Pandoc & Typst -------------------- #
def generate_pdf():
    """Convert the collated Markdown document into a PDF."""

    build_date = date.today().isoformat()

    command = [
        "pandoc",
        str(OUTPUT_MD),
        "--metadata-file", str(METADATA_FILE),
        "--metadata", f"date={build_date}",
        "--template", str(TEMPLATE_FILE),
        "--pdf-engine=typst",
        "--resource-path", str(ROOT_DIR),
        "--toc",
        "-o", str(OUTPUT_PDF)
    ]

    subprocess.run(command, check=True)

    print(f"PDF generated: {OUTPUT_PDF}")

# ---------------------------------------------------------------------------- #
#                                     Main                                     #
# ---------------------------------------------------------------------------- #
def main():
    discovered_guides = discover_guides()
    ordered_guides = synchronise_guide_order(discovered_guides)
    collate_guides(ordered_guides)
    generate_pdf()

if __name__ == "__main__":
    main()