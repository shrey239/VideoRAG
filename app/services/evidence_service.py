import os
import json
import re

import ollama


MODEL_NAME = os.getenv("OLLAMA_MODEL", "llama3.2:3b")


def _is_definition_question(
    question: str,
) -> bool:

    normalized = (
        question
        .strip()
        .lower()
    )

    patterns = [
        r"^what is ",
        r"^what are ",
        r"^what does .+ mean",
        r"^what do .+ mean",
        r"^define ",
        r"^explain what ",
    ]

    return any(
        re.search(
            pattern,
            normalized,
        )
        for pattern in patterns
    )


def _extract_definition_term(
    question: str,
) -> str | None:

    normalized = (
        question
        .strip()
        .lower()
    )

    patterns = [
        r"^what is (.+?)\??$",
        r"^what are (.+?)\??$",
        r"^what does (.+?) mean\??$",
        r"^what do (.+?) mean\??$",
        r"^define (.+?)\??$",
        r"^explain what (.+?)\??$",
    ]

    for pattern in patterns:

        match = re.match(
            pattern,
            normalized,
        )

        if match:

            return (
                match.group(1)
                .strip()
                .rstrip("?")
                .strip()
            )

    return None


def _matches_acronym_expansion(
    term: str,
    text: str,
) -> bool:

    if not term:
        return False

    cleaned_term = re.sub(
        r"[^a-zA-Z0-9]",
        "",
        term,
    )

    if not cleaned_term:
        return False

    words = re.findall(
        r"[A-Za-z]+",
        text,
    )

    if not words:
        return False

    acronym = (
        "".join(
            word[0]
            for word in words
        )
        .lower()
    )

    if (
        cleaned_term.lower()
        in acronym
    ):
        return True

    return False


def _contains_definition_language(
    term: str,
    text: str,
) -> bool:

    normalized_text = (
        text.lower()
    )

    normalized_term = (
        term.lower()
    )

    definition_patterns = [
        f"{normalized_term} is",
        f"{normalized_term} refers to",
        f"{normalized_term} means",
        f"{normalized_term} stands for",
        f"{normalized_term} is a",
        f"{normalized_term} is an",
    ]

    for pattern in definition_patterns:

        if pattern in normalized_text:
            return True

    return False


def _select_definition_candidate(
    question: str,
    candidates: list[dict],
) -> dict | None:

    if not candidates:
        return None

    term = _extract_definition_term(
        question
    )

    if not term:
        return None

    normalized_term = re.sub(
        r"[^a-zA-Z0-9]",
        "",
        term,
    ).lower()

    # ------------------------------------------
    # First preference:
    # Explicit definition language
    # ------------------------------------------

    for candidate in candidates:

        text = candidate.get(
            "text",
            "",
        )

        if _contains_definition_language(
            normalized_term,
            text,
        ):
            return candidate

    # ------------------------------------------
    # Second preference:
    # Acronym expansion
    #
    # Example:
    # RAG
    # Retrieval Augmented Generation
    # ------------------------------------------

    if (
        len(normalized_term)
        <= 6
        and normalized_term.isalpha()
    ):

        for candidate in candidates:

            text = candidate.get(
                "text",
                "",
            )

            if _matches_acronym_expansion(
                normalized_term,
                text,
            ):
                return candidate

    return None


def select_best_evidence(
    question: str,
    candidates: list[dict],
) -> dict | None:

    if not candidates:
        return None

    # ------------------------------------------
    # Definition questions
    #
    # Prefer an explicit definition or acronym
    # expansion before asking the LLM to rank.
    # ------------------------------------------

    if _is_definition_question(
        question
    ):

        definition_candidate = (
            _select_definition_candidate(
                question,
                candidates,
            )
        )

        if definition_candidate:
            return definition_candidate

    # ------------------------------------------
    # Normal evidence selection
    # ------------------------------------------

    candidate_parts = []

    for candidate in candidates:

        candidate_parts.append(
            {
                "chunk_id": candidate[
                    "chunk_id"
                ],
                "start_time": candidate[
                    "start_time"
                ],
                "end_time": candidate[
                    "end_time"
                ],
                "text": candidate[
                    "text"
                ],
            }
        )

    candidates_json = json.dumps(
        candidate_parts,
        indent=2,
    )

    prompt = f"""
You are an evidence selection system for a
video question-answering application.

Your task is to select the ONE transcript chunk
that provides the strongest direct evidence for
answering the user's question.

Use ONLY the candidate chunks provided below.

Do not use outside knowledge.

IMPORTANT:

For questions asking "what is", "what does X mean",
"define", or similar definition questions:

- Prefer a candidate that explicitly defines the
  concept.
- Prefer a candidate that introduces or expands
  the concept.
- If an acronym is being asked about, prefer the
  candidate containing the words represented by
  that acronym.
- Do not choose a later explanatory example when
  another candidate directly introduces the concept.

For all other questions:

- Prefer direct answers.
- Prefer specific evidence over vaguely related text.
- Prefer explanations that directly address the
  question.

Do NOT select a chunk merely because it contains
words that are vaguely related to the question.

If none of the candidates contains useful evidence,
return null.

Return ONLY valid JSON in exactly this format:

{{
    "chunk_id": "chunk_001"
}}

or:

{{
    "chunk_id": null
}}

USER QUESTION:
{question}

CANDIDATE CHUNKS:
{candidates_json}
"""

    response = ollama.chat(
        model=MODEL_NAME,
        messages=[
            {
                "role": "user",
                "content": prompt,
            }
        ],
    )

    content = (
        response[
            "message"
        ][
            "content"
        ]
        .strip()
    )

    try:

        result = json.loads(
            content
        )

    except json.JSONDecodeError:

        return candidates[0]

    selected_chunk_id = result.get(
        "chunk_id"
    )

    if selected_chunk_id is None:
        return None

    for candidate in candidates:

        if (
            candidate["chunk_id"]
            == selected_chunk_id
        ):
            return candidate

    return candidates[0]
