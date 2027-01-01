from pathlib import Path
from datetime import date
import argparse
import posixpath
import re
import subprocess
import os

import yaml

# Config
ROOT_DIR = Path(__file__).resolve().parent.parent

ORDER_FILE = ROOT_DIR / "docs" / "guide-order.yaml"
METADATA_FILE = ROOT_DIR / "docs" / "metadata.yaml"
TEMPLATE_FILE = ROOT_DIR / "docs" / "template.typ"

OUTPUT_DIR = ROOT_DIR / "output"

GUIDE_FILENAMES = {
    "can_guide.md": "common",
    "can_guide_arch.md": "arch",
    "can_guide_urc.md": "urc",
}

EXCLUDED_DIRS = {
    ".git",
    ".venv",
    "venv",
    "__pycache__",
    "nbproject",
    "mcc_generated_files",
    ".vscode",
    "cmake",
    "_build",
    "build",
    "dist",
    "CMakeFiles",
    "queuelogs",
    "logs",
    "binary_dumps",
    "output",
    "node_modules",
    "target",
    "vendor",
    "dotfiles",
}

# Discover guides
def discover_guides():
    """Find all recognised guide files in the repository."""

    discovered = {}

    for filename, variant in GUIDE_FILENAMES.items():
        for guide in ROOT_DIR.rglob(filename):

            # Ignore guides inside excluded or hidden directories.
            relative_path = guide.relative_to(ROOT_DIR)

            if any(
                part.startswith(".") or part in EXCLUDED_DIRS
                for part in relative_path.parts
            ):
                continue

            project_dir = relative_path.parent.as_posix()

            discovered.setdefault(project_dir, {})[variant] = (
                relative_path.as_posix()
            )

    return discovered

# Synchronise guide-order.yaml
def sync_guide_order():
    """
    Discover guides and add any missing entries to guide-order.yaml.

    Existing project names and ordering are preserved.
    New projects are appended in alphabetical directory order.
    """

    if ORDER_FILE.is_file():
        with ORDER_FILE.open("r", encoding="utf-8") as file:
            config = yaml.safe_load(file) or {}
    else:
        config = {}

    if not isinstance(config, dict):
        raise ValueError("Guide configuration must be a YAML mapping.")

    projects = config.setdefault("projects", [])

    if not isinstance(projects, list):
        raise ValueError("'projects' must be a YAML list.")

    discovered = discover_guides()

    # Map existing project directories to their YAML entries.
    project_lookup = {}

    for project in projects:
        if not isinstance(project, dict):
            raise ValueError("Every project must be a YAML mapping.")

        if not isinstance(project.get("name"), str):
            raise ValueError("Every project must have a valid name.")

        for variant in GUIDE_FILENAMES.values():
            guide_path = project.get(variant)

            if guide_path is None:
                continue

            if not isinstance(guide_path, str):
                raise ValueError(
                    f"Invalid '{variant}' guide for {project['name']}."
                )

            project_dir = Path(guide_path).parent.as_posix()

            existing = project_lookup.get(project_dir)

            if existing is not None and existing is not project:
                raise ValueError(
                    f"Multiple YAML projects refer to directory: "
                    f"{project_dir}"
                )

            project_lookup[project_dir] = project

    # Add discovered guides to their corresponding projects.
    additions = []

    for project_dir in sorted(discovered):
        guides = discovered[project_dir]

        project = project_lookup.get(project_dir)

        if project is None:
            directory_name = Path(project_dir).name

            project_name = directory_name.replace("_", " ").replace(
                "-", " "
            ).title()

            project = {"name": project_name}
            projects.append(project)
            project_lookup[project_dir] = project

            additions.append(f"New project: {project_name}")

        for variant in ("common", "arch", "urc"):
            guide_path = guides.get(variant)

            if guide_path is None:
                continue

            configured_path = project.get(variant)

            if configured_path is None:
                project[variant] = guide_path
                additions.append(f"Added {variant}: {guide_path}")

            elif configured_path != guide_path:
                raise ValueError(
                    f"Conflicting '{variant}' guides for "
                    f"{project['name']}:\n"
                    f"  YAML: {configured_path}\n"
                    f"  Found: {guide_path}"
                )

    # Save the synchronised configuration.
    ORDER_FILE.parent.mkdir(parents=True, exist_ok=True)

    with ORDER_FILE.open("w", encoding="utf-8") as file:
        yaml.safe_dump(
            config,
            file,
            sort_keys=False,
            allow_unicode=True,
        )

    if additions:
        print("\nGuide configuration updated:")
        for addition in additions:
            print(f"  + {addition}")
    else:
        print("\nGuide configuration already up to date.")

    return projects

# Validate project configuration
def load_projects():
    """Validate the synchronised project configuration."""

    projects = sync_guide_order()

    seen_paths = set()

    for project in projects:
        if not any(
            project.get(variant)
            for variant in ("common", "arch", "urc")
        ):
            raise ValueError(
                f"Project '{project['name']}' has no configured guides."
            )

        for variant in ("common", "arch", "urc"):
            guide_path = project.get(variant)

            if guide_path is None:
                continue

            if guide_path in seen_paths:
                raise ValueError(
                    f"Guide assigned more than once: {guide_path}"
                )

            seen_paths.add(guide_path)

            guide = ROOT_DIR / guide_path

            if not guide.is_file():
                raise FileNotFoundError(
                    f"Missing guide for {project['name']}: {guide_path}"
                )

    return projects

# Determine document composition
def get_ordered_guides(projects, variant):
    """
    Generate document order by project:

    Common -> ARCH -> URC

    Common guides are included in both variant builds.
    """

    ordered_guides = []

    for project in projects:
        for guide_variant in ("common", variant):
            if guide_variant == "all":
                continue

            guide_path = project.get(guide_variant)

            if guide_path and guide_path not in ordered_guides:
                ordered_guides.append(guide_path)

        if variant == "all":
            for guide_variant in ("arch", "urc"):
                guide_path = project.get(guide_variant)

                if guide_path and guide_path not in ordered_guides:
                    ordered_guides.append(guide_path)

    return ordered_guides

# Rebase image paths
def rebase_image_paths(markdown, guide_path):
    """Rebase Markdown image paths relative to the repository root."""

    guide_directory = Path(guide_path).parent.as_posix()

    pattern = re.compile(r'(!\[[^\]]*\]\()([^\s)]+)([^)]*\))')

    def replace_path(match):
        image_path = match.group(2)

        if image_path.startswith(
            ("http://", "https://", "data:", "/", "#")
        ):
            return match.group(0)

        image_path = image_path.removeprefix("./")

        image_path = posixpath.normpath(
            posixpath.join(guide_directory, image_path)
        )

        return f"{match.group(1)}{image_path}{match.group(3)}"

    return pattern.sub(replace_path, markdown)

# Collate guides
def collate_guides(ordered_guides, output_md):
    """Combine guides according to the configured project ordering."""

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    with output_md.open("w", encoding="utf-8") as master:
        master.write("# CAN Reference\n\n")

        for guide_path in ordered_guides:
            guide = ROOT_DIR / guide_path

            print(f"Adding: {guide_path}")

            markdown = guide.read_text(encoding="utf-8")
            markdown = rebase_image_paths(markdown, guide_path)

            master.write(f"\n<!-- Source: {guide_path} -->\n\n")
            master.write(markdown)
            master.write("\n\n```{=typst}\n#pagebreak()\n```\n\n")

    print(f"Collated {len(ordered_guides)} guides.")
    print(f"Markdown output: {output_md}")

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

# Main
def main():
    parser = argparse.ArgumentParser(
        description="Build the CAN Reference documentation."
    )

    variant_group = parser.add_mutually_exclusive_group()

    variant_group.add_argument(
        "--arch",
        action="store_true",
        help="Build the ARCH documentation."
    )

    variant_group.add_argument(
        "--urc",
        action="store_true",
        help="Build the URC documentation."
    )

    args = parser.parse_args()

    if args.arch:
        variant = "arch"
    elif args.urc:
        variant = "urc"
    else:
        variant = "all"

    variant_name = variant.upper()

    print(f"\nBuilding CAN Reference: {variant_name}\n")

    projects = load_projects()
    ordered_guides = get_ordered_guides(projects, variant)

    if not ordered_guides:
        raise ValueError(
            f"No guides found for the {variant_name} build."
        )

    print(f"\nProjects configured: {len(projects)}")
    print(f"Guides included: {len(ordered_guides)}")

    output_md = OUTPUT_DIR / f"CAN_Reference_{variant_name}.md"
    output_pdf = OUTPUT_DIR / f"CAN_Reference_{variant_name}.pdf"

    collate_guides(ordered_guides, output_md)
    generate_pdf(output_md, output_pdf)

    print(f"\n{variant_name} documentation build completed successfully.\n")

if __name__ == "__main__":
    main()