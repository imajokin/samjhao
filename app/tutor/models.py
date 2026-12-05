"""The data shapes the tutor works with."""

from dataclasses import dataclass, field
from typing import Protocol

# Result colours on the summary screen.
GREEN = "green"  # the learner explained it without a hint
AMBER = "amber"  # a hint was given, or the app explained it
SKIPPED = "skipped"  # not discussed: the question limit was reached, or the learner jumped ahead
# A point the learner got wrong and never sorted out is shown as AMBER too,
# never as "not discussed", and the full explanation corrects it (6 Dec 2026).


@dataclass
class KeyPoint:
    """One idea a correct explanation must include. Hidden until the summary."""

    id: int
    statement: str
    common_mistake: str = ""
    # Help text in the learner's language, written when first needed:
    support_lang: str = ""  # the language the four texts below are written in
    question: str = ""  # a question that leads toward the idea
    hint: str = ""  # a gentle hint: where to look
    hint2: str = ""  # a stronger hint: an everyday example, just short of the answer
    explanation: str = ""
    # What has happened in this session:
    result: str | None = None  # None while open, then GREEN or AMBER
    last_status: str = "missing"  # the judge's latest word: covered, missing, wrong
    hints: list[str] = field(default_factory=list)  # the hints given so far (two allowed)
    clarifies: int = 0  # times the learner asked us something about this point
    wrong_words: str = ""  # the learner's incorrect words for it, until they put it right

    @property
    def closed(self) -> bool:
        return self.result is not None

    @property
    def outcome(self) -> str:
        """What happened, in more detail than the three colours: own,
        after_hint, told, said_wrong, not_discussed, or open."""
        if self.result == GREEN:
            return "own"
        if self.result == SKIPPED:
            return "not_discussed"
        if self.result == AMBER:
            if self.last_status == "explained by the tutor":
                return "told"
            return "after_hint" if self.last_status == "covered" else "said_wrong"
        return "open"


@dataclass
class TopicPlan:
    """Call A's answer: is the topic usable, and what are its key points."""

    status: str  # ok, confirm, too_broad, not_a_concept, need_level, unsure
    topic_clean: str = ""
    level: str = ""
    has_explanation: bool = False  # the learner already explained in their first words
    reply_lang: str = ""
    reply: str = ""  # what the model wants to say next, in natural words
    narrow_subject: str = ""
    nearby_topic: str = ""
    key_points: list[KeyPoint] = field(default_factory=list)


@dataclass
class Judgement:
    """Call B's answer for one learner turn: the verdicts, and the reply."""

    statuses: dict[int, str]  # key point id -> covered, missing or wrong
    dont_know: bool = False
    off_topic: bool = False
    learner_asked: bool = False  # they asked us something instead of answering
    # What the learner asked us for: none, hint, answer, stop or unclear, and
    # for an answer whether it is this_point or the whole_topic.
    learner_wants: str = "none"
    wants_scope: str = "none"
    reply_lang: str = "hinglish"
    unclear_word: dict | None = None
    # The move the model made and the reply it wrote. The engine uses the
    # reply only if the move is the one its rules allow.
    move: str = ""  # ask, hint1, hint2, explain, ask_more, done, clarify, off_topic,
    # or one of the moves for the learner's own wish: stop, tell, tell_all, choice
    about_id: int | None = None  # the key point the reply's question is about
    reply: str = ""  # the whole spoken reply
    question: str = ""  # the question inside the reply
    hint: str = ""  # the hint inside the reply, if it gave one
    explanation: str = ""  # the explanation inside the reply, if it gave one
    meaning: str = ""  # what the model understood the learner to have said
    # The learner's own words the model quotes for each point it marks covered.
    # None means "not supplied" (the fake judge in tests).
    evidence: dict[int, str] | None = None


@dataclass
class Session:
    """One learner's conversation. Kept in memory only, then forgotten."""

    id: str
    voice: str = "male"  # the tutor's voice: male or female
    lang: str = "hinglish"  # hindi, hinglish, english, punjabi, telugu, kannada
    preferred_lang: str = ""  # the app language the learner picked, if any
    # topic -> level -> confirm -> explain -> follow_up -> (more) -> summary.
    # "more" means we asked "may I ask two more questions?" and wait for the answer.
    phase: str = "topic"
    topic_text: str = ""  # what the learner said
    first_words: str = ""  # their first words in full, in case they already explained
    topic: str = ""  # tidied topic
    level: str = ""
    pending_topic: str = ""  # a topic waiting for the learner's yes
    points: list[KeyPoint] = field(default_factory=list)
    current_id: int | None = None  # the key point being asked about
    last_question: str = ""
    not_heard_count: int = 0
    word_checks: int = 0  # times we asked "did you say X or Y?"
    held_words: str = ""  # the answer waiting for that word to be settled
    # No number of questions is announced. A few points are asked about first;
    # if more are open after that, the learner is asked whether we may ask more.
    questions_allowed: int = 0  # points we may ask about now (0 until the first explanation)
    questions_asked: int = 0  # how many we have asked about so far
    asked_for_more: bool = False  # we asked "may I ask more?" (asked once at most)
    more_offered: int = 0  # how many more we asked to ask
    choice_asked: bool = False  # we asked "shall I stop, or give a hint?" (once at most)
    ended_by: str = ""  # "stop" or "tell_all" if the learner's own words ended it
    recap: dict | None = None  # the full explanation and diagram, once written
    history: list[tuple[str, str]] = field(default_factory=list)  # (who, text)
    notes: list[dict] = field(default_factory=list)  # for the developer's viewer

    def point(self, point_id: int | None) -> KeyPoint | None:
        return next((p for p in self.points if p.id == point_id), None)

    def progress(self) -> dict:
        return {
            "done": sum(1 for p in self.points if p.closed),
            "total": len(self.points),
            # "Question 2". No total is shown: it can grow if the learner agrees.
            "question": self.questions_asked,
            "questions": self.questions_allowed,
            # Hints given on the open question, so the page can say what it is
            # doing while the learner waits (a hint, or explaining after two).
            "hints": len(current.hints) if (current := self.point(self.current_id)) else 0,
        }

    def summary(self) -> dict:
        return {
            "points": [
                # Every point has a result by now. If one did not, it was
                # never settled, so it must not claim the learner was helped.
                {"statement": p.statement, "result": p.result or SKIPPED, "outcome": p.outcome}
                for p in self.points
            ]
        }


class Judge(Protocol):
    """Anything that can make key points and judge a turn.

    The real one calls the language model. Tests use a fake one, so they run
    with no keys.
    """

    def make_key_points(
        self, topic: str, level: str, confirmed: bool, conversation: str = "",
        preferred_lang: str = "", voice: str = "male",
    ) -> TopicPlan: ...

    def judge_turn(self, session: Session, transcript: str) -> Judgement: ...

    def write_support(self, session: Session, point: KeyPoint) -> None:
        """Fills the point's question, hints and explanation in session.lang."""
        ...

    def write_recap(self, session: Session) -> dict:
        """The full explanation and a diagram for the summary screen."""
        ...
