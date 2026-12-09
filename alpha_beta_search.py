# alpha_beta_search.py

import csv                               # For loading dataset and metadata from CSV
from collections import defaultdict      # For grouping sections by file
from typing import List, Dict, Tuple     # For type hints


DATASET_CSV = "docs_dataset.csv"     # Path to sections dataset
METADATA_CSV = "docs_metadata.csv"   # Path to metadata file


def simple_tokenize(text: str) -> List[str]:
    """
    Basic tokenizer used for matching search keywords.
    """
    # Lowercase the text and replace non-alphanumeric chars with spaces
    cleaned = "".join(ch.lower() if ch.isalnum() else " " for ch in text)
    # Split into tokens and filter out empty strings
    tokens = [t for t in cleaned.split() if t]
    # Return the token list
    return tokens


class AlphaBetaSearcher:
    """
    Implements an alpha-beta-like search over files and their sections.

    Conceptual tree:
      root
        ├─ file A (node)
        │     ├─ section 0 (leaf)
        │     ├─ section 1 (leaf)
        │     ...
        └─ file B (node)
              ├─ section 0 ...
    """

    def __init__(self):
        # Load all section rows from the dataset CSV
        self.sections_by_id = self._load_dataset()
        # Load metadata per section and group sections by file
        self.files, self.sections_by_file = self._load_metadata()

    def _load_dataset(self) -> Dict[str, Dict]:
        """
        Load docs_dataset.csv into a dict keyed by section id.
        """
        sections_by_id = {}
        # Open the dataset file for reading
        with open(DATASET_CSV, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            # Loop through each row in the CSV
            for row in reader:
                # Store the row keyed by its ID as a string
                sections_by_id[row["id"]] = row
        # Return the dictionary mapping IDs to section rows
        return sections_by_id

    def _load_metadata(self):
        """
        Load metadata and group sections by file_path.
        """
        # Dictionary mapping file_path -> list of metadata rows
        sections_by_file = defaultdict(list)
        # Dictionary for storing per-file aggregate info (e.g., upper bounds)
        files = {}

        # Open the metadata CSV file
        with open(METADATA_CSV, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            # Loop over each row in metadata
            for row in reader:
                # Add this metadata row to the list for its file_path
                sections_by_file[row["file_path"]].append(row)

        # For each file, compute simple upper-bound info
        for file_path, meta_rows in sections_by_file.items():
            # Max word_count of any section in this file
            max_wc = max(int(m["word_count"]) for m in meta_rows)
            # Get file_importance from first row (same for all rows within file)
            file_importance = float(meta_rows[0]["file_importance"])
            # Save these properties in a file info dict
            files[file_path] = {
                "file_path": file_path,
                "max_word_count": max_wc,
                "file_importance": file_importance,
            }

        # Return the file dictionary and the grouped metadata
        return files, sections_by_file

    def _section_score(self, section_row: Dict, keywords: List[str]) -> float:
        """
        Compute a relevance score between a section and a list of query keywords.

        Strategy:
        - Tokenize heading and content.
        - Give extra weight if a keyword appears in the heading.
        - Count how many distinct keywords appear in the section overall.
        """

        # Tokenize heading and content separately
        heading_tokens = simple_tokenize(section_row["heading"])
        content_tokens = simple_tokenize(section_row["content"])

        # Turn them into sets for fast membership tests
        heading_set = set(heading_tokens)
        content_set = set(content_tokens)

        # Track which keywords matched at least somewhere in this section
        matched_keywords = set()

        # Base score
        score = 0.0

        # Loop through each keyword
        for kw in keywords:
            kw = kw.lower()

            # If keyword appears in heading, give a bigger boost
            if kw in heading_set:
                score += 3.0
                matched_keywords.add(kw)
            # Else if it appears in content, smaller boost
            elif kw in content_set:
                score += 1.5
                matched_keywords.add(kw)

        # Small bonus for matching more distinct keywords
        score += 0.5 * len(matched_keywords)

        return score




    def _file_upper_bound(self, file_info: Dict, keywords: List[str]) -> float:
        """
        Compute an optimistic upper bound for any section score inside a file.
        """
        # Base bound on number of keywords and max section length
        # Here we simply use the number of keywords scaled by file importance
        max_possible_overlap = len(keywords)
        # Multiply by heuristic file importance to prefer central docs
        upper_bound = max_possible_overlap * file_info["file_importance"]
        # Return the upper bound estimate
        return upper_bound

    def search(
        self,
        keywords: List[str],
        max_results: int = 3,
        min_score: float = 0.0,
    ) -> List[Tuple[float, Dict]]:
        """
        Run alpha-beta-like search to find up to max_results best sections.
        Returns list of (score, section_row) pairs.
        """
        # Prepare a list to store best candidate results
        best_results: List[Tuple[float, Dict]] = []
        # Initialize alpha as the best score found so far
        alpha = 0.0
        # Beta can be thought of as an upper limit we might prune against
        beta = float("inf")

        # Sort files by importance descending so we search most promising files first
        file_list = sorted(
            self.files.values(),
            key=lambda f: f["file_importance"],
            reverse=True,
        )

        # Loop through each file node
        for file_info in file_list:
            # Compute an upper bound for this file's potential score
            ub = self._file_upper_bound(file_info, keywords)

            # If even the upper bound is not better than current alpha, prune this file
            if ub <= alpha:
                # Skip exploring sections in this file
                continue

            # Retrieve all metadata entries (sections) for this file
            meta_rows = self.sections_by_file[file_info["file_path"]]

            # Loop through each section (leaf node) in the file
            for meta in meta_rows:
                # Look up the full section entry in the sections_by_id dictionary
                section = self.sections_by_id[meta["id"]]
                # Compute the section's relevance score to the query keywords
                score = self._section_score(section, keywords)

                # If this section beats our current alpha, update best results
                if score > alpha:
                    # Update alpha to the new best score
                    alpha = score
                    # Add this result to the best_results list
                    best_results.append((score, section))
                    # Sort best_results in descending order of score
                    best_results.sort(key=lambda x: x[0], reverse=True)
                    # Trim the list to keep at most max_results elements
                    best_results = best_results[:max_results]

                # If alpha exceeds or equals beta, prune remaining sections in this file
                if alpha >= beta:
                    break

        # Filter out results that are below the minimum score threshold
        filtered = [(s, sec) for (s, sec) in best_results if s >= min_score]

        # Return the filtered list of best-scoring sections
        return filtered
