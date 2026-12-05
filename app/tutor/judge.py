"""The judge: asks the language model for key points and for a verdict.

All judging is done by the language model. There is no rule-based judge.
This file only fills in the prompts and tidies the answers into our shapes.
"""

import re

from app.tutor import prompts
from app.tutor.engine import FIRST_QUESTIONS, MORE_QUESTIONS
from app.tutor.language import PROMPT_NAMES
from app.tutor.models import Judgement, KeyPoint, Session, TopicPlan

STATUSES = ("covered", "missing", "wrong")
HISTORY_LINES = 12


class LLMJudge:
    def __init__(self, llm):
        self.llm = llm  # anything with ask_json(prompt, schema, name)

    def make_key_points(
        self, topic: str, level: str, confirmed: bool, conversation: str = "",
        preferred_lang: str = "", voice: str = "male",
    ) -> TopicPlan:
        # Fixed rules first (cached), then this conversation.
        prompt = (
            prompts.KEY_POINTS_RULES.format(language_rules=prompts.language_rules(voice)),
            prompts.KEY_POINTS_SITUATION.format(
                topic=topic,
                level=level or "not known",
                confirmed="yes" if confirmed else "no",
                conversation=conversation or "(nothing yet; these are the learner's first words)",
                app_language=_app_language_note(preferred_lang),
            ),
        )
        answer = self.llm.ask_json(prompt, prompts.KEY_POINTS_SCHEMA, "key_points")
        points = []
        for number, item in enumerate(answer.get("key_points") or [], start=1):
            if not isinstance(item, dict) or not str(item.get("statement", "")).strip():
                continue
            points.append(
                KeyPoint(
                    id=number,  # our own numbering, so ids are always 1, 2, 3...
                    statement=str(item["statement"]).strip(),
                    common_mistake=str(item.get("common_mistake", "")).strip(),
                )
            )
        return TopicPlan(
            status=str(answer.get("status", "unsure")),
            topic_clean=str(answer.get("topic_clean", "")).strip(),
            level=str(answer.get("level", "")).strip(),
            has_explanation=bool(answer.get("has_explanation")),
            reply_lang=str(answer.get("reply_lang") or "").strip(),
            reply=str(answer.get("reply") or "").strip(),
            narrow_subject=str(answer.get("narrow_subject", "")).strip(),
            nearby_topic=str(answer.get("nearby_topic", "")).strip(),
            key_points=points[:4],
        )

    def judge_turn(self, session: Session, transcript: str) -> Judgement:
        # Just after the learner agreed to more questions, the point asked
        # about last is already closed: the next move is a new question.
        asked = None if _just_agreed(session) else session.point(session.current_id)
        # The latest learner words are passed separately, so leave them out here.
        earlier = session.history[:-1][-HISTORY_LINES:]
        conversation = "\n".join(f"{who}: {text}" for who, text in earlier)
        rules = prompts.JUDGE_RULES.format(language_rules=prompts.language_rules(session.voice))
        details = prompts.JUDGE_SITUATION.format(
            topic=session.topic,
            level=session.level or "not given",
            key_points=prompts.format_key_points(
                [
                    {
                        "id": p.id,
                        "statement": p.statement,
                        "common_mistake": p.common_mistake,
                        "status": p.last_status if p.closed else "open, " + p.last_status,
                    }
                    for p in session.points
                ]
            ),
            conversation=conversation or "(nothing yet)",
            asked_about=(
                f"point {asked.id}: {asked.statement}"
                if asked
                else "none right now; the learner has just agreed to more questions"
                if _just_agreed(session)
                else "none; this is the learner's first explanation"
            ),
            # The number first, and the move it leads to, so the model never
            # has to count the hints itself.
            hints_given=_hints_given(asked),
            questions_asked=session.questions_asked,
            questions_note=_questions_note(session),
            app_language=_app_language_note(session.preferred_lang),
            conversation_language=PROMPT_NAMES.get(session.lang, "Hindi mixed with English"),
            transcript=transcript,
        )
        # Fixed rules first (cached), then this session.
        answer = self.llm.ask_json((rules, details), prompts.JUDGE_SCHEMA, "judgement")

        statuses, evidence = {}, {}
        for item in answer.get("points") or []:
            if isinstance(item, dict) and item.get("status") in STATUSES:
                try:
                    statuses[int(item["id"])] = item["status"]
                    evidence[int(item["id"])] = str(item.get("evidence") or "").strip()
                except (KeyError, TypeError, ValueError):
                    continue
        about = answer.get("about_point_id")
        unclear = answer.get("unclear_word")
        return Judgement(
            statuses=statuses,
            dont_know=bool(answer.get("dont_know")),
            off_topic=bool(answer.get("off_topic")),
            learner_asked=bool(answer.get("learner_asked")),
            learner_wants=str(answer.get("learner_wants") or "none"),
            wants_scope=str(answer.get("wants_scope") or "none"),
            reply_lang=str(answer.get("reply_lang") or session.lang),
            unclear_word=unclear if isinstance(unclear, dict) else None,
            move=str(answer.get("move") or ""),
            about_id=about if isinstance(about, int) else None,
            reply=str(answer.get("reply") or "").strip(),
            question=str(answer.get("question") or "").strip(),
            hint=str(answer.get("hint") or "").strip(),
            explanation=str(answer.get("explanation") or "").strip(),
            meaning=str(answer.get("learner_meaning") or "").strip(),
            evidence=evidence,
        )

    def write_support(self, session: Session, point: KeyPoint) -> None:
        learner_lines = [text for who, text in session.history if who == "learner"]
        prompt = prompts.SUPPORT_PROMPT.format(
            topic=session.topic,
            level=session.level or "not given",
            statement=point.statement,
            common_mistake=point.common_mistake or "none listed",
            conversation="\n".join(learner_lines[-4:]) or "(nothing yet)",
            language=PROMPT_NAMES.get(session.lang, "Hindi mixed with English"),
            language_rules=prompts.language_rules(session.voice),
        )
        answer = self.llm.ask_json(prompt, prompts.SUPPORT_SCHEMA, "support")
        point.question = str(answer.get("question") or "").strip()
        point.hint = str(answer.get("hint") or "").strip()
        point.hint2 = str(answer.get("hint2") or "").strip()
        point.explanation = str(answer.get("explanation") or "").strip() or point.explanation

    def write_recap(self, session: Session) -> dict:
        lines = []
        for point in session.points:
            # Usually written in the background straight after the first
            # explanation, when an open point simply has no result yet.
            outcome = point.outcome
            if outcome == "said_wrong" or (outcome == "open" and point.last_status == "wrong"):
                # The explanation adds one kind sentence that corrects it.
                how = "said something incorrect here"
                if outcome == "said_wrong":
                    how += " that was never sorted out"
                if point.wrong_words:
                    how += f': "{point.wrong_words}"'
            else:
                how = {
                    "own": "explained it in their own words",
                    "after_hint": "got it after a hint",
                    "told": "had it explained by the tutor",
                    "not_discussed": "was not asked about it",
                }.get(outcome, "did not explain it on their own")
            lines.append(f"{point.id}. {point.statement} (the learner {how})")
        prompt = prompts.RECAP_PROMPT.format(
            topic=session.topic,
            level=session.level or "not given",
            key_points="\n".join(lines),
            language=PROMPT_NAMES.get(session.lang, "Hindi mixed with English"),
            language_rules=prompts.language_rules(session.voice),
        )
        # Writing, not judging: the lightest thinking level keeps the wait short.
        answer = self.llm.ask_json(prompt, prompts.RECAP_SCHEMA, "recap", light=True)
        return {
            "explanation": str(answer.get("explanation") or "").strip(),
            "diagram_caption": str(answer.get("diagram_caption") or "").strip(),
            "labels": clean_labels(answer.get("point_labels"), len(session.points)),
            "svg": safe_svg(str(answer.get("svg") or "")),
        }


def clean_labels(labels, count: int) -> list[str]:
    """The short point labels in the learner's language, one per key point,
    or an empty list if they do not line up (the page then shows the
    English statements)."""
    if not isinstance(labels, list) or len(labels) != count:
        return []
    # A comma inside a label would blur the list when it is read out.
    tidy = [" ".join(str(label).replace(",", " ").split()).rstrip("।.").strip()[:90]
            for label in labels]
    return tidy if all(tidy) else []


def _app_language_note(preferred_lang: str) -> str:
    """Tells the model which language the learner picked in the app, if any."""
    if not preferred_lang:
        return "none chosen. Use the language the learner speaks."
    name = PROMPT_NAMES.get(preferred_lang, preferred_lang)
    return (
        f"{name}. The learner chose this language in the app. Set reply_lang to "
        f'"{preferred_lang}" and write your reply in it, even if they mix in other languages.'
    )


def _hints_given(asked) -> str:
    """The hints given so far on the point asked about, and what follows if
    the learner still has not got it. Told outright because the model used to
    explain after a single hint, mostly near the end of a session."""
    if asked is None:
        return "none (no point is being asked about)"
    count = len(asked.hints)
    nxt = {0: "hint1", 1: "hint2"}.get(count, "explain")
    said = (" They were: " + " | ".join(asked.hints)) if asked.hints else ""
    return (
        f"{count} so far.{said} So if this point is still not covered, your move "
        f"is {nxt}" + (", not explain." if nxt != "explain" else ".")
    )


def _just_agreed(session: Session) -> bool:
    """The learner has just said yes to "may I ask you more questions?" and
    none of the extra questions has been asked yet."""
    return (
        session.asked_for_more
        and session.phase == "follow_up"
        and session.questions_asked == session.questions_allowed - session.more_offered
    )


def _questions_note(session: Session) -> str:
    """Tells the model where the learner is in the session. No number of
    questions is ever announced to the learner (Shubham, 5 Dec 2026)."""
    allowed = session.questions_allowed
    asked = session.questions_asked
    if not allowed:
        return (
            f"This is the first explanation. You may ask about up to {FIRST_QUESTIONS} "
            "points for now."
        )
    if _just_agreed(session):
        return (
            f"You asked whether you may ask {session.more_offered} more, and the learner "
            "has just said yes. Ask about the next open point now (move \"ask\"), "
            f"after a word or two for the yes. You may ask about {allowed - asked} more."
        )
    if asked < allowed:
        return f"You may ask about {allowed - asked} more new point(s)."
    others = [
        p for p in session.points if not p.closed and p.id != session.current_id
    ]
    more = min(len(others), MORE_QUESTIONS)
    # The limit is on new points only. Without saying so, the model took it
    # as a sign to wrap up and explained after a single hint.
    hints_go_on = (
        " This changes nothing for the point you are asking about now: it still "
        "gets both hints before you explain it."
    )
    if session.asked_for_more or not more:
        return (
            "You have asked about all the points you may ask about. Ask about no new point."
            + hints_go_on
        )
    return (
        "You have asked about as many points as planned. When you would move on to a "
        "new point, do not ask about it: instead ask the learner whether you may ask "
        f"{more} more question{'s' if more > 1 else ''} (move \"ask_more\")." + hints_go_on
    )


_SVG_ALLOWED = {
    "svg", "g", "rect", "circle", "ellipse", "line", "polyline", "polygon",
    "path", "text", "tspan", "defs", "marker", "title",
}


def safe_svg(svg: str) -> str:
    """The diagram, or an empty string if it contains anything beyond plain
    shapes and text. The page also shows it only as an image, never as code."""
    svg = svg.strip()
    start, end = svg.find("<svg"), svg.rfind("</svg>")
    if start < 0 or end < 0:
        return ""
    svg = svg[start : end + len("</svg>")]
    if len(svg) > 30000:
        return ""
    lowered = svg.lower()
    if re.search(r"\bon[a-z]+\s*=|javascript:|<!|<\?|href\s*=|url\(\s*['\"]?\s*(?!#)", lowered):
        return ""
    for tag in re.findall(r"<\s*/?\s*([a-zA-Z][\w:-]*)", svg):
        if tag not in _SVG_ALLOWED:
            return ""
    return svg
