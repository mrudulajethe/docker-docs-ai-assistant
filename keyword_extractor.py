# keyword_extractor.py

import re  # Import re for simple text cleanup and splitting


def _simple_tokenize(text):
    """
    Basic tokenizer:
    - Lowercase the text.
    - Replace non-alphanumeric characters with spaces.
    - Split on whitespace.
    """
    # Convert to lowercase
    text = text.lower()
    # Replace anything that's not a letter or digit with a space
    cleaned = "".join(ch if ch.isalnum() else " " for ch in text)
    # Split on whitespace and drop empty tokens
    tokens = [t for t in cleaned.split() if t]
    return tokens


# Very small list of stopwords so we keep only meaningful tokens
STOPWORDS = {
    "what", "is", "are", "a", "an", "the",
    "how", "to", "do", "i", "you", "we",
    "in", "on", "for", "of", "and", "or",
    "with", "about", "explain", "tell", "me",
}


def extract_keywords(question_text, max_keywords=10):
    """
    Deterministic keyword extractor:
    - Takes the user question.
    - Tokenizes it.
    - Removes common stopwords.
    - Returns up to max_keywords tokens.

    Example:
      "What is a Docker image?"
      -> ["docker", "image"]
    """
    # Tokenize the question into simple tokens
    tokens = _simple_tokenize(question_text)

    # Filter out stopwords
    keywords = [t for t in tokens if t not in STOPWORDS]

    # Deduplicate while preserving order
    seen = set()
    unique_keywords = []
    for kw in keywords:
        if kw not in seen:
            seen.add(kw)
            unique_keywords.append(kw)

    # Limit to at most max_keywords
    unique_keywords = unique_keywords[:max_keywords]

    # Debug print so we see exactly what goes into search
    print(f"[DEBUG] Deterministic keywords: {unique_keywords}")

    # Return the final list of keywords
    return unique_keywords
