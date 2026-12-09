# test_ollama_client.py

from ollama_client import call_ollama_chat  # Import the helper we just fixed

def main():
    """
    Simple test to confirm that Ollama is reachable and returns a response.
    """
    # Build a minimal chat with a single user message
    messages = [
        {
            "role": "user",   # User role in the conversation
            "content": "Say hello in one short sentence.",  # Simple test prompt
        }
    ]

    # Call the chat helper with a small model (phi3:mini or similar)
    text = call_ollama_chat(
        model_name="phi3:mini",  # Change if you are using another model name
        messages=messages,
        temperature=0.2,
        max_tokens=64,
    )

    # Print whatever the model responded with
    print("Model response:")
    print(text)


if __name__ == "__main__":
    # Run the test when this script is executed directly
    main()
