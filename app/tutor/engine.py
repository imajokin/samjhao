"""The tutor engine: the rules of the conversation (HANDOVER.md 6.2).

The language model judges what the learner said and writes each reply in
natural, spoken words. This file decides which kind of reply is allowed
next: ask, first hint, stronger hint, explain, or finish. The model is told
the same rules, and its reply is used only if it made the same move this
file worked out. Otherwise ready phrases are used. That keeps the counting
honest and makes loops impossible:

- each key point gets two hints, the second one stronger than the first;
- "I don't know", silence, the give-up button and a missed answer all count
  the same: the learner is nudged to try once more and gets the next hint;
- only after both hints does the app explain the point and move on;
- the learner's own words come first (6 Dec 2026): "stop" ends the session
  at once, "just tell me" explains that point or everything, and asking for
  a hint gets the next hint without any persuading. A bare "बस" is asked
  about once ("shall I stop, or give a hint?");
- a point is green only if the learner explained it without a hint, and a
  point they got wrong is never shown as "not discussed";
- no number of questions is announced. A couple of points are asked about
  first. If more are still open, Samjhao asks whether it may ask a couple
  more, and the learner can say no and go straight to the full explanation.
"""

import uuid

from app.tutor.language import (
    PROMPT_NAMES,
    guess_language,
    is_yes,
    language_from_code,
    quote_is_from,
    wants_more,
    word_count,
)
from app.tutor.models import AMBER, GREEN, SKIPPED, Judge, Judgement, KeyPoint, Session
from app.tutor.strings import say

MIN_FIRST_EXPLANATION_WORDS = 5
MAX_HINTS = 2  # hints per key point before the app explains it
FIRST_QUESTIONS = 2  # points asked about before asking "may I ask more?"
MORE_QUESTIONS = 2  # the most extra points the learner can agree to
HISTORY_FOR_START = 8  # earlier lines shown to the model while the topic is settled
MIN_WORDS_TO_SWITCH_LANGUAGE = 6
MAX_WORD_CHECKS = 2  # times per session we may ask "did you say X or Y?"
MAX_CLARIFIES = 2  # times per point the learner may ask us something for free
GAVE_UP = "(the learner tapped the button: I don't know)"
NOT_HEARD_BEFORE_TEXT_BOX = 2


def new_session(voice: str = "male") -> Session:
    return Session(id=uuid.uuid4().hex, voice="female" if voice == "female" else "male")


def _say(session: Session, key: str, **values: str) -> str:
    """A fixed phrase in this learner's language and the chosen voice."""
    return say(key, session.lang, session.voice, **values)


class Tutor:
    def __init__(self, judge: Judge):
        self.judge = judge

    # ----- starting: topic, level, confirmation -----

    def start(
        self,
        session: Session,
        topic_text: str,
        level: str = "",
        language_code: str = "",
        app_language: str = "",
    ) -> dict:
        """The learner has said something to begin: a topic, a topic with its
        explanation, or just a few words."""
        if app_language in PROMPT_NAMES:
            session.preferred_lang = app_language
        if session.preferred_lang:
            # The learner picked the app language: Samjhao replies in it.
            session.lang = session.preferred_lang
        elif language_code:
            session.lang = language_from_code(language_code, topic_text)
        else:
            session.lang = guess_language(topic_text)
        session.topic_text = (topic_text or "").strip()
        session.level = (level or session.level or "").strip()
        if not session.topic_text:
            session.phase = "topic"
            return self._reply(session, "retry_audio", _say(session, "not_heard"))
        # Everything said before the topic is settled counts toward the first
        # explanation, in case they started explaining straight away.
        session.first_words = _join(session.first_words, session.topic_text)
        return self._plan(session, confirmed=False)

    def _plan(self, session: Session, confirmed: bool) -> dict:
        """Asks the model what the learner wants to explain, and for the key
        points once that is clear. The model also writes what to say next;
        the fixed phrases are only the backup."""
        earlier = "\n".join(f"{who}: {text}" for who, text in session.history[-HISTORY_FOR_START:])
        session.history.append(("learner", session.topic_text))
        plan = self.judge.make_key_points(
            session.topic_text, session.level, confirmed, earlier, session.preferred_lang,
            session.voice,
        )
        if plan.reply_lang and not session.preferred_lang:
            session.lang = plan.reply_lang
        if plan.level and not session.level:
            session.level = plan.level
        topic = plan.topic_clean or session.topic_text

        if plan.status == "confirm":
            session.phase, session.pending_topic = "confirm", topic
            text = plan.reply or _say(session, "confirm_topic", topic=topic)
            return self._reply(session, "confirm_topic", text)
        if plan.status == "too_broad":
            session.phase = "topic"
            subject = plan.narrow_subject or topic
            text = plan.reply or _say(session, "narrow_topic", subject=subject)
            return self._reply(session, "narrow_topic", text)
        if plan.status == "not_a_concept":
            session.phase = "topic"
            return self._reply(session, "narrow_topic", plan.reply or _say(session, "home_open"))
        if plan.status == "need_level":
            session.phase, session.topic_text = "level", topic
            return self._reply(session, "ask_level", plan.reply or _say(session, "ask_level"))
        if plan.status == "unsure" or not plan.key_points:
            # Never guess the key points.
            if plan.nearby_topic:
                session.phase, session.pending_topic = "confirm", plan.nearby_topic
                text = plan.reply or _say(session, "unsure_topic", nearby=plan.nearby_topic)
                return self._reply(session, "unsure_topic", text)
            session.phase = "topic"
            return self._reply(session, "narrow_topic", plan.reply or _say(session, "home_open"))

        session.topic = topic
        session.points = plan.key_points
        session.phase = "explain"
        session.current_id = None
        session.not_heard_count = 0
        session.last_question = plan.reply or _say(session, "start_explain")

        # If the learner already explained while naming the topic, judge that
        # straight away. Asking them to explain again would waste a turn.
        words, session.first_words = session.first_words, ""
        if plan.has_explanation and word_count(words) >= MIN_FIRST_EXPLANATION_WORDS:
            session.history.pop()  # turn() records these words itself
            return self.turn(session, words)
        return self._reply(session, "start_explain", session.last_question)

    # ----- every later turn -----

    def turn(
        self,
        session: Session,
        transcript: str,
        heard_ok: bool = True,
        silent: bool = False,
    ) -> dict:
        """The learner has spoken, or tapped "I don't know"."""
        transcript = (transcript or "").strip()

        if session.phase == "summary":
            return self._finish(session, "")
        if session.phase in ("topic", "level", "confirm"):
            return self._setup_turn(session, transcript)

        # We asked "may I ask you two more questions?". A no (spoken, or the
        # "I don't know" button) ends the session with the full explanation.
        # Anything else is a yes, and the next point is judged as usual.
        agreed = False
        if session.phase == "more":
            if silent or (transcript and not wants_more(transcript)):
                if transcript:
                    session.history.append(("learner", transcript))
                return self._finish(session, _say(session, "more_declined"))
            if not heard_ok or not transcript:
                return self._not_heard(session)
            session.questions_allowed += session.more_offered
            session.phase = "follow_up"
            agreed = True

        gave_up = silent and session.phase == "follow_up"
        if transcript and session.held_words and not gave_up:
            # They have just told us which word they meant. Judge the answer
            # that was waiting, together with that.
            transcript = f"{session.held_words}\n(Asked which word they meant, the learner said: {transcript})"
            session.held_words = ""
        if gave_up:
            transcript = GAVE_UP
        else:
            too_short = (
                session.phase == "explain"
                and word_count(transcript) < MIN_FIRST_EXPLANATION_WORDS
            )
            if not heard_ok or not transcript or too_short:
                return self._not_heard(session)
        session.not_heard_count = 0

        session.history.append(("learner", transcript))
        judgement = self.judge.judge_turn(session, transcript)
        # The conversation keeps its language. It changes only when the learner
        # says a full sentence in another one; a short answer such as
        # "a gravitational force" must not turn a Hindi session into English.
        said_enough = word_count(transcript) >= MIN_WORDS_TO_SWITCH_LANGUAGE
        first_explanation = session.phase == "explain"
        if not session.preferred_lang and not gave_up and (said_enough or first_explanation):
            session.lang = judgement.reply_lang or session.lang
        asked = session.point(session.current_id)

        # What the learner asked for comes before every teaching rule below.
        # "पता नहीं" is not a request: it still gets the hints.
        wish = "none" if gave_up else judgement.learner_wants
        open_question = asked is not None and not asked.closed
        if wish in ("stop", "answer") or (
            wish == "unclear" and open_question and not session.choice_asked
        ):
            self._record(session, judgement)
            return self._grant(session, judgement, asked, wish)
        if wish == "hint":
            # Asking for a hint is neither a question to answer for free nor
            # a change of subject: it simply gets the next hint.
            judgement.learner_asked = False
            judgement.off_topic = False

        if judgement.off_topic and not gave_up:
            written = judgement.reply if judgement.move == "off_topic" else ""
            text = written or _join(_say(session, "off_topic"), session.last_question)
            return self._reply(session, "off_topic", text, judgement)

        # The verdict hangs on one word that may have been misheard. Ask about
        # that word first, judge nothing yet, and use up no hint.
        unclear = judgement.unclear_word or {}
        heard, likely = str(unclear.get("heard", "")).strip(), str(unclear.get("likely", "")).strip()
        if heard and likely and heard != likely and not gave_up and session.word_checks < MAX_WORD_CHECKS:
            session.word_checks += 1
            session.held_words = session.history.pop()[1]  # judged on the next turn
            text = _say(session, "confirm_word", a=heard, b=likely)
            return self._reply(session, "confirm_word", text, judgement)

        self._record(session, judgement)

        # The learner asked us something instead of answering. Answer it; no
        # hint is used up. Allowed a couple of times per point.
        if (
            judgement.learner_asked
            and not gave_up
            and asked is not None
            and not asked.closed
            and asked.clarifies < MAX_CLARIFIES
        ):
            asked.clarifies += 1
            written = judgement.reply if judgement.move == "clarify" else ""
            text = written or _join(_say(session, "say_more"), session.last_question)
            return self._reply(session, "follow_up", text, judgement)

        # ----- which move do the rules allow? -----
        if session.phase == "explain" or asked is None or asked.closed:
            first = session.phase == "explain"
            session.phase = "follow_up"
            gap = self._pick_gap(session)
            if judgement.move == "ask":
                gap = self._agree_on_gap(session, judgement, gap)
            lead = "" if first or agreed else _say(session, "correct")
            if gap:
                return self._ask(session, gap, lead, self._written(judgement, "ask", gap), judgement)
            more = self._more_to_offer(session)
            if more:
                written = self._written(judgement, "ask_more", None)
                return self._offer_more(session, more, lead, written, judgement)
            return self._finish(session, lead, self._written(judgement, "done", None), judgement)

        if len(asked.hints) < MAX_HINTS:
            return self._hint(session, asked, self._written_hint(judgement, asked), judgement)

        # Both hints are used: explain this point and move on.
        asked.result = AMBER
        asked.last_status = "explained by the tutor"
        gap = self._pick_gap(session)
        if judgement.move == "explain":
            gap = self._agree_on_gap(session, judgement, gap)
        more = 0 if gap else self._more_to_offer(session)
        # After explaining, the reply asks about the next point, asks whether
        # it may ask more ("ask_more"), or closes.
        written = self._written(judgement, "ask_more" if more else "explain", gap)
        lead = ""
        if not written:
            # The model's reply cannot be used, so build one from ready parts.
            # Help text costs a second call to the model and a few more seconds
            # of waiting, so it is fetched only when no explanation is at hand.
            if not judgement.explanation and not asked.explanation:
                self._support(session, asked)
            lead = _join(_say(session, "explain_lead"), judgement.explanation or asked.explanation)
        if more:
            return self._offer_more(session, more, lead, written, judgement)
        if not gap:
            return self._finish(session, lead, written, judgement)
        reply = self._ask(session, gap, lead, written, judgement)
        reply["action"] = "app_explains"
        return reply

    def _grant(
        self, session: Session, judgement: Judgement, asked: KeyPoint | None, wish: str
    ) -> dict:
        """Does what the learner asked for: stop, tell them everything, tell
        them the point in front of them, or ask which they meant."""
        if wish == "unclear":
            session.choice_asked = True
            written = judgement.reply if judgement.move == "choice" else ""
            # last_question stays the real question, for when it is asked again.
            return self._reply(session, "follow_up", written or _say(session, "stop_or_hint"), judgement)

        this_point = (
            wish == "answer"
            and judgement.wants_scope == "this_point"
            and asked is not None
            and not asked.closed
        )
        if not this_point:
            wish = "tell_all" if wish == "answer" else wish
            session.ended_by = wish
            written = judgement.reply if judgement.move == wish else ""
            ready = _say(session, "stop_ok" if wish == "stop" else "tell_all_ok")
            return self._finish(session, "", written or ready, judgement)

        # Explain this one point, with no hints first, then let them choose:
        # one more question, or the full explanation.
        asked.result = AMBER
        asked.last_status = "explained by the tutor"
        left = [p for p in session.points if not p.closed]
        written = ""
        if judgement.move == "tell" and judgement.about_id in (None, asked.id):
            written = judgement.reply if left else (judgement.explanation or judgement.reply)
        if not written:
            if not judgement.explanation and not asked.explanation:
                self._support(session, asked)
            explained = judgement.explanation or asked.explanation
            written = _join(explained, _say(session, "tell_more") if left else "")
        if not left:
            return self._finish(session, "", written, judgement)
        session.phase = "more"
        session.asked_for_more = True
        session.more_offered = 1
        session.questions_allowed = session.questions_asked
        session.last_question = written
        return self._reply(session, "ask_more", written, judgement)

    def finish_now(self, session: Session) -> dict:
        """The learner asked to jump straight to the full explanation."""
        if session.phase not in ("explain", "follow_up", "more", "summary") or not session.points:
            return self._reply(session, "narrow_topic", _say(session, "home_open"))
        if session.phase == "summary":
            reply = self._reply(session, "done", "")
            reply["summary"] = session.summary()
            return reply
        return self._finish(session, _say(session, "jump_to_explanation"))

    def _setup_turn(self, session: Session, transcript: str) -> dict:
        """Turns before the explanation starts: the learner is still telling
        us what they want to explain, or answering a question about it."""
        if not transcript:
            return self._reply(session, "retry_audio", _say(session, "not_heard"))
        if session.phase == "level":
            session.level = transcript
            return self._plan(session, confirmed=False)
        if session.phase == "confirm" and is_yes(transcript):
            session.topic_text = session.pending_topic
            return self._plan(session, confirmed=True)
        # Anything else is simply the next thing they said. The model reads it
        # together with the conversation so far.
        return self.start(session, transcript, session.level)

    # ----- the counting rules -----

    def _record(self, session: Session, judgement: Judgement) -> None:
        """Writes the judge's verdicts onto the key points."""
        spoken = [text for who, text in session.history if who == "learner"]
        for point in session.points:
            status = judgement.statuses.get(point.id)
            if status is None:
                continue
            # A point is credited only if the words quoted for it can be found
            # in what the learner actually said. Otherwise it stays open.
            if (
                status == "covered"
                and not point.closed
                and judgement.evidence is not None
                and not quote_is_from(judgement.evidence.get(point.id, ""), spoken)
            ):
                status = "missing"
                judgement.statuses[point.id] = "missing"
            if point.closed:
                # A point the learner explained can reopen only if they now
                # contradict it. A point the app explained stays closed.
                learner_covered = point.last_status == "covered"
                if status == "wrong" and learner_covered and len(point.hints) < MAX_HINTS:
                    point.result = None
                    point.last_status = "wrong"
                    point.wrong_words = self._wrong_words(judgement, point, spoken)
                continue
            point.last_status = status
            if status == "wrong":
                # Kept so the full explanation can gently correct it, and so
                # the summary never calls it "not discussed".
                point.wrong_words = self._wrong_words(judgement, point, spoken)
            if status == "covered":
                # Green only when no hint was needed for this point.
                point.result = AMBER if point.hints else GREEN
                point.wrong_words = ""

    @staticmethod
    def _wrong_words(judgement: Judgement, point: KeyPoint, spoken: list[str]) -> str:
        """The learner's incorrect words for a point, only if they really
        said them; otherwise the words kept from before."""
        quote = (judgement.evidence or {}).get(point.id, "")
        return quote if quote and quote_is_from(quote, spoken) else point.wrong_words

    def _pick_gap(self, session: Session) -> KeyPoint | None:
        """A point the learner got wrong comes before one they skipped. Only
        as many points as allowed are asked about; the rest are left for the
        full explanation at the end."""
        open_points = [p for p in session.points if not p.closed]
        if not session.questions_allowed:
            session.questions_allowed = FIRST_QUESTIONS
        if session.questions_asked >= session.questions_allowed:
            return None
        wrong = [p for p in open_points if p.last_status == "wrong"]
        return (wrong or open_points or [None])[0]

    def _agree_on_gap(
        self, session: Session, judgement: Judgement, gap: KeyPoint | None
    ) -> KeyPoint | None:
        """The model may move on to a different open point than the one we
        picked. That is fine, and its reply is then used, as long as the
        point is still open and a point the learner got wrong is not passed
        over. Before, any other choice threw the model's reply away."""
        if gap is None or judgement.about_id in (None, gap.id):
            return gap
        chosen = session.point(judgement.about_id)
        if chosen is None or chosen.closed:
            return gap
        if gap.last_status == "wrong" and chosen.last_status != "wrong":
            return gap
        return chosen

    def _more_to_offer(self, session: Session) -> int:
        """How many more questions to ask permission for: none if we already
        asked once, or if nothing is left open."""
        if session.asked_for_more:
            return 0
        open_points = [p for p in session.points if not p.closed]
        return min(len(open_points), MORE_QUESTIONS)

    def _offer_more(
        self, session: Session, more: int, lead: str, written: str, judgement: Judgement
    ) -> dict:
        """Asks "may I ask you two more questions?". The learner may say no."""
        session.phase = "more"
        session.asked_for_more = True
        session.more_offered = more
        ready = _say(session, "ask_one_more" if more == 1 else "ask_two_more")
        text = written or _join(lead, ready)
        session.last_question = text
        return self._reply(session, "ask_more", text, judgement)

    def _written(self, judgement: Judgement, move: str, about: KeyPoint | None) -> str:
        """The model's own reply, but only if it made the move the rules allow
        and is talking about the right point. Otherwise an empty string."""
        same_point = judgement.about_id == (about.id if about else None)
        if judgement.move == move and same_point:
            return judgement.reply
        return ""

    def _written_hint(self, judgement: Judgement, point: KeyPoint) -> str:
        """The model's own hint, if it gave one about the right point. The
        engine keeps the count of hints, so a model that called its hint
        "hint1" when it was the second one (or the other way round) still gets
        its reply used. Throwing it away meant a slower, stitched-together reply."""
        if judgement.move in ("hint1", "hint2") and judgement.about_id == point.id:
            return judgement.reply
        return ""

    def _ask(
        self, session: Session, gap: KeyPoint, lead: str, written: str, judgement: Judgement
    ) -> dict:
        """Asks about the next open point."""
        session.current_id = gap.id
        session.questions_asked += 1
        if written:
            session.last_question = judgement.question or written
            return self._reply(session, "follow_up", written, judgement)
        self._support(session, gap)
        session.last_question = gap.question or _say(session, "say_more")
        return self._reply(session, "follow_up", _join(lead, session.last_question), judgement)

    def _hint(
        self, session: Session, point: KeyPoint, written: str, judgement: Judgement
    ) -> dict:
        """A nudge to try once more, with the next hint. The learner may give
        up, but only after both hints does the app explain."""
        first = not point.hints
        # The hint is counted even if the model left its copy of the hint empty.
        given = judgement.hint or written
        if written and given not in point.hints:
            point.hints.append(given)
            session.last_question = judgement.question or session.last_question
            return self._reply(session, "hint", written, judgement)
        # Ready phrases, if the model's reply cannot be used.
        self._support(session, point)
        hint = next(
            (h for h in ([point.hint, point.hint2] if first else [point.hint2, point.hint])
             if h and h not in point.hints),
            "",
        )
        point.hints.append(hint or "-")
        nudge = _say(session, "nudge_first" if first else "nudge_again")
        # A ready hint often ends in a question of its own. Asking the last
        # question again after it would put two questions back to back.
        again = "" if "?" in hint else session.last_question
        text = _join(nudge, hint, again)
        return self._reply(session, "hint", text, judgement)

    def _support(self, session: Session, point: KeyPoint) -> None:
        """Makes sure the point has a question, hints and an explanation in the
        language the learner is using now. Written once, when first needed."""
        if point.support_lang == session.lang:
            return
        self.judge.write_support(session, point)
        point.support_lang = session.lang

    def _not_heard(self, session: Session) -> dict:
        """Nothing usable was heard. Earlier progress is kept."""
        session.not_heard_count += 1
        text = _say(session, "not_heard")
        if session.not_heard_count >= NOT_HEARD_BEFORE_TEXT_BOX:
            return self._reply(session, "show_text_box", text)
        return self._reply(session, "retry_audio", text)

    def _finish(
        self, session: Session, lead: str, written: str = "", judgement: Judgement | None = None
    ) -> dict:
        session.phase = "summary"
        session.current_id = None
        for point in session.points:
            if point.closed:
                continue
            if point.last_status == "wrong" or point.wrong_words:
                # They said something incorrect that was never sorted out.
                # Shown as "needed help", and the full explanation corrects it.
                point.result, point.last_status = AMBER, "wrong"
            else:
                point.result = SKIPPED  # never came up: no credit, no blame
        all_green = all(p.result == GREEN for p in session.points)
        closing = _say(session, "done" if all_green else "done_with_help")
        reply = self._reply(session, "done", written or _join(lead, closing), judgement)
        reply["summary"] = session.summary()
        return reply

    def _reply(
        self, session: Session, action: str, text: str, judgement: Judgement | None = None
    ) -> dict:
        session.history.append(("tutor", text))
        # Notes for the developer's viewer. Kept in memory only, like the session.
        session.notes.append({
            "action": action,
            "text": text,
            "model_move": judgement.move if judgement else "",
            "model_about": judgement.about_id if judgement else None,
            "asking_about": session.current_id,
            "used_model_reply": bool(judgement and judgement.reply and text == judgement.reply),
            "learner_wants": judgement.learner_wants if judgement else "",
            "meaning": judgement.meaning if judgement else "",
            "statuses": dict(judgement.statuses) if judgement else {},
            "evidence": dict(judgement.evidence or {}) if judgement else {},
        })
        return {
            "action": action,
            "text": text,
            "lang": session.lang,
            "progress": session.progress(),
        }


def spoken_summary(session: Session, labels: list[str]) -> str:
    """What Samjhao says once the full explanation is ready: what the learner
    explained on their own, where they needed help, and what was not
    discussed, from the short labels written in the learner's language."""
    if len(labels) != len(session.points):
        return _say(session, "summary_end")
    groups: dict[str, list[str]] = {GREEN: [], AMBER: [], SKIPPED: []}
    for point, label in zip(session.points, labels):
        groups.get(point.result or SKIPPED, groups[AMBER]).append(label)
    lines = [
        _say(session, key, items=_listed(session, groups[result]))
        for result, key in ((GREEN, "summary_green"), (AMBER, "summary_amber"),
                            (SKIPPED, "summary_skipped"))
        if groups[result]
    ]
    return _join(*lines, _say(session, "summary_end"))


def _listed(session: Session, items: list[str]) -> str:
    """"A, B और C" in the learner's language."""
    if len(items) == 1:
        return items[0]
    return f"{', '.join(items[:-1])} {_say(session, 'and_word')} {items[-1]}"


def _join(*parts: str) -> str:
    return " ".join(part.strip() for part in parts if part and part.strip())
