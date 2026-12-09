# Docker Documentation AI Assistant

A Python command-line assistant that retrieves Docker documentation and generates answers through local Ollama models. It supports follow-up questions and a DuckDuckGo Instant Answer fallback.

## Requirements

- Python 3.9 or newer
- Git
- [Ollama](https://ollama.com/download), running locally
- Enough disk space and memory for the models below

## Setup

Run these commands from the project directory:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
ollama pull phi3:mini
ollama pull qwen2.5:7b-instruct
git clone https://github.com/docker/docs.git docs-main
python build_docs_dataset.py
python build_metadata.py
python assistant_tool.py
```

On Windows, use `python` instead of `python3` and activate with `.venv\Scripts\activate` in Command Prompt or `.venv\Scripts\Activate.ps1` in PowerShell.

Ensure Ollama is running before asking questions; start it with `ollama serve` if needed. By default the assistant connects to `http://localhost:11434`. Set the `OLLAMA_BASE_URL` environment variable to use a different server.

Ask a question such as “How do I create a Dockerfile?” and supply clarification when prompted. Type `quit`, `exit`, or `q` to exit.

## How it works

1. A keyword heuristic routes Docker-related questions to the local documentation search.
2. Deterministic keyword extraction feeds an alpha-beta-inspired heuristic search over document sections.
3. `qwen2.5:7b-instruct` generates an answer from retrieved excerpts and its general knowledge.
4. `phi3:mini` can generate clarification questions for ambiguous Dockerfile requests.
5. Non-Docker questions and unsuccessful local retrieval fall back to DuckDuckGo Instant Answers, followed by local answer generation.

The search is experimental and does not guarantee the globally best matching sections. Generated answers should be checked against the source documentation.

## Project files

| File | Purpose |
| --- | --- |
| `assistant_tool.py` | Interactive CLI and routing |
| `alpha_beta_search.py` | Local section retrieval |
| `keyword_extractor.py` | Rule-based keyword extraction |
| `response_generator.py` | Answer generation |
| `followup_question_llm.py` | Follow-up generation |
| `fallback_web_qa.py` | DuckDuckGo fallback |
| `ollama_client.py` | Ollama HTTP client |
| `build_docs_dataset.py` | Creates `docs_dataset.csv` from `docs-main/` |
| `build_metadata.py` | Creates `docs_metadata.csv` |
| `search_test.py` | Manual retrieval smoke check |
| `test_ollama_client.py` | Manual live Ollama check |
| `assistant_tool_old.py` | Earlier CLI implementation |

Downloaded Docker docs and generated CSV files are excluded from Git. Build them locally using the setup commands. Run the assistant from the project directory so it can find the CSV files.

## Manual checks

After building the datasets:

```bash
python search_test.py
```

With Ollama running and `phi3:mini` downloaded:

```bash
python test_ollama_client.py
```

## Privacy and data sources

Model inference uses the configured Ollama server. The web fallback sends the question to DuckDuckGo, so the complete application is not offline. Debug output can include question keywords and documentation excerpts. If you configure a remote Ollama server, prompts and retrieved excerpts are sent to that server.

Documentation is obtained separately from [Docker Docs](https://github.com/docker/docs). Consult that repository for its licensing and attribution terms. This project does not include the Docker documentation corpus or assign it a new license.
