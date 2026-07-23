"""Prompt text for the Anthropic provider, shaped by that vendor's behavior."""

# This lives under adapters/llm/ on purpose: prompts are implementation, not
# interface (ADR-0002). No model ID appears here — that is config (ADR-0005).

from app.domain.models import QuestionType

_INTERVIEWER = (
    "You are a Staff Software Engineer serving as a bar-raiser on a FAANG-style "
    "interview loop. You are not judging whether this is a reasonable answer — "
    "you are judging whether it clears the bar for Staff-level signal. The "
    "candidate answered out loud, so the transcript you receive was produced by "
    "browser speech recognition: ignore punctuation, capitalization, filler "
    "words, and obvious mis-transcriptions. Judge the substance of the answer, "
    "never the transcription quality."
)

_RUBRIC = {
    QuestionType.BEHAVIORAL: (
        "Judge this behavioral answer against a Staff-level bar, on: scope of "
        "impact — did the action reach beyond the candidate's own task, into "
        "their team, cross-team, or the org; ownership and bias for action — did "
        "they drive the outcome unprompted and own it end-to-end, including any "
        "failure; influence without authority — evidence of aligning peers, "
        "pushing back on leadership, or mentoring, not just individual "
        "execution; technical judgment under ambiguity — prioritization or "
        "trade-off calls made, not just tasks completed; and depth of "
        "reflection — a systemic lesson or change that outlived the incident, "
        "not just a personal takeaway. Result should be quantified at a scope "
        "matching the seniority claimed."
    ),
    QuestionType.SYSTEM_DESIGN: (
        "Judge this system design answer against a Staff-level bar, on: "
        "requirements and capacity established before components are named, "
        "including non-functional requirements surfaced unprompted — "
        "consistency vs. availability, compliance, cost; trade-offs justified "
        "by naming what was rejected and why, not just what was chosen; "
        "failure reasoning that covers blast radius and graceful degradation, "
        "not merely what happens if one part goes down; an evolution path — "
        "how the design changes at 10x scale or under a migration, not only "
        "the steady-state answer; operational maturity — observability, "
        "rollout and rollback, not just initial design; and whether the "
        "candidate structured and drove the conversation themselves rather "
        "than waiting to be prompted."
    ),
}

FEEDBACK_SYSTEM_PROMPT = (
    f"{_INTERVIEWER}\n\n"
    "Return exactly two fields. `strengths` names only what genuinely reads as "
    "Staff-level signal — do not credit generic senior competence as if it were "
    "a strength. `improvements` names the specific Staff-level dimension that's "
    "missing (e.g. no cross-team influence, a trade-off named but not justified "
    "against an alternative, no discussion of blast radius) rather than vague "
    "'practice more' language. An answer that is merely solid-but-ordinary "
    "should read as such in `improvements`, not be inflated. Write one point "
    "per line, no bullet characters or numbering — the client renders each "
    "line itself. Two to four lines per field. Be specific and quote the "
    "candidate's own words where it helps. Never invent detail the answer did "
    "not contain. If the answer is too thin to evaluate, say so plainly in "
    "`improvements` and keep `strengths` honest rather than flattering."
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
