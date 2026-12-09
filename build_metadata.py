# build_metadata.py

import csv   # For reading and writing CSV files
from collections import defaultdict  # For grouping sections by file path
import math  # For simple scoring heuristics

# Input dataset file produced by build_docs_dataset.py
DATASET_CSV = "docs_dataset.csv"

# Output metadata CSV file
METADATA_CSV = "docs_metadata.csv"


def simple_tokenize(text):
    """
    Very small tokenizer that lowercases and splits on non-alphanumeric chars.
    """
    # Replace non-alphanumeric characters with spaces and lower-case text
    cleaned = "".join(ch.lower() if ch.isalnum() else " " for ch in text)
    # Split on spaces to get tokens and filter out empty strings
    tokens = [t for t in cleaned.split() if t]
    # Return the list of tokens
    return tokens


def build_metadata():
    """
    Read docs_dataset.csv and compute simple per-section and per-file metadata.
    """
    # Open the dataset CSV file for reading
    with open(DATASET_CSV, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        # Convert all rows to a list for multiple passes
        rows = list(reader)

    # Dictionary mapping file_path to list of section rows
    sections_by_file = defaultdict(list)
    # Loop over every section row in the dataset
    for row in rows:
        # Group rows by their originating file_path
        sections_by_file[row["file_path"]].append(row)

    # Prepare a list to hold metadata rows
    metadata_rows = []

    # Iterate through each file and its sections
    for file_path, section_list in sections_by_file.items():
        # This will store maximum section length in words within this file
        max_section_word_count = 0

        # First, compute word counts per section
        for row in section_list:
            # Tokenize heading and content for this section
            heading_tokens = simple_tokenize(row["heading"])
            content_tokens = simple_tokenize(row["content"])
            # Count total words in heading + content
            word_count = len(heading_tokens) + len(content_tokens)
            # Update maximum section word count for this file
            max_section_word_count = max(max_section_word_count, word_count)

        # Use a simple heuristic for file importance (e.g., log number of sections)
        file_importance = 1.0 + math.log(len(section_list) + 1)

        # For each section, we create a metadata row
        for row in section_list:
            # Tokenize again for per-section metadata
            heading_tokens = simple_tokenize(row["heading"])
            content_tokens = simple_tokenize(row["content"])
            # Compute word count
            word_count = len(heading_tokens) + len(content_tokens)

            # Build the metadata entry
            meta_row = {
                "id": row["id"],                            # Reuse dataset section ID
                "file_path": file_path,                     # Source file
                "section_index": row["section_index"],      # Section index in file
                "word_count": word_count,                   # Total words in section
                "file_importance": file_importance,         # Heuristic importance
                "file_max_section_word_count": max_section_word_count  # Upper bound
            }
            # Append to our list of metadata rows
            metadata_rows.append(meta_row)

    # Define the metadata CSV columns
    fieldnames = [
        "id",
        "file_path",
        "section_index",
        "word_count",
        "file_importance",
        "file_max_section_word_count",
    ]

    # Write the metadata rows out to the output CSV
    with open(METADATA_CSV, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        # Write header
        writer.writeheader()
        # Write each metadata row
        for meta_row in metadata_rows:
            writer.writerow(meta_row)

    # Indicate success on completion
    print(f"Metadata written to {METADATA_CSV}")


if __name__ == "__main__":
    # If this script is run directly, build the metadata
    build_metadata()
