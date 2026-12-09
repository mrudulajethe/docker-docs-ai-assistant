# build_docs_dataset.py

import os      # For walking directories and building file paths
import csv     # For writing the output CSV file
import re      # For detecting Markdown headings and YAML front matter


# Root folder where the Docker docs repo is stored
DOCS_ROOT = "docs-main"

# Output CSV file name
OUTPUT_CSV = "docs_dataset.csv"


def read_markdown_file(path):
    """
    Read a Markdown file as text and strip optional YAML front matter.

    Many docs start with:
    ---
    title: Something
    ...
    ---

    This function removes that block so we only keep the actual content.
    """
    # Open the file with UTF-8 encoding and ignore decoding errors
    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        text = f.read()

    # Check if the file starts with '---' indicating YAML front matter
    if text.lstrip().startswith("---"):
        # Split on '---' lines; the first two occurrences wrap the front matter
        parts = text.split("\n---", 2)
        # If we have at least 3 parts, the third part is content after front matter
        if len(parts) >= 3:
            # Reconstruct the text from the last part (content after YAML block)
            # We add back a leading newline to keep formatting mostly intact
            text = parts[-1].lstrip("\n")

    # Return the cleaned text
    return text


def split_markdown_into_sections(text):
    """
    Simple Markdown section splitter.

    - Treat lines starting with '#' as headings.
    - Accumulate all following lines as the section's content
      until the next heading.

    Returns a list of dicts with 'heading' and 'content'.
    """
    # Split the entire file content into individual lines
    lines = text.splitlines()

    # List to hold all parsed sections
    sections = []

    # Start with a default heading if there is content before any explicit heading
    current_heading = "Introduction"
    # List of lines making up the current section's content
    current_content_lines = []

    # Regular expression to detect Markdown headings like "# Heading", "## Heading", etc.
    heading_pattern = re.compile(r"^#{1,6}\s+")

    # Iterate through every line in the file
    for line in lines:
        # If this line is a Markdown heading
        if heading_pattern.match(line):
            # If we already accumulated some content lines, save the current section
            if current_content_lines:
                # Join content lines with newlines
                section_text = "\n".join(current_content_lines).strip()
                # Only store sections that actually have some body text
                if section_text:
                    sections.append({
                        "heading": current_heading,   # The previous heading
                        "content": section_text       # The corresponding content
                    })
                # Reset the content lines for the next section
                current_content_lines = []

            # Extract the heading text by stripping leading '#' chars and spaces
            current_heading = heading_pattern.sub("", line).strip()
        else:
            # Otherwise, treat this line as body text belonging to the current section
            current_content_lines.append(line)

    # After the loop, save the final section if it has content
    if current_content_lines:
        section_text = "\n".join(current_content_lines).strip()
        if section_text:
            sections.append({
                "heading": current_heading,
                "content": section_text
            })

    # If for some reason we didn't detect any sections with content,
    # fall back to a single section with the whole file.
    if not sections:
        cleaned_text = text.strip()
        if cleaned_text:
            sections.append({
                "heading": "Full file",
                "content": cleaned_text
            })

    # Return the list of section dictionaries
    return sections


def iter_markdown_files(root_folder):
    """
    Yield (relative_path, absolute_path) for all .md files under root_folder.
    """
    # Walk the directory tree under root_folder
    for dirpath, _, filenames in os.walk(root_folder):
        # Go through each file in the current directory
        for fname in filenames:
            # Only process Markdown files with .md extension
            if fname.lower().endswith(".md"):
                # Compute absolute path to the file
                abs_path = os.path.join(dirpath, fname)
                # Compute relative path from the docs root (for nicer IDs)
                rel_path = os.path.relpath(abs_path, root_folder)
                # Yield the tuple (relative path, absolute path)
                yield rel_path, abs_path


def build_dataset():
    """
    Walk docs-main, split Markdown files into sections, and write a CSV table.

    Each row contains:
    - id:           unique integer
    - file_path:    path of the source file relative to docs-main
    - section_index:index of the section within that file
    - heading:      section heading text
    - content:      section body text (non-empty)
    """
    # Open the output CSV file for writing in UTF-8 encoding
    with open(OUTPUT_CSV, "w", newline="", encoding="utf-8") as f:
        # Define the column names for the CSV file
        fieldnames = ["id", "file_path", "section_index", "heading", "content"]
        # Create a DictWriter that will write rows using these field names
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        # Write the header row
        writer.writeheader()

        # Initialize a numeric counter to assign unique IDs to each section
        row_id = 0

        # Iterate over all Markdown files found under DOCS_ROOT
        for rel_path, abs_path in iter_markdown_files(DOCS_ROOT):
            print(f"Processing: {rel_path}")  # Helpful progress print

            # Read the file contents and strip any YAML front matter
            text = read_markdown_file(abs_path)

            # Split the file into logical sections
            sections = split_markdown_into_sections(text)

            # Loop through each section with an index
            for idx, section in enumerate(sections):
                # Build a dictionary representing one CSV row
                row = {
                    "id": row_id,                 # Unique section ID
                    "file_path": rel_path,        # Relative path of the source file
                    "section_index": idx,         # Section index in the file
                    "heading": section["heading"],  # Heading text
                    "content": section["content"],  # Body text
                }

                # Write this row to the CSV file
                writer.writerow(row)
                # Increase row_id so the next section gets a new unique ID
                row_id += 1

    # When finished, print how many total sections we wrote
    print(f"Dataset written to {OUTPUT_CSV} with {row_id} sections.")


if __name__ == "__main__":
    # If this script is executed directly, run the build_dataset function
    build_dataset()
