# assistant_tool.py

from typing import Dict, Any  # Import Dict and Any for type hints

# Import helper modules from your toolchain
from keyword_extractor import extract_keywords            # For extracting search keywords
from alpha_beta_search import AlphaBetaSearcher           # For searching the local docs dataset
from response_generator import generate_answer            # For generating natural-language answers
from followup_question_llm import generate_followups      # For generating follow-up clarification questions
from fallback_web_qa import answer_with_web_fallback      # For web-based fallback answering


def is_docker_question(question_text: str) -> bool:
    """
    Heuristic to decide if a question is about Docker / containers.
    If this returns False, we will use the web fallback instead of the local docs.
    """

    # Convert the question to lowercase for case-insensitive matching
    q = question_text.lower()

    # List of keywords that suggest a Docker-related question
    docker_keywords = [
        "docker", "dockerfile", "docker file", "docker-compose", "docker compose",
        "container", "containers", "image", "docker hub", "docker swarm",
        "docker engine", "docker cli", "docker desktop",
    ]

    # Return True if any Docker-related keyword appears in the question
    return any(kw in q for kw in docker_keywords)


def needs_followups(question_text: str) -> bool:
    """
    Simple heuristic to decide when to ask follow-up questions
    for Docker-related questions.

    Example: questions about Dockerfiles that don't mention a language.
    """

    # Convert the question to lowercase for case-insensitive matching
    q = question_text.lower()

    # Check if the question mentions Dockerfiles in any common spelling
    mentions_dockerfile = "dockerfile" in q or "docker file" in q

    # List of common programming languages and frameworks
    language_keywords = [
        "python", "node", "node.js", "nodejs", "javascript", "typescript",
        "java", "spring", "go", "golang", "ruby", "rails",
        "php", "laravel", "dotnet", ".net", "c#", "rust",
        "scala", "django", "flask", "fastapi", "react", "next.js", "nextjs",
    ]

    # Determine if any language keyword appears in the question
    mentions_language = any(lang in q for lang in language_keywords)

    # We need follow-ups if the user asked about Dockerfiles
    # but did not specify any language/framework
    if mentions_dockerfile and not mentions_language:
        return True

    # Otherwise, we do not need follow-up questions
    return False


def answer_user_question(question_text: str) -> Dict[str, Any]:
    """
    First-turn pipeline for Docker-related questions:
    1. Extract keywords.
    2. Search local Docker docs dataset.
    3. Generate answer from local docs.
    4. Optionally generate follow-up questions + refined keywords.
    """

    # 1. Extract deterministic keywords from the user's question
    keywords = extract_keywords(question_text)
    print(f"[DEBUG] Initial keywords used for search: {keywords}")

    # 2. Create a searcher instance to work over the docs dataset
    searcher = AlphaBetaSearcher()

    # 3. Run the alpha-beta search using the extracted keywords
    results = searcher.search(
        keywords,      # List of keywords to search for
        max_results=5,  # Maximum number of sections to return
        min_score=0.0,  # Minimum score threshold (0.0 while debugging)
    )
    print(f"[DEBUG] Search returned {len(results)} sections")

    # 4. Print debug information for the top few matched sections
    for score, section in results[:3]:
        print("\n[DEBUG] Section candidate")
        print("  Score:", score)
        print("  File:", section["file_path"])
        print("  Heading:", section["heading"])
        print("  Content snippet:", (section["content"] or "")[:300], "...\n")

    # 5. Generate an initial natural-language answer from these sections
    answer_text = generate_answer(question_text, results)

    # 6. Optionally generate follow-up questions (for the *user*)
    follow_up_questions: list[str] = []   # Start with an empty list of follow-ups
    refined_keywords: list[str] = []      # Start with an empty list of refined keywords

    # If our heuristic thinks we need follow-ups and we have some results
    if needs_followups(question_text) and results:
        print("[DEBUG] Question seems ambiguous; generating follow-up questions...")

        # Call the LLM-based follow-up generator
        fu_data = generate_followups(question_text, results)

        # Extract follow-up questions and refined keywords from the response
        follow_up_questions = fu_data.get("follow_up_questions", [])
        refined_keywords = fu_data.get("refined_keywords", [])

        print(f"[DEBUG] Follow-up questions from LLM: {follow_up_questions}")
        print(f"[DEBUG] Refined keywords from follow-ups: {refined_keywords}")

    # 7. Return a dictionary with the answer, matched sections, and any follow-ups
    return {
        "answer": answer_text,
        "matched_sections": results,
        "follow_up_questions": follow_up_questions,
        "refined_keywords": refined_keywords,
    }


def refine_answer_with_clarification(
    original_question: str,
    clarification_text: str,
) -> Dict[str, Any]:
    """
    Second-turn pipeline:
    - Combine the original question with the user's clarification.
    - Extract new keywords from the combined text.
    - Run search again.
    - Generate a refined answer from local Docker docs.
    """

    # 1. Combine the original question and the user's clarification
    combined_text = (
        original_question.strip()
        + "\n\nAdditional details from user:\n"
        + clarification_text.strip()
    )

    # 2. Extract new keywords from the combined text
    combined_keywords = extract_keywords(combined_text)
    print(f"[DEBUG] Combined keywords after clarification: {combined_keywords}")

    # 3. Create a searcher instance for the refined query
    searcher = AlphaBetaSearcher()

    # 4. Run the search again with the richer keyword set
    results = searcher.search(
        combined_keywords,  # Updated keyword list
        max_results=5,      # Maximum number of sections to return
        min_score=0.0,      # Minimum score threshold (0.0 while debugging)
    )
    print(f"[DEBUG] Refined search returned {len(results)} sections")

    # 5. Print debug information for the top few refined candidates
    for score, section in results[:3]:
        print("\n[DEBUG] Refined section candidate")
        print("  Score:", score)
        print("  File:", section["file_path"])
        print("  Heading:", section["heading"])
        print("  Content snippet:", (section["content"] or "")[:300], "...\n")

    # 6. Generate a refined answer using BOTH original question + clarification
    refined_answer = generate_answer(combined_text, results)

    # 7. Return the refined answer and matched sections
    return {
        "answer": refined_answer,
        "matched_sections": results,
    }


if __name__ == "__main__":
    # Print a header when the script is run directly
    print("Docker Docs Assistant (local, docs-main)")
    print("Type your Docker question and press Enter.")
    print("If your question is not about Docker, I will try a web-based fallback.")
    print("Type 'quit', 'exit', or 'q' to leave the assistant.\n")

    # Start an infinite loop so the user can ask multiple questions
    while True:
        # Prompt the user for a new question
        user_input = input("Enter your question (or 'quit' to exit): ").strip()

        # If the user entered nothing, just continue to the next loop iteration
        if not user_input:
            continue

        # Convert the input to lowercase to check for quit commands
        lower_input = user_input.lower()

        # If the user wants to quit, break out of the loop
        if lower_input in ("quit", "exit", "q"):
            print("\nExiting Docker Docs Assistant. Goodbye!")
            break

        # ----------------------------------------
        # 1) Decide if this is a Docker question
        # ----------------------------------------
        if not is_docker_question(user_input):
            # If it's NOT Docker-related, go straight to the web-based fallback
            print("\n[INFO] This question does not appear to be Docker-specific.")
            print("[INFO] Using web-based fallback to answer.\n")

            # Call the web fallback answerer
            web_answer = answer_with_web_fallback(user_input)

            # Print the fallback answer
            print("=== Web-based Answer (Fallback) ===\n")
            print(web_answer)

            # Print a separator line before the next loop iteration
            print("\n" + "-" * 80 + "\n")
            # Go back to the top of the loop for the next question
            continue

        # --------------------------------------------------
        # 2) Otherwise, treat it as a Docker-docs question
        # --------------------------------------------------
        original_q = user_input

        # Run the first-turn pipeline to get an initial answer and any follow-ups
        step1 = answer_user_question(original_q)

        # Extract the initial answer text
        initial_answer = step1["answer"]

        # Define the sentinel message used by generate_answer when it cannot find an answer
        local_not_found_msg = (
            "I could not find an answer to your question in the local Docker "
            "documentation (docs-main)."
        )

        # Determine if the local Docker docs assistant failed to find an answer
        local_docs_failed = (
            not step1["matched_sections"]  # No sections returned at all
            or local_not_found_msg in initial_answer  # Or the answer contains our sentinel
        )

        # If local docs could not answer, fall back to the web
        if local_docs_failed:
            print("\n[INFO] Local Docker docs could not answer this question.")
            print("[INFO] Using web-based fallback to answer.\n")

            # Call the web fallback answerer
            web_answer = answer_with_web_fallback(original_q)

            # Print the web-based fallback answer
            print("=== Web-based Answer (Fallback) ===\n")
            print(web_answer)

            print("\n" + "-" * 80 + "\n")
            continue

        # If we did get a meaningful local answer, print it
        print("\n=== Initial Answer (Local Docker Docs) ===\n")
        print(initial_answer)

        # If there are follow-up questions, show them and allow user to clarify
        if step1.get("follow_up_questions"):
            print("\n=== Follow-up question(s) to narrow things down ===\n")
            for q in step1["follow_up_questions"]:
                print(f"- {q}")

            # Ask the user if they want to provide clarification
            clarification = input(
                "\nYou can answer the follow-up question(s) here "
                "(or press Enter to skip): "
            ).strip()

            # If the user provided clarification, run the refinement pipeline
            if clarification:
                step2 = refine_answer_with_clarification(original_q, clarification)
                print("\n=== Refined Answer (using your clarification) ===\n")
                print(step2["answer"])

        # Print a blank line to visually separate this Q&A from the next
        print("\n" + "-" * 80 + "\n")
