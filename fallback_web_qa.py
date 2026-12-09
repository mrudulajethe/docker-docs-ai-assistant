# fallback_web_qa.py

import requests                     # Import requests to make HTTP calls to web search APIs
import urllib.parse                 # Import urllib.parse to safely encode query strings
from requests import Timeout        # Import Timeout exception to handle slow HTTP requests

from ollama_client import call_ollama_chat  # Import your shared helper to call Ollama models


# Name of the general-purpose model to use for web-based answers
# Make sure this model is pulled in Ollama, for example:
#   ollama pull qwen2.5:7b-instruct
GENERAL_WEB_MODEL = "qwen2.5:7b-instruct"


def web_search_duckduckgo(query: str, max_snippets: int = 5) -> list[str]:
    """
    Perform a simple web search using DuckDuckGo's Instant Answer API
    and return a list of text snippets.

    This is NOT a full search engine API but is often good enough to get
    definitions and short descriptions for many tech questions.
    """

    # Base URL for DuckDuckGo's Instant Answer API
    base_url = "https://api.duckduckgo.com/"

    # Build query parameters for the API call
    params = {
        "q": query,          # The search query string
        "format": "json",    # Ask for JSON-formatted response
        "no_redirect": "1",  # Avoid redirects
        "no_html": "1",      # Strip HTML tags from the response
    }

    # Encode parameters and build the full URL
    full_url = f"{base_url}?{urllib.parse.urlencode(params)}"

    try:
        # Make the HTTP GET request to the API with a timeout
        response = requests.get(full_url, timeout=10)
        # Raise an error if the response status code is not 2xx
        response.raise_for_status()
        # Parse the JSON body into a Python dictionary
        data = response.json()
    except Exception as e:
        # If anything goes wrong, print a debug message and return an empty list
        print(f"[DEBUG] web_search_duckduckgo failed: {e}")
        return []

    # Initialize a list to accumulate text snippets
    snippets: list[str] = []

    # If the 'AbstractText' field is present, use it as a primary snippet
    abstract_text = data.get("AbstractText", "")
    if abstract_text:
        snippets.append(abstract_text)

    # 'RelatedTopics' may contain additional text snippets about the query
    related_topics = data.get("RelatedTopics", [])
    for topic in related_topics:
        # Some entries may be nested; handle both dict with 'Text' and nested 'Topics'
        if isinstance(topic, dict):
            # If 'Text' exists, add it as a snippet
            text = topic.get("Text")
            if text:
                snippets.append(text)
            # If there are nested topics, extract 'Text' from each
            subtopics = topic.get("Topics", [])
            for sub in subtopics:
                sub_text = sub.get("Text")
                if sub_text:
                    snippets.append(sub_text)

    # Trim the list to at most max_snippets items
    snippets = snippets[:max_snippets]

    # Return the final list of snippets
    return snippets


def answer_with_web_fallback(question_text: str) -> str:
    """
    Use web search results plus a local LLM (via Ollama) to answer
    a general tech question.

    This is used as a fallback when:
    - The Docker docs assistant cannot answer, or
    - The question is not about Docker at all.
    """

    # 1. Run a web search to gather a few relevant snippets
    snippets = web_search_duckduckgo(question_text, max_snippets=5)

    # If web search returned nothing, we can still try to answer from the model's own knowledge
    if not snippets:
        print("[DEBUG] No web snippets found; falling back to model-only answer.")
        context_text = ""
    else:
        # Join snippets into a single context block separated by blank lines
        context_text = "\n\n---\n\n".join(snippets)

    # 2. Build the messages for the general-purpose model
    system_msg = {
        "role": "system",  # System messages define the assistant's general behavior
        "content": (
            "You are a knowledgeable technical assistant. "
            "You will be given a user question and some web search snippets. "
            "Use the web snippets as your primary source of truth when they are relevant, "
            "and synthesize a clear, concise answer. "
            "If the snippets seem unrelated or empty, rely on your general technical knowledge."
        ),
    }

    # Build the user message including both the question and the web snippets
    if context_text:
        # If we have snippets, include them as context
        user_content = (
            f"User question:\n{question_text}\n\n"
            f"Web search snippets:\n{context_text}\n\n"
            "Based on these snippets, write a clear and helpful answer to the question."
        )
    else:
        # If we have no snippets, only provide the question
        user_content = (
            f"User question:\n{question_text}\n\n"
            "No web search snippets were available. "
            "Answer the question using your general technical knowledge."
        )

    user_msg = {
        "role": "user",    # User messages contain the actual query
        "content": user_content,  # The combined content string we just built
    }

    try:
        # 3. Call the general-purpose model via Ollama to generate the final answer
        answer_text = call_ollama_chat(
            model_name=GENERAL_WEB_MODEL,  # Use the general tech model
            messages=[system_msg, user_msg],  # Provide system and user messages
            temperature=0.2,                 # Low temperature for more factual answers
            max_tokens=512,                  # Allow enough tokens for a full explanation
            timeout=120,                     # Give up to 2 minutes for the request
        )

        # If the model returned an empty answer, handle it gracefully
        if not answer_text or not answer_text.strip():
            print("[DEBUG] answer_with_web_fallback: empty response from model")
            return (
                "I attempted to answer your question using a web search, "
                "but no meaningful response could be generated."
            )

        # Return the model-generated answer text
        return answer_text

    except Timeout as e:
        # If the HTTP request to the Ollama server timed out, return an error message
        print(f"[DEBUG] answer_with_web_fallback timed out: {e}")
        return (
            "The web-based fallback answer generation timed out while calling the local model. "
            "Please try again or check the Ollama server."
        )

    except Exception as e:
        # Catch any other unexpected error and return a generic error message
        print(f"[DEBUG] answer_with_web_fallback failed: {e}")
        return (
            "An error occurred while generating a fallback answer using web search. "
            "Please check the logs for details."
        )
