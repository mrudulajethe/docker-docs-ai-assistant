# response_generator.py

from requests import Timeout                # Import Timeout to catch timeouts
from ollama_client import call_ollama_chat  # Shared Ollama helper for /api/chat


# Main answer-generation model
# Make sure you've done: ollama pull qwen2.5:7b-instruct
ANSWER_MODEL = "qwen2.5:7b-instruct"


def generate_answer(question_text, best_sections, answer_type_hint=None):
    """
    Generate the final answer to the user based on the best matching sections.

    - If no sections were found by the search algorithm, we *ourselves* say
      "I could not find an answer in the local Docker documentation."
    - If sections are provided, we always ask the model to give the best
      possible answer, using the context as a primary source but also
      allowing its own Docker knowledge to fill small gaps.
    """

    # ------------------------------------------------------------------
    # 1. If the search algorithm found *no* sections at all, short-circuit
    # ------------------------------------------------------------------
    if not best_sections:
        # This is the only place where we intentionally say "not found"
        return (
            "I could not find an answer to your question in the local Docker "
            "documentation (docs-main)."
        )

    # ------------------------------------------------------------------
    # 2. Build a SMALL, focused context from the best sections
    # ------------------------------------------------------------------
    context_parts = []

    # Only use the top 3 sections to keep the prompt small
    for score, section in best_sections[:2]:  # only top 2 sections
        content = section.get("content", "") or ""
        if len(content) > 600:                # shorter per section
            content = content[:600] + "...\n[truncated]"

        # Build a readable snippet with file path, heading, and content
        snippet = (
            f"[score={score}] File: {section['file_path']} "
            f"Heading: {section['heading']}\n"
            f"{content}\n"
        )

        # Add this snippet to the list
        context_parts.append(snippet)

    # Join all snippets with clear separators
    context_text = "\n\n---\n\n".join(context_parts)

    # Decide how to describe desired answer format to the model
    type_instruction = (
        f"The desired answer type is: {answer_type_hint}.\n"
        if answer_type_hint
        else (
            "Choose the best answer type among:\n"
            "1) Information Paragraph\n"
            "2) Instructions or steps\n"
            "3) Code embedded in a README-style format.\n"
        )
    )

    # ------------------------------------------------------------------
    # 3. Build the messages for the model (now less strict)
    # ------------------------------------------------------------------
    system_msg = {
        "role": "system",
        "content": (
            "You are a knowledgeable assistant specializing in Docker. "
            "You have access to some excerpts from the local Docker documentation. "
            "Use these excerpts as your primary reference, but you may also rely on "
            "your general Docker knowledge to clarify or complete the answer as long "
            "as it stays consistent with the provided context. "
            "DO NOT say that you cannot find an answer; instead, always give the "
            "best, clearest explanation you can, even if the context is partial."
        ),
    }

    user_msg = {
        "role": "user",
        "content": (
            f"{type_instruction}\n\n"
            f"User question:\n{question_text}\n\n"
            f"Relevant context from the local Docker docs:\n{context_text}\n\n"
            "Based on this context and your Docker expertise, answer the user's "
            "question as clearly and accurately as possible."
        ),
    }

    # ------------------------------------------------------------------
    # 4. Call the model and handle errors robustly
    # ------------------------------------------------------------------
    try:
        answer_text = call_ollama_chat(
        model_name=ANSWER_MODEL,
        messages=[system_msg, user_msg],
        temperature=0.2,   # Low temperature for factual answers
        max_tokens=512,    # Slightly fewer tokens so it finishes faster
        timeout=300,       # <--- Give the answer model up to 5 minutes
        )


        if not answer_text or not answer_text.strip():
            print("[DEBUG] generate_answer: empty response from model")
            return (
                "An empty response was returned from the local model. "
                "Please try again or check the Ollama server."
            )

        # --- Post-process: strip trailing explanation about context, if present ---
        marker = "\n\nThe provided context"
        idx = answer_text.find(marker)
        if idx != -1:
            # Keep everything before the marker and strip trailing whitespace
            answer_text = answer_text[:idx].rstrip()

        return answer_text



    except Timeout as e:
        # If the HTTP request timed out, log and return a message
        print(f"[DEBUG] generate_answer timed out: {e}")
        return (
            "The answer generation step timed out while calling the local model. "
            "Please try again or check the Ollama server."
        )

    except Exception as e:
        # Any other unexpected error -> log and return a generic error message
        print(f"[DEBUG] generate_answer failed: {e}")
        return (
            "An error occurred while generating the answer from the local model. "
            "Please check the logs for details."
        )
