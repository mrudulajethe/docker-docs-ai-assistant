# ollama_client.py

import os          # For environment variables if needed
import requests    # For HTTP calls to Ollama


# Base URL for the local Ollama server; defaults to localhost
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")


def call_ollama_chat(
    model_name,
    messages,
    temperature=0.2,
    max_tokens=512,
    timeout=60,  # <--- NEW: default timeout in seconds
):
    """
    Call the Ollama native /api/chat endpoint and return the assistant's text.

    Parameters:
    - model_name: name of the Ollama model (e.g., 'qwen2.5:7b-instruct')
    - messages: list of dicts with 'role' and 'content'
    - temperature: sampling temperature
    - max_tokens: approximate maximum tokens to generate
    - timeout: HTTP timeout in seconds for the entire request
    """

    # Construct the URL for the native Ollama chat endpoint
    url = f"{OLLAMA_BASE_URL}/api/chat"

    # Build the request payload
    payload = {
        "model": model_name,   # Name of the model
        "messages": messages,  # Conversation messages
        "stream": False,       # Get a single JSON response (no streaming)
        "options": {
            "temperature": temperature,  # Controls randomness
            "num_predict": max_tokens,   # Max tokens to generate
        },
    }

    # Make the HTTP POST request to Ollama with a timeout
    response = requests.post(url, json=payload, timeout=timeout)

    # Raise an error if the status code is not 2xx
    response.raise_for_status()

    # Parse the JSON body
    data = response.json()

    # Extract the assistant's message content from the 'message' field
    message = data.get("message", {})
    text = message.get("content", "")

    # Return the generated text (may be empty string)
    return text
