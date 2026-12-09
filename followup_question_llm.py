# followup_question_llm.py

import re                          # For simple parsing of question lines
from requests import Timeout       # To catch HTTP timeouts
from ollama_client import call_ollama_chat  # Our shared Ollama helper
from keyword_extractor import extract_keywords  # Deterministic keyword extractor


# Small, fast model for follow-up generation
FOLLOWUP_MODEL = "phi3:mini"   # Ensure: ollama pull phi3:mini


def _extract_questions_from_text(raw: str, max_questions: int = 3):
    """
    Parse plain text from the model and extract follow-up questions.

    Strategy:
    - Split into lines.
    - Keep lines that contain a '?'.
    - Strip leading bullets/numbers.
    """
    questions = []
    for line in raw.splitlines():
        if "?" not in line:
            continue

        # Remove bullets / numbering like "- ", "1. ", "* "
        cleaned = re.sub(r"^[\s\-\*\d\.\)]+", "", line).strip()
        if cleaned and cleaned not in questions:
            questions.append(cleaned)

        if len(questions) >= max_questions:
            break

    return questions


def generate_followups(question_text, top_sections, max_section_chars=400):
    """
    Given the original question (and optionally some sections),
    ask the LLM to generate follow-up questions.

    IMPORTANT CHANGE:
    - We now base follow-up questions ONLY on the user's question,
      not on the documentation context. This keeps them on-topic.

    We then derive refined keywords locally from:
      original question + follow-up questions.
    """

    # ------------------ Build LLM prompt (NO docs context) ------------------ #

    system_msg = {
        "role": "system",
        "content": (
            "You are a helpful assistant specializing in Docker.\n\n"
            "Your task is to propose SHORT, on-topic follow-up questions that "
            "help clarify a Docker-related question when more details are needed.\n\n"
            "CRITICAL RULES:\n"
            "- Focus ONLY on the user's question, not on any external text.\n"
            "- Ask for details that would clearly improve a Docker answer, "
            "  such as programming language, framework, environment (dev/prod), "
            "  OS, or number of services/containers.\n"
            "- Output ONLY the questions, one per line. No explanations, no JSON.\n"
            "- If the question is already very clear and specific, you may ask "
            "  at most 1 minor clarifying question or even 0.\n"
        ),
    }

    user_msg = {
        "role": "user",
        "content": (
            "User's question about Docker:\n"
            f"{question_text}\n\n"
            "Write 1–3 short follow-up questions (one per line) that would help "
            "clarify details needed to give a more precise Docker-related answer.\n"
            "If the question is already very clear, write either 0 or 1 follow-up.\n"
        ),
    }

    # ------------------ Call the small model safely ------------------ #

    try:
        raw_response = call_ollama_chat(
            model_name=FOLLOWUP_MODEL,
            messages=[system_msg, user_msg],
            temperature=0.3,
            max_tokens=256,
        )

        # Extract plain-text questions from the response
        questions = _extract_questions_from_text(raw_response, max_questions=3)

        # Derive refined keywords locally from the original question + follow-ups
        combined_text = question_text + "\n" + "\n".join(questions)
        refined_keywords = extract_keywords(combined_text, max_keywords=12)

        return {
            "follow_up_questions": questions,
            "refined_keywords": refined_keywords,
        }

    except Timeout as e:
        print(f"[DEBUG] generate_followups timed out: {e}")
        return {
            "follow_up_questions": [],
            "refined_keywords": [],
        }

    except Exception as e:
        print(f"[DEBUG] generate_followups failed: {e}")
        return {
            "follow_up_questions": [],
            "refined_keywords": [],
        }
