from pathlib import Path
from datetime import date
import argparse
import posixpath
import re
import subprocess

import yaml

# Config
ROOT_DIR = Path(__file__).resolve().parent.parent

ORDER_FILE = ROOT_DIR / "docs" / "guide-order.yaml"
METADATA_FILE = ROOT_DIR / "docs" / "metadata.yaml"
TEMPLATE_FILE = ROOT_DIR / "docs" / "template.typ"

OUTPUT_DIR = ROOT_DIR / "output"

GUIDE_FILENAME = "can_guide.md"

VARIANT_GUIDES = {
    "arch": "can_guide_arch.md",
    "urc": "can_guide_urc.md",
}


# Discover shared CAN guides
def discover_guides():
    """Find all shared can_guide.md files in the repository."""

    guides = []

    for path in ROOT_DIR.rglob(GUIDE_FILENAME):
        relative_path = path.relative_to(ROOT_DIR)

        # Ignore generated output and Git internals.
        if "output" in relative_path.parts or ".git" in relative_path.parts:
            continue

        guides.append(relative_path.as_posix())

    return sorted(guides)


# Discover variant-specific guide
def discover_variant_guides(variants):
    """Find the additional Markdown guides for the selected variants."""

    guides = []

    for variant in variants:
        filename = VARIANT_GUIDES[variant]
        matches = []

        for path in ROOT_DIR.rglob(filename):
            relative_path = path.relative_to(ROOT_DIR)

            if "output" in relative_path.parts or ".git" in relative_path.parts:
                continue

            matches.append(relative_path.as_posix())

        if not matches:
            raise FileNotFoundError(
                f"No {filename} found for the '{variant}' variant."
            )

        if len(matches) > 1:
            raise ValueError(
                f"Multiple {filename} files found:\n"
                + "\n".join(matches)
                + "\nExpected exactly one."
            )

        guides.append(matches[0])

    return guides


# Synchronise shared guide ordering
def synchronise_guide_order(discovered_guides):
    """
    Synchronise guide-order.yaml with discovered shared guides.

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
            allow_unicode=True,
        )

    print(f"Shared guide ordering synchronised: {len(ordered_guides)} guides.")
    print(f"New guides added: {len(new_guides)}")

    return ordered_guides


# Rebase image paths
def rebase_image_paths(markdown, guide_path):
    """Rebase Markdown image paths relative to the repository root."""

    guide_directory = Path(guide_path).parent.as_posix()

    pattern = re.compile(r'(!\[[^\]]*\]\()([^\s)]+)([^)]*\))')

    def replace_path(match):
        image_path = match.group(2)

        # Leave absolute URLs and absolute paths unchanged.
        if image_path.startswith(("http://", "https://", "data:", "/", "#")):
            return match.group(0)

        # Convert guide-relative paths into repository-relative paths.
        image_path = image_path.removeprefix("./")

        image_path = posixpath.normpath(
            posixpath.join(guide_directory, image_path)
        )

        return f"{match.group(1)}{image_path}{match.group(3)}"

    return pattern.sub(replace_path, markdown)

# Collate guides
def collate_guides(ordered_guides, variant_guides, output_md):
    """Combine shared guides and selected variant-specific guides."""

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    # Shared guides always come first, followed by selected variants.
    all_guides = ordered_guides + variant_guides

    with output_md.open("w", encoding="utf-8") as master:
        master.write("# CAN Reference\n\n")

        for guide_path in all_guides:
            guide = ROOT_DIR / guide_path

            if not guide.is_file():
                raise FileNotFoundError(f"Missing CAN guide: {guide_path}")

            print(f"Adding: {guide_path}")

            markdown = guide.read_text(encoding="utf-8")

            # Rebase image paths for the combined document.
            markdown = rebase_image_paths(markdown, guide_path)

            master.write(f"\n<!-- Source: {guide_path} -->\n\n")
            master.write(markdown)

            master.write("\n\n```{=typst}\n#pagebreak()\n```\n\n")

    print(f"Collated {len(all_guides)} guides.")
    print(f"Markdown output: {output_md}")

    return all_guides

# Generate PDF using Pandoc and Typst
def generate_pdf(output_md, output_pdf):
    """Convert the collated Markdown document into a PDF."""

    build_date = date.today().isoformat()

    command = [
        "pandoc",
        str(output_md),
        "--metadata-file", str(METADATA_FILE),
        "--metadata", f"date={build_date}",
        "--template", str(TEMPLATE_FILE),
        "--pdf-engine=typst",
        "--resource-path", str(ROOT_DIR),
        "--toc",
        "-o", str(output_pdf),
    ]

    subprocess.run(command, check=True)

    print(f"PDF generated: {output_pdf}")

# ---------------------------------------------------------------------------- #
#                                     Main                                     #
# ---------------------------------------------------------------------------- #
def main():
    parser = argparse.ArgumentParser(
        description="Build the CAN Reference documentation."
    )

    variant_group = parser.add_mutually_exclusive_group()

    variant_group.add_argument(
        "--arch",
        action="store_true",
        help="Build the ARCH documentation only."
    )

    variant_group.add_argument(
        "--urc",
        action="store_true",
        help="Build the URC documentation only."
    )

    args = parser.parse_args()

    # No argument means include both variants.
    if args.arch:
        variants = ["arch"]
    elif args.urc:
        variants = ["urc"]
    else:
        variants = ["arch", "urc"]

    variant_guides = discover_variant_guides(variants)

    variant_name = (
        variants[0].upper()
        if len(variants) == 1
        else "ALL"
    )

    print(f"\nBuilding CAN Reference: {variant_name}\n")

    # Discover and synchronise common guides.
    discovered_guides = discover_guides()
    ordered_guides = synchronise_guide_order(discovered_guides)

    print(f"Shared guides: {len(ordered_guides)}")

    for guide in variant_guides:
        print(f"Variant guide: {guide}")

    # Generate output filenames.
    output_md = OUTPUT_DIR / f"CAN_Reference_{variant_name}.md"
    output_pdf = OUTPUT_DIR / f"CAN_Reference_{variant_name}.pdf"

    # Collate shared and variant-specific guides.
    collate_guides(
        ordered_guides,
        variant_guides,
        output_md
    )

    # Compile PDF.
    generate_pdf(output_md, output_pdf)

    print(f"\n{variant_name} documentation build completed successfully.\n")


if __name__ == "__main__":
    main()
