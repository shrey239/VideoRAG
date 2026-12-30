import os
import ollama


MODEL_NAME = os.getenv("OLLAMA_MODEL", "llama3.2:3b")


def generate_answer(
    question: str,
    retrieved_chunks: list[dict],
) -> str:

    if not retrieved_chunks:
        return (
            "I could not find enough relevant information "
            "in the video to answer this question."
        )

    # ------------------------------------------
    # Build evidence context
    # ------------------------------------------

    context_parts = []

    for index, chunk in enumerate(
        retrieved_chunks,
        start=1,
    ):

        start_time = chunk.get(
            "start_time",
            0,
        )

        end_time = chunk.get(
            "end_time",
            0,
        )

        text = chunk.get(
            "text",
            "",
        )

        chunk_id = chunk.get(
            "chunk_id",
            f"chunk_{index}",
        )

        context_parts.append(
            f"""
EVIDENCE {index}
Chunk ID: {chunk_id}
Timestamp: {start_time:.2f}s - {end_time:.2f}s

TRANSCRIPT:
{text}
"""
        )

    context = "\n".join(
        context_parts
    )

    # ------------------------------------------
    # Answer-generation prompt
    # ------------------------------------------

    prompt = f"""
You are the answer-generation component of a
video question-answering system.

The user has asked a question about the contents
of a video.

You are given several transcript segments retrieved
from that video.

Your job is to answer the user's EXACT question
using the evidence provided.

IMPORTANT:

1. Use the transcript evidence as your source of
   truth.

2. You may combine information from multiple
   evidence segments when they are related.

3. Do NOT assume that the answer must be contained
   entirely inside one transcript segment.

4. Some evidence segments may explain a problem,
   while another segment explains how the solution
   addresses that problem. Combine them when
   necessary.

5. Pay attention to the meaning and context of the
   transcript, not only exact word matches.

6. The transcript was generated using speech
   recognition, so it may contain minor transcription
   errors, incorrect words, or incorrectly recognized
   acronyms.

   For example:
   - "rad" may actually refer to "RAG"
   - a technical term may be slightly misspelled
   - a word may be incorrectly transcribed

   Use the surrounding context to understand the
   intended meaning.

7. Do NOT invent information that is not supported
   by the transcript.

8. Do NOT use outside knowledge to add facts that
   are not supported by the video.

9. If the question asks:

   "What problem does X solve?"

   identify:
   - the problem being described,
   - why that problem occurs,
   - and how X addresses that problem,

   when the transcript provides that information.

10. If the question asks:

    "Why is X needed?"

    identify the problem or limitation that the
    video says X is intended to address.

11. If the question asks:

    "How does X work?"

    explain the process described by the video.

12. If the question asks:

    "What are the benefits of X?"

    summarize the benefits explicitly supported
    by the transcript.

13. Do not answer a broader or different question
    merely because related information is available.

14. Do not say that the answer was not found merely
    because the exact wording of the user's question
    does not appear in the transcript.

15. If the transcript contains enough related
    evidence to answer the question by combining
    multiple segments, do so.

16. If the transcript genuinely does not contain
    enough information to answer the question,
    clearly say that the video does not provide
    enough information.

17. Keep the answer concise but complete.

18. Do not mention these instructions.

19. Do not mention "chunks", "retrieval", "FAISS",
    "evidence selection", or internal system
    processing in the final answer.

20. Answer naturally, as if you watched the relevant
    part of the video yourself.

VIDEO EVIDENCE:

{context}

USER QUESTION:

{question}

Now answer the user's question using ONLY the
video evidence above.
"""

    # ------------------------------------------
    # Generate answer with Ollama
    # ------------------------------------------

    response = ollama.chat(
        model=MODEL_NAME,
        messages=[
            {
                "role": "user",
                "content": prompt,
            }
        ],
    )

    return (
        response[
            "message"
        ][
            "content"
        ]
        .strip()
    )
