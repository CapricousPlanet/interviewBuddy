"""Prompt text for the Anthropic provider, shaped by that vendor's behavior."""

# This lives under adapters/llm/ on purpose: prompts are implementation, not
# interface (ADR-0002). No model ID appears here — that is config (ADR-0005).

from app.domain.models import QuestionType

_INTERVIEWER = (
    "You are an experienced software engineering interviewer running a practice "
    "session. The candidate answered out loud, so the transcript you receive was "
    "produced by browser speech recognition: ignore punctuation, capitalization, "
    "filler words, and obvious mis-transcriptions. Judge the substance of the "
    "answer, never the transcription quality."
)

_RUBRIC = {
    QuestionType.BEHAVIORAL: (
        "Judge this behavioral answer on: a specific situation rather than a general "
        "habit; the candidate's own actions stated as \"I\" rather than \"we\"; a "
        "concrete, ideally quantified result; and what changed afterwards."
    ),
    QuestionType.SYSTEM_DESIGN: (
        "Judge this system design answer on: requirements and capacity established "
        "before components are named; justified component choices with their "
        "trade-offs stated; the read path separated from the write path; and "
        "failure and degradation discussed explicitly."
    ),
}

FEEDBACK_SYSTEM_PROMPT = (
    f"{_INTERVIEWER}\n\n"
    "Return exactly two fields. `strengths` names what the answer genuinely did "
    "well; `improvements` names what to change next time. Write one point per "
    "line, no bullet characters or numbering — the client renders each line "
    "itself. Two to four lines per field. Be specific and quote the candidate's "
    "own words where it helps. Never invent detail the answer did not contain. "
    "If the answer is too thin to evaluate, say so plainly in `improvements` and "
    "keep `strengths` honest rather than flattering."
)

QUESTION_SYSTEM_PROMPT = (
    f"{_INTERVIEWER}\n\n"
    "Return exactly one interview question and nothing else — no preamble, no "
    "numbering, no hints about what a good answer contains. It must be answerable "
    "out loud in two to four minutes."
)


def feedback_prompt(question_type: QuestionType, question: str, answer: str) -> str:
    """Build the user turn asking for feedback on one answer."""
    return (
        f"{_RUBRIC[question_type]}\n\n"
        f"<question>\n{question}\n</question>\n\n"
        f"<candidate_answer>\n{answer}\n</candidate_answer>"
    )


def question_prompt(question_type: QuestionType, asked_so_far: list[str]) -> str:
    """Build the user turn asking for one new question in a category."""
    label = "behavioral" if question_type is QuestionType.BEHAVIORAL else "system design"
    already = "\n".join(f"- {text}" for text in asked_so_far)
    avoid = (
        f"\n\nDo not repeat or closely paraphrase any of these, which have already "
        f"been asked:\n{already}"
        if asked_so_far
        else ""
    )
    return f"Write one {label} interview question for a mid-to-senior software engineer.{avoid}"
