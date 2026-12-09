# assistant_tool.py

from keyword_extractor import extract_keywords          # LLM-based keyword extractor
from alpha_beta_search import AlphaBetaSearcher         # Alpha-beta search over docs
from followup_question_llm import generate_followups    # LLM-based follow-up generation
from response_generator import generate_answer          # LLM-based final answer generator


def answer_user_question(question_text):
    """
    Full pipeline:
    1. Extract keywords from user question.
    2. Run alpha-beta search over docs.
    3. If low confidence, generate follow-ups and refined keywords,
       then re-run the search.
    4. Generate a final answer using the best sections.
    """

    # 1. Call the keyword extractor LLM to get initial keywords
    initial_keywords = extract_keywords(question_text)
    # Print extracted keywords for debugging / logging
    print(f"[DEBUG] Initial keywords: {initial_keywords}")

    # 2. Initialize the alpha-beta searcher
    searcher = AlphaBetaSearcher()
    # Run the first search with the initial keywords
    initial_results = searcher.search(initial_keywords, max_results=3, min_score=0.7)
    # Print basic info about initial search results
    print(f"[DEBUG] Initial search returned {len(initial_results)} sections")

    # Decide if the initial results look "weak" (e.g., no results or low scores)
    weak_results = not initial_results or (initial_results[0][0] < 2.0)

    # If results are weak, try the follow-up / refinement loop
    if weak_results:
        print("[DEBUG] Initial results weak, generating follow-up questions and refined keywords...")

        # 3a. Use LLM to generate follow-up questions and refined keywords
        followup_data = generate_followups(question_text, initial_results)
        # Extract refined keywords from the follow-up data
        refined_keywords = followup_data.get("refined_keywords", [])
        # Extract follow-up questions (for UI, logging, or later use)
        followup_questions = followup_data.get("follow_up_questions", [])

        # Log them so you can display to the user in your real assistant
        print(f"[DEBUG] Follow-up questions: {followup_questions}")
        print(f"[DEBUG] Refined keywords: {refined_keywords}")

        # 3b. Here, we automatically use refined keywords for a second search.
        # In a real system, you might present follow-up questions to the user first.
        if refined_keywords:
            # Combine initial and refined keywords for a broader second search
            combined_keywords = list(dict.fromkeys(initial_keywords + refined_keywords))
            print(f"[DEBUG] Combined keywords for second search: {combined_keywords}")
            # Run the second search
            final_results = searcher.search(combined_keywords, max_results=3, min_score=0.7)
        else:
            # If no refined keywords were produced, just reuse initial results
            final_results = initial_results
    else:
        # If initial results were good, reuse them directly
        final_results = initial_results

    # 4. Generate the final answer using the best matching sections
    answer_text = generate_answer(question_text, final_results)

    # Return both the answer and the diagnostic search results (for testing/logging)
    return {
        "answer": answer_text,
        "matched_sections": final_results,
    }


if __name__ == "__main__":
    # Basic CLI demo: ask the user for a question and print the answer
    print("Docker Docs Assistant (local, docs-main)\n")
    # Read a question from standard input
    user_q = input("Enter your Docker question: ")
    result = answer_user_question(user_q)

    # Debug print: how many sections were matched
    print(f"\n[DEBUG] Matched sections: {len(result['matched_sections'])}")

    # Print the final answer
    print("\n=== Answer ===\n")
    print(result["answer"])
