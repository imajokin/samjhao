"""Tests for the rules of the conversation.

They use a fake judge with scripted answers, so they need no keys.
Run with:  python -m unittest discover -s tests -v
"""

import unittest

from app.tutor.engine import GAVE_UP, Tutor, new_session
from app.tutor.models import AMBER, GREEN, SKIPPED, Judgement, KeyPoint, TopicPlan

LONG = "the moon goes around the earth and we see its lit half"


def moon_points() -> list[KeyPoint]:
    return [
        KeyPoint(1, "The moon reflects sunlight.", question="Q1?", hint="H1.",
                 hint2="H1 stronger.", explanation="E1."),
        KeyPoint(2, "Half the moon is always lit.", question="Q2?", hint="H2.",
                 hint2="H2 stronger.", explanation="E2."),
        KeyPoint(3, "The moon orbits the Earth.", question="Q3?", hint="H3.",
                 hint2="H3 stronger.", explanation="E3."),
    ]


class FakeJudge:
    """Gives back the answers a test has lined up, in order."""

    def __init__(self, plans=None, turns=None):
        self.plans = list(plans or [TopicPlan("ok", "Moon phases", "Class 8", key_points=moon_points())])
        self.turns = list(turns or [])
        self.plan_calls = []
        self.conversations = []
        self.heard = []
        self.support_calls = 0
        self.voices = []

    def make_key_points(self, topic, level, confirmed, conversation="", preferred_lang="", voice="male"):
        self.plan_calls.append((topic, level, confirmed))
        self.voices.append(voice)
        self.conversations.append(conversation)
        return self.plans.pop(0)

    def write_recap(self, session):
        return {"explanation": "The whole idea.", "diagram_caption": "A picture.",
                "svg": "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 400 300'></svg>"}

    def write_support(self, session, point):
        self.support_calls += 1

    def judge_turn(self, session, transcript):
        self.heard.append(transcript)
        return self.turns.pop(0)


def verdict(covered=(), wrong=(), move="", about=None, reply="", **extra) -> Judgement:
    """A judgement over the three moon points, with the model's own reply."""
    statuses = {i: "missing" for i in (1, 2, 3)}
    statuses.update({i: "covered" for i in covered})
    statuses.update({i: "wrong" for i in wrong})
    return Judgement(statuses, move=move, about_id=about, reply=reply, **extra)


def ask(covered, about, reply="Model question?"):
    return verdict(covered=covered, move="ask", about=about, reply=reply, question=reply)


def hint(covered, about, number, text):
    return verdict(covered=covered, move=f"hint{number}", about=about,
                   reply=f"Model says: {text}", hint=text)


def started(turns):
    """A session that has reached the "explain" step."""
    tutor = Tutor(FakeJudge(turns=turns))
    session = new_session()
    reply = tutor.start(session, "Why the moon has phases", "Class 8")
    assert reply["action"] == "start_explain"
    return tutor, session


def results(session):
    return [p.result for p in session.points]


class CoreFlow(unittest.TestCase):
    def test_all_points_covered_first_time(self):
        tutor, session = started([verdict(covered=(1, 2, 3), move="done", reply="Lovely, all clear.")])
        reply = tutor.turn(session, LONG)
        self.assertEqual(reply["action"], "done")
        self.assertEqual(reply["text"], "Lovely, all clear.")
        self.assertEqual(results(session), [GREEN, GREEN, GREEN])
        self.assertEqual((reply["progress"]["done"], reply["progress"]["total"]), (3, 3))
        self.assertEqual(len(reply["summary"]["points"]), 3)

    def test_the_models_own_reply_is_spoken_when_it_follows_the_rules(self):
        tutor, session = started([ask((1, 2), 3, "Nice. And where does the moon travel?")])
        reply = tutor.turn(session, LONG)
        self.assertEqual(reply["action"], "follow_up")
        self.assertEqual(reply["text"], "Nice. And where does the moon travel?")
        self.assertEqual(session.current_id, 3)

    def test_one_miss_then_covered_is_green(self):
        tutor, session = started([ask((1, 2), 3), verdict(covered=(1, 2, 3), move="done", reply="Done!")])
        tutor.turn(session, LONG)
        reply = tutor.turn(session, "around the earth")
        self.assertEqual(reply["action"], "done")
        self.assertEqual(results(session), [GREEN, GREEN, GREEN])

    def test_hint_then_covered_is_amber(self):
        tutor, session = started([
            ask((1, 2), 3),
            hint((1, 2), 3, 1, "Think about its path."),
            verdict(covered=(1, 2, 3), move="done", reply="There you go."),
        ])
        tutor.turn(session, LONG)
        reply = tutor.turn(session, "it just changes")
        self.assertEqual(reply["action"], "hint")
        self.assertEqual(reply["text"], "Model says: Think about its path.")
        reply = tutor.turn(session, "it goes around the earth")
        self.assertEqual(reply["action"], "done")
        self.assertEqual(results(session), [GREEN, GREEN, AMBER])

    def test_two_hints_then_the_explanation(self):
        tutor, session = started([
            ask((1,), 2),
            hint((1,), 2, 1, "first hint"),
            hint((1,), 2, 2, "stronger hint"),
            verdict(covered=(1,), move="explain", about=3,
                    reply="Good try. Here is the idea. Now, where does it travel?",
                    explanation="Here is the idea.", question="Now, where does it travel?"),
            verdict(covered=(1, 3), move="done", reply="Well done."),
        ])
        tutor.turn(session, LONG)
        self.assertEqual(tutor.turn(session, "not sure")["action"], "hint")
        self.assertEqual(tutor.turn(session, "a guess")["action"], "hint")
        self.assertIsNone(session.point(2).result)  # still open after two hints
        third = tutor.turn(session, "another guess")
        self.assertEqual(third["action"], "app_explains")
        self.assertIn("Here is the idea.", third["text"])
        self.assertEqual(session.point(2).result, AMBER)
        self.assertEqual(session.current_id, 3)
        reply = tutor.turn(session, "it orbits the earth")
        self.assertEqual(reply["action"], "done")
        self.assertEqual(results(session), [GREEN, AMBER, GREEN])

    def test_a_point_covered_after_hints_is_amber_never_green(self):
        tutor, session = started([
            ask((1, 2), 3),
            hint((1, 2), 3, 1, "one"),
            hint((1, 2), 3, 2, "two"),
            verdict(covered=(1, 2, 3), move="done", reply="Yes, it orbits."),
        ])
        tutor.turn(session, LONG)
        tutor.turn(session, "guess one")
        tutor.turn(session, "guess two")
        reply = tutor.turn(session, "oh so it orbits")
        self.assertEqual(reply["action"], "done")
        self.assertEqual(session.point(3).result, AMBER)


class TheRulesWin(unittest.TestCase):
    """The model writes the words, but it cannot change the move."""

    def test_model_cannot_explain_before_both_hints(self):
        early = verdict(covered=(1, 2), move="explain", about=None,
                        reply="The answer is: it orbits the Earth.")
        tutor, session = started([ask((1, 2), 3), early])
        tutor.turn(session, LONG)
        reply = tutor.turn(session, "pata nahi")
        self.assertEqual(reply["action"], "hint")
        self.assertNotIn("orbits the Earth", reply["text"])
        self.assertIn("H3.", reply["text"])  # the ready hint is used instead
        self.assertIsNone(session.point(3).result)

    def test_model_cannot_ask_about_the_wrong_point(self):
        tutor, session = started([verdict(wrong=(3,), move="ask", about=1, reply="About point one?")])
        reply = tutor.turn(session, LONG)
        self.assertEqual(session.current_id, 3)  # a wrong point comes first
        self.assertEqual(reply["text"], "Q3?")

    def test_model_cannot_finish_while_a_point_is_open(self):
        tutor, session = started([verdict(covered=(1, 2), move="done", reply="All done!")])
        reply = tutor.turn(session, LONG)
        self.assertEqual(reply["action"], "follow_up")
        self.assertNotEqual(reply["text"], "All done!")

    def test_the_same_hint_is_never_given_twice(self):
        tutor, session = started([
            ask((1, 2), 3),
            hint((1, 2), 3, 1, "same hint"),
            hint((1, 2), 3, 2, "same hint"),
        ])
        tutor.turn(session, LONG)
        tutor.turn(session, "guess")
        reply = tutor.turn(session, "guess again")
        self.assertEqual(reply["action"], "hint")
        self.assertEqual(session.point(3).hints, ["same hint", "H3 stronger."])


class GivingUp(unittest.TestCase):
    """The learner may give up, but is nudged to try twice first."""

    def test_pata_nahi_gets_a_hint_not_the_answer(self):
        tutor, session = started([ask((1, 2), 3), hint((1, 2), 3, 1, "small pointer")])
        tutor.turn(session, LONG)
        reply = tutor.turn(session, "pata nahi")
        self.assertEqual(reply["action"], "hint")
        self.assertIsNone(session.point(3).result)

    def test_give_up_button_goes_to_the_judge_and_takes_three_taps(self):
        tutor, session = started([
            ask((1, 2), 3),
            hint((1, 2), 3, 1, "one"),
            hint((1, 2), 3, 2, "two"),
            verdict(covered=(1, 2), move="explain", reply="Good effort. It orbits the Earth."),
        ])
        tutor.turn(session, LONG)
        self.assertEqual(tutor.turn(session, "", silent=True)["action"], "hint")
        self.assertEqual(tutor.judge.heard[-1], GAVE_UP)
        self.assertEqual(tutor.turn(session, "", silent=True)["action"], "hint")
        third = tutor.turn(session, "", silent=True)
        self.assertEqual(third["action"], "done")
        self.assertEqual(third["text"], "Good effort. It orbits the Earth.")
        self.assertEqual(session.point(3).result, AMBER)

    def test_ready_phrases_nudge_when_the_model_reply_cannot_be_used(self):
        blank = verdict(covered=(1, 2))  # the model gave no usable move
        tutor, session = started([ask((1, 2), 3), blank, blank, blank])
        tutor.turn(session, LONG)
        first = tutor.turn(session, "", silent=True)
        self.assertIn("H3.", first["text"])
        self.assertIn("कोशिश", first["text"])
        second = tutor.turn(session, "", silent=True)
        self.assertIn("H3 stronger.", second["text"])
        self.assertNotIn("हार मत मानो", second["text"])  # 6 Dec 2026: never "don't give up"
        self.assertIn("आसान", second["text"])
        third = tutor.turn(session, "", silent=True)
        self.assertEqual(third["action"], "done")
        self.assertIn("E3.", third["text"])

    def test_asking_the_tutor_something_uses_no_hint(self):
        question = verdict(covered=(1, 2), move="clarify", about=3, learner_asked=True,
                           reply="I mean its journey in space. Where does it go?")
        tutor, session = started([ask((1, 2), 3), question])
        tutor.turn(session, LONG)
        reply = tutor.turn(session, "what do you mean by travel?")
        self.assertEqual(reply["action"], "follow_up")
        self.assertEqual(reply["text"], "I mean its journey in space. Where does it go?")
        self.assertEqual(session.point(3).hints, [])

    def test_asking_again_and_again_does_not_loop_forever(self):
        question = verdict(covered=(1, 2), move="clarify", about=3, learner_asked=True, reply="R?")
        tutor, session = started([ask((1, 2), 3), question, question, question])
        tutor.turn(session, LONG)
        tutor.turn(session, "what?")
        tutor.turn(session, "what?")
        third = tutor.turn(session, "what?")
        self.assertEqual(third["action"], "hint")  # after two free questions, hints start


class Evidence(unittest.TestCase):
    """A green mark must trace back to something the learner said."""

    def test_point_is_not_credited_when_the_quote_is_not_the_learners_words(self):
        claim = verdict(covered=(1, 2, 3), move="done", reply="All clear!")
        claim.evidence = {1: "the moon reflects sunlight", 2: LONG, 3: LONG}
        tutor, session = started([claim])
        reply = tutor.turn(session, LONG)  # the learner never mentioned reflecting
        self.assertIsNone(session.point(1).result)
        self.assertEqual(results(session)[1:], [GREEN, GREEN])
        self.assertEqual(reply["action"], "follow_up")  # not "done"
        self.assertEqual(session.current_id, 1)

    def test_point_with_no_quote_is_not_credited(self):
        claim = verdict(covered=(1, 2, 3), move="done", reply="All clear!")
        claim.evidence = {1: "", 2: LONG, 3: LONG}
        tutor, session = started([claim])
        tutor.turn(session, LONG)
        self.assertIsNone(session.point(1).result)

    def test_point_is_credited_when_the_quote_matches(self):
        claim = verdict(covered=(1, 2, 3), move="done", reply="All clear!")
        claim.evidence = {1: "we see its lit half", 2: "moon goes around the earth", 3: LONG}
        tutor, session = started([claim])
        reply = tutor.turn(session, LONG)
        self.assertEqual(reply["action"], "done")
        self.assertEqual(results(session), [GREEN, GREEN, GREEN])

    def test_a_doubtful_word_is_checked_before_anything_is_judged(self):
        doubtful = verdict(covered=(1, 2, 3), move="done", reply="All clear!",
                           unclear_word={"heard": "son", "likely": "sun"})
        tutor, session = started([doubtful, verdict(covered=(1, 2, 3), move="done", reply="Great.")])
        reply = tutor.turn(session, LONG)
        self.assertEqual(reply["action"], "confirm_word")
        self.assertIn("son", reply["text"])
        self.assertIn("sun", reply["text"])
        self.assertEqual(results(session), [None, None, None])  # nothing judged yet
        self.assertEqual(tutor.turn(session, "sun")["action"], "done")

    def test_word_checks_cannot_loop(self):
        doubtful = verdict(covered=(1, 2), move="ask", about=3, reply="Q?",
                           unclear_word={"heard": "son", "likely": "sun"})
        tutor, session = started([doubtful, doubtful, doubtful])
        tutor.turn(session, LONG)
        tutor.turn(session, "son")
        self.assertEqual(tutor.turn(session, "son")["action"], "follow_up")


class KnowingWhereYouAre(unittest.TestCase):
    """No number of questions is promised, and the learner can jump ahead."""

    def test_questions_are_numbered_without_a_total(self):
        tutor, session = started([ask((1,), 2)])
        reply = tutor.turn(session, LONG)
        self.assertEqual(reply["progress"]["question"], 1)
        from app.tutor.strings import STRINGS

        for label in STRINGS["question_label"].values():
            self.assertNotIn("{total}", label)

    def test_jumping_to_the_explanation_ends_the_session_at_once(self):
        tutor, session = started([ask((1,), 2)])
        tutor.turn(session, LONG)
        reply = tutor.finish_now(session)
        self.assertEqual(reply["action"], "done")
        self.assertEqual(results(session), [GREEN, SKIPPED, SKIPPED])
        self.assertEqual(len(reply["summary"]["points"]), 3)

    def test_jumping_before_explaining_gives_no_credit(self):
        tutor, session = started([])
        reply = tutor.finish_now(session)
        self.assertEqual(reply["action"], "done")
        self.assertEqual(results(session), [SKIPPED, SKIPPED, SKIPPED])


class GapOrder(unittest.TestCase):
    def test_a_wrong_point_is_asked_before_a_skipped_one(self):
        tutor, session = started([
            verdict(wrong=(3,), move="ask", about=3, reply="Shadow? Tell me more."),
        ])
        reply = tutor.turn(session, LONG)
        self.assertEqual(session.current_id, 3)
        self.assertEqual(reply["text"], "Shadow? Tell me more.")

    def test_other_points_covered_in_a_follow_up_answer_get_credit(self):
        tutor, session = started([ask((), 1), verdict(covered=(1, 2, 3), move="done", reply="Yes!")])
        tutor.turn(session, LONG)
        reply = tutor.turn(session, LONG)
        self.assertEqual(reply["action"], "done")
        self.assertEqual(results(session), [GREEN, GREEN, GREEN])

    def test_progress_never_reveals_key_points(self):
        tutor, session = started([ask((1,), 2)])
        reply = tutor.turn(session, LONG)
        self.assertNotIn("summary", reply)
        self.assertNotIn("Half the moon", str(reply))


class HelpText(unittest.TestCase):
    def test_help_text_is_written_once_per_point_and_language(self):
        blank = verdict(covered=(1, 2))
        tutor, session = started([ask((1, 2), 3), blank, blank])
        tutor.turn(session, LONG)
        tutor.turn(session, "", silent=True)
        tutor.turn(session, "", silent=True)
        self.assertEqual(tutor.judge.support_calls, 1)
        self.assertEqual(session.point(3).support_lang, session.lang)

    def test_no_help_text_is_fetched_when_the_model_reply_is_used(self):
        tutor, session = started([ask((1, 2), 3), hint((1, 2), 3, 1, "pointer")])
        tutor.turn(session, LONG)
        tutor.turn(session, "guess")
        self.assertEqual(tutor.judge.support_calls, 0)


class HearingProblems(unittest.TestCase):
    def test_short_first_explanation_counts_as_not_heard(self):
        tutor, session = started([])
        reply = tutor.turn(session, "moon changes")
        self.assertEqual(reply["action"], "retry_audio")

    def test_two_failed_tries_show_the_text_box(self):
        tutor, session = started([])
        tutor.turn(session, "", heard_ok=False)
        self.assertEqual(tutor.turn(session, "")["action"], "show_text_box")

    def test_short_follow_up_answer_is_fine(self):
        tutor, session = started([ask((2, 3), 1), verdict(covered=(1, 2, 3), move="done", reply="Yes.")])
        tutor.turn(session, LONG)
        self.assertEqual(tutor.turn(session, "sooraj se")["action"], "done")

    def test_off_topic_uses_no_hint(self):
        away = verdict(covered=(1, 2), off_topic=True, move="off_topic", about=3,
                       reply="Ha, lunch later. Back to the moon: where does it go?")
        tutor, session = started([ask((1, 2), 3), away])
        tutor.turn(session, LONG)
        reply = tutor.turn(session, "what is for lunch today")
        self.assertEqual(reply["action"], "off_topic")
        self.assertIn("Back to the moon", reply["text"])
        self.assertEqual(session.point(3).hints, [])


class StartingATopic(unittest.TestCase):
    def run_start(self, plans, text="physics", level=""):
        judge = FakeJudge(plans=plans)
        tutor, session = Tutor(judge), new_session()
        return tutor, session, judge, tutor.start(session, text, level)

    def test_too_broad_asks_to_narrow(self):
        _, _, _, reply = self.run_start([TopicPlan("too_broad", "Physics", narrow_subject="Physics")])
        self.assertEqual(reply["action"], "narrow_topic")
        self.assertIn("Physics", reply["text"])

    def test_no_level_asks_for_it_then_starts(self):
        ok = TopicPlan("ok", "Compound interest", "Class 8", key_points=moon_points())
        tutor, session, judge, reply = self.run_start(
            [TopicPlan("need_level", "Compound interest"), ok], "compound interest"
        )
        self.assertEqual(reply["action"], "ask_level")
        reply = tutor.turn(session, "class 8")
        self.assertEqual(reply["action"], "start_explain")
        self.assertEqual(judge.plan_calls[-1][1], "class 8")

    def test_unclear_topic_is_confirmed_before_starting(self):
        ok = TopicPlan("ok", "Photosynthesis", "Class 8", key_points=moon_points())
        tutor, session, judge, reply = self.run_start(
            [TopicPlan("confirm", "Photosynthesis"), ok], "foto sin thesis", "Class 8"
        )
        self.assertEqual(reply["action"], "confirm_topic")
        reply = tutor.turn(session, "haan")
        self.assertEqual(reply["action"], "start_explain")
        self.assertEqual(judge.plan_calls[-1], ("Photosynthesis", "Class 8", True))

    def test_saying_no_to_the_confirmation_goes_back_to_the_topic(self):
        again = TopicPlan("not_a_concept", reply="No problem. Which topic did you mean?")
        tutor, session, _, _ = self.run_start([TopicPlan("confirm", "Photosynthesis"), again])
        reply = tutor.turn(session, "nahi")
        self.assertEqual(reply["action"], "narrow_topic")
        self.assertEqual(reply["text"], "No problem. Which topic did you mean?")
        self.assertEqual(session.phase, "topic")

    def test_the_opening_is_a_conversation_not_a_fixed_line(self):
        chat = TopicPlan("not_a_concept", reply="अच्छा, क्या बताया ma'am ने आज?", reply_lang="hinglish")
        ok = TopicPlan("ok", "Photosynthesis", "Class 8", has_explanation=True, key_points=moon_points())
        judge = FakeJudge(plans=[chat, ok], turns=[ask((1, 2), 3, "Q?")])
        tutor, session = Tutor(judge), new_session()
        first = tutor.start(session, "मेरी ma'am ने मुझे आज बताया कि", "Class 8")
        self.assertEqual(first["text"], "अच्छा, क्या बताया ma'am ने आज?")
        second = tutor.turn(session, "plants sunlight se apna khana banate hain leaves mein")
        # The model was shown the earlier lines, and both parts were judged together.
        self.assertIn("मेरी ma'am ने मुझे आज बताया कि", judge.conversations[-1])
        self.assertIn("क्या बताया ma'am ने आज", judge.conversations[-1])
        self.assertEqual(second["action"], "follow_up")
        self.assertIn("मेरी ma'am", judge.heard[-1])
        self.assertIn("plants sunlight", judge.heard[-1])

    def test_fixed_phrase_is_the_backup_when_the_model_writes_nothing(self):
        _, _, _, reply = self.run_start([TopicPlan("not_a_concept")], "hello")
        self.assertIn("topic", reply["text"])

    def test_unsure_topic_offers_a_nearby_one_and_never_guesses(self):
        _, session, _, reply = self.run_start(
            [TopicPlan("unsure", "Some rare thing", nearby_topic="Ohm's law")]
        )
        self.assertEqual(reply["action"], "unsure_topic")
        self.assertIn("Ohm's law", reply["text"])
        self.assertEqual(session.points, [])

    def test_english_topic_gets_english_phrases(self):
        _, _, _, reply = self.run_start(
            [TopicPlan("ok", "Moon", "Class 8", key_points=moon_points())],
            "Why the moon has phases", "Class 8",
        )
        self.assertIn("explain it in your own words", reply["text"])

    def test_explanation_given_with_the_topic_is_judged_at_once(self):
        plan = TopicPlan("ok", "Moon", "Class 8", has_explanation=True, key_points=moon_points())
        judge = FakeJudge(plans=[plan], turns=[ask((1, 2), 3, "Q?")])
        tutor, session = Tutor(judge), new_session()
        reply = tutor.start(session, "Moon phases: " + LONG, "Class 8")
        # No "now explain it" turn: the first reply is already the question.
        self.assertEqual(reply["action"], "follow_up")
        self.assertEqual(reply["text"], "Q?")
        self.assertEqual((reply["progress"]["done"], reply["progress"]["total"]), (2, 3))

    def test_chosen_app_language_decides_the_reply_language(self):
        judge = FakeJudge(turns=[ask((1, 2), 3, "ਸਵਾਲ?")])
        tutor, session = Tutor(judge), new_session()
        reply = tutor.start(session, "Why the moon has phases", "Class 8", app_language="punjabi")
        self.assertEqual(reply["lang"], "punjabi")
        self.assertIn("ਸਮਝਾਓ", reply["text"])  # the fixed phrase, in Punjabi
        # The judge may report another language; the learner's choice still wins.
        after = tutor.turn(session, LONG)
        self.assertEqual(after["lang"], "punjabi")

    def test_a_short_english_answer_does_not_change_the_language(self):
        first = ask((1, 2), 3, "चाँद कहाँ जाता है?")
        first.reply_lang = "hinglish"
        short = verdict(covered=(1, 2, 3), move="done", reply="Yes, you got it.", reply_lang="english")
        tutor, session = started([first, short])
        tutor.turn(session, "chand ki roshni sooraj se aati hai aur aadha hissa roshan rehta hai")
        self.assertEqual(session.lang, "hinglish")
        reply = tutor.turn(session, "Around the Earth?")
        self.assertEqual(reply["lang"], "hinglish")  # recap and labels stay in Hindi

    def test_a_full_sentence_in_another_language_does_change_it(self):
        first = ask((1, 2), 3, "चाँद कहाँ जाता है?")
        first.reply_lang = "hinglish"
        long_english = verdict(covered=(1, 2, 3), move="done", reply="Yes.", reply_lang="english")
        tutor, session = started([first, long_english])
        tutor.turn(session, "chand ki roshni sooraj se aati hai aur aadha hissa roshan rehta hai")
        reply = tutor.turn(session, "I think the moon keeps going around the Earth every month")
        self.assertEqual(reply["lang"], "english")

    def test_class_from_the_home_screen_is_passed_on(self):
        judge = FakeJudge()
        Tutor(judge).start(new_session(), "Why the moon has phases", "Class 9")
        self.assertEqual(judge.plan_calls[-1][1], "Class 9")


class FixesFromTheReview(unittest.TestCase):
    """Bugs found in the independent review of 4 Dec 2026."""

    def test_no_extra_model_call_when_the_models_explanation_is_used(self):
        # Before: every "explain" turn asked the model for help text as well,
        # a wasted second call that made those replies take about 10 seconds.
        tutor, session = started([
            ask((1,), 2),
            hint((1,), 2, 1, "first hint"),
            hint((1,), 2, 2, "stronger hint"),
            verdict(covered=(1,), move="explain", about=3,
                    reply="Good try. Here is the idea. Now, where does it travel?",
                    explanation="Here is the idea.", question="Now, where does it travel?"),
        ])
        tutor.turn(session, LONG)
        tutor.turn(session, "not sure")
        tutor.turn(session, "a guess")
        reply = tutor.turn(session, "another guess")
        self.assertEqual(reply["action"], "app_explains")
        self.assertEqual(reply["text"], "Good try. Here is the idea. Now, where does it travel?")
        self.assertEqual(tutor.judge.support_calls, 0)

    def test_ready_hint_with_its_own_question_is_not_followed_by_another(self):
        points = moon_points()
        points[2].hint = "Think about a torch. Which half lights up?"
        blank = verdict(covered=(1, 2))
        tutor = Tutor(FakeJudge(
            plans=[TopicPlan("ok", "Moon phases", "Class 8", key_points=points)],
            turns=[ask((1, 2), 3, reply="Where does the light come from?"), blank],
        ))
        session = new_session()
        tutor.start(session, "Why the moon has phases", "Class 8")
        tutor.turn(session, LONG)
        reply = tutor.turn(session, "", silent=True)
        self.assertEqual(reply["action"], "hint")
        self.assertIn("Which half lights up?", reply["text"])
        self.assertNotIn("Where does the light come from?", reply["text"])
        self.assertEqual(reply["text"].count("?"), 1)

    def test_ready_hint_without_a_question_still_asks_again(self):
        blank = verdict(covered=(1, 2))
        tutor, session = started([ask((1, 2), 3, reply="Where does the light come from?"), blank])
        tutor.turn(session, LONG)
        reply = tutor.turn(session, "", silent=True)
        self.assertIn("H3.", reply["text"])
        self.assertIn("Where does the light come from?", reply["text"])

    def test_a_hint_the_model_numbered_differently_is_still_used(self):
        # The engine expects the second hint; the model called it "hint1".
        tutor, session = started([
            ask((1, 2), 3),
            hint((1, 2), 3, 1, "first pointer"),
            hint((1, 2), 3, 1, "a fresh, stronger pointer"),
        ])
        tutor.turn(session, LONG)
        tutor.turn(session, "guess")
        reply = tutor.turn(session, "guess again")
        self.assertEqual(reply["text"], "Model says: a fresh, stronger pointer")
        self.assertEqual(session.point(3).hints, ["first pointer", "a fresh, stronger pointer"])
        self.assertEqual(tutor.judge.support_calls, 0)

    def test_a_hint_with_its_copy_left_empty_is_still_used_and_counted(self):
        empty_copy = verdict(covered=(1, 2), move="hint1", about=3, reply="Look at the torch.")
        tutor, session = started([ask((1, 2), 3), empty_copy])
        tutor.turn(session, LONG)
        reply = tutor.turn(session, "pata nahi")
        self.assertEqual(reply["text"], "Look at the torch.")
        self.assertEqual(len(session.point(3).hints), 1)
        self.assertEqual(tutor.judge.support_calls, 0)

    def test_an_explanation_is_never_taken_as_a_hint(self):
        early = verdict(covered=(1, 2), move="explain", about=3, reply="The answer is X.")
        tutor, session = started([ask((1, 2), 3), early])
        tutor.turn(session, LONG)
        reply = tutor.turn(session, "pata nahi")
        self.assertNotIn("The answer is X.", reply["text"])

    def test_progress_says_how_many_hints_were_given(self):
        tutor, session = started([ask((1, 2), 3), hint((1, 2), 3, 1, "pointer")])
        self.assertEqual(tutor.turn(session, LONG)["progress"]["hints"], 0)
        self.assertEqual(tutor.turn(session, "guess")["progress"]["hints"], 1)

    def test_the_chosen_voice_reaches_the_model(self):
        judge = FakeJudge()
        Tutor(judge).start(new_session("female"), "Why the moon has phases", "Class 8")
        self.assertEqual(judge.voices[-1], "female")

    def test_voice_rules_match_the_voice(self):
        from app.tutor.prompts import language_rules

        self.assertIn("बताती", language_rules("female"))
        self.assertNotIn("बताती", language_rules("male"))
        self.assertIn("बताता", language_rules("male"))

    def test_only_on_switches_full_thinking_on(self):
        import os
        from unittest import mock

        from app.config import load_settings

        for value, expected in [("on", True), ("ON", True), ("off", False), ("", False),
                                ("no", False), ("false", False), ("of", False)]:
            with mock.patch.dict(os.environ, {"LLM_THINKING": value}):
                self.assertEqual(load_settings().llm_thinking, expected, value)

    def test_every_phrase_the_page_asks_for_is_sent_to_it(self):
        # The page shows a phrase only if the server sends it. A missing one
        # silently fell back to a male or shortened line.
        import pathlib
        import re

        from app.config import load_settings

        page = (pathlib.Path(__file__).parent.parent / "web" / "app.js").read_text()
        wanted = set(re.findall(r'phrase\(\s*"([a-z_]+)"', page))
        wanted |= set(re.findall(r'"(thinking(?:_[a-z]+)?)"', page))
        sent = load_settings().public()["phrases"]["hindi"]
        self.assertEqual(wanted - set(sent), set())


def four_points(extra=0) -> list[KeyPoint]:
    points = moon_points() + [
        KeyPoint(4, "Fourth.", question="Q4?", hint="H4.", hint2="H4b.", explanation="E4.")
    ]
    for i in range(5, 5 + extra):
        points.append(KeyPoint(i, f"Point {i}.", question=f"Q{i}?", hint=f"H{i}.",
                               hint2=f"H{i}b.", explanation=f"E{i}."))
    return points


def v4(covered=(), move="", about=None, reply="", total=4, **extra) -> Judgement:
    """A judgement over four (or more) points."""
    statuses = {i: ("covered" if i in covered else "missing") for i in range(1, total + 1)}
    return Judgement(statuses, move=move, about_id=about, reply=reply,
                     question=reply if move == "ask" else "", **extra)


def at_the_offer(turns_after=(), voice="male", offer=None, extra=0):
    """A session with four points where the learner answered two questions,
    so Samjhao has just asked whether it may ask more."""
    total = 4 + extra
    offer = offer or v4((1, 2), "ask_more", None, "Good. May I ask you two more?", total)
    judge = FakeJudge(
        plans=[TopicPlan("ok", "Four", "Class 8", key_points=four_points(extra))],
        turns=[v4((), "ask", 1, "Q one?", total), v4((1,), "ask", 2, "Q two?", total), offer,
               *turns_after],
    )
    tutor, session = Tutor(judge), new_session(voice)
    tutor.start(session, "Four things", "Class 8")
    tutor.turn(session, LONG)
    tutor.turn(session, "answer one")
    reply = tutor.turn(session, "answer two")
    return tutor, session, reply


class AskingForMore(unittest.TestCase):
    """Shubham, 5 Dec 2026: never a fixed count. A couple of questions first;
    if more are needed, Samjhao asks "may I ask two more?" and the learner
    may say no."""

    def test_after_two_questions_samjhao_asks_whether_it_may_ask_more(self):
        tutor, session, reply = at_the_offer()
        self.assertEqual(reply["action"], "ask_more")
        self.assertEqual(reply["text"], "Good. May I ask you two more?")
        self.assertEqual(session.phase, "more")
        self.assertEqual(session.more_offered, 2)

    def test_yes_goes_on_to_the_next_point(self):
        tutor, session, _ = at_the_offer([v4((1, 2), "ask", 3, "Q three?")])
        reply = tutor.turn(session, "हाँ")
        self.assertEqual(reply["action"], "follow_up")
        self.assertEqual(reply["text"], "Q three?")
        self.assertEqual(session.current_id, 3)
        self.assertEqual(reply["progress"]["question"], 3)
        self.assertEqual(tutor.judge.heard[-1], "हाँ")

    def test_go_ahead_with_a_na_in_it_is_still_a_yes(self):
        tutor, session, _ = at_the_offer([v4((1, 2), "ask", 3, "Q three?")])
        self.assertEqual(tutor.turn(session, "हाँ पूछो ना")["action"], "follow_up")

    def test_no_ends_the_session_with_the_full_explanation(self):
        tutor, session, _ = at_the_offer()
        reply = tutor.turn(session, "नहीं, अभी नहीं")
        self.assertEqual(reply["action"], "done")
        self.assertEqual(results(session), [GREEN, GREEN, SKIPPED, SKIPPED])
        # No call to the model: the fixed closing is instant.
        self.assertEqual(len(tutor.judge.heard), 3)

    def test_the_i_dont_know_button_counts_as_no(self):
        tutor, session, _ = at_the_offer()
        self.assertEqual(tutor.turn(session, "", silent=True)["action"], "done")

    def test_the_full_explanation_button_works_while_asking(self):
        tutor, session, _ = at_the_offer()
        self.assertEqual(tutor.finish_now(session)["action"], "done")

    def test_not_heard_asks_again_and_keeps_waiting_for_the_answer(self):
        tutor, session, _ = at_the_offer()
        reply = tutor.turn(session, "", heard_ok=False)
        self.assertEqual(reply["action"], "retry_audio")
        self.assertEqual(session.phase, "more")

    def test_permission_is_asked_only_once_and_at_most_two_more_follow(self):
        tutor, session, _ = at_the_offer([
            v4((1, 2), "ask", 3, "Q three?", 5),
            v4((1, 2, 3), "ask", 4, "Q four?", 5),
            v4((1, 2, 3, 4), "done", None, "Questions over. All on your screen.", 5),
        ], offer=v4((1, 2), "ask_more", None, "May I ask two more?", 5), extra=1)
        tutor.turn(session, "yes")
        tutor.turn(session, "three")
        reply = tutor.turn(session, "four")
        self.assertEqual(reply["action"], "done")  # point 5 is never asked about
        self.assertEqual(results(session), [GREEN, GREEN, GREEN, GREEN, SKIPPED])

    def test_one_open_point_means_asking_for_one_more(self):
        tutor, session, reply = at_the_offer(
            offer=v4((1, 2, 3), "ask", 4, "Q four?"))  # the model did not ask permission
        self.assertEqual(reply["action"], "ask_more")
        self.assertEqual(session.more_offered, 1)
        self.assertIn("एक और सवाल", reply["text"])

    def test_ready_permission_question_matches_the_voice(self):
        _, _, male = at_the_offer(offer=v4((1, 2), "ask", 3, "Q three?"))
        _, _, female = at_the_offer(offer=v4((1, 2), "ask", 3, "Q three?"), voice="female")
        self.assertIn("दो और सवाल पूछ सकता हूँ", male["text"])
        self.assertIn("दो और सवाल पूछ सकती हूँ", female["text"])

    def test_explaining_a_point_can_end_in_asking_for_more(self):
        judge = FakeJudge(
            plans=[TopicPlan("ok", "Four", "Class 8", key_points=four_points())],
            turns=[
                v4((), "ask", 1, "Q one?"),
                v4((1,), "ask", 2, "Q two?"),
                v4((1,), "hint1", 2, "Hint one. Try?", hint="Hint one."),
                v4((1,), "hint2", 2, "Hint two. Try?", hint="Hint two."),
                v4((1,), "ask_more", None, "Here is the idea. May I ask two more?",
                   explanation="Here is the idea."),
            ],
        )
        tutor, session = Tutor(judge), new_session()
        tutor.start(session, "Four things", "Class 8")
        for words in (LONG, "one", "no idea", "still no idea"):
            tutor.turn(session, words)
        reply = tutor.turn(session, "give up")
        self.assertEqual(reply["action"], "ask_more")
        self.assertEqual(reply["text"], "Here is the idea. May I ask two more?")
        self.assertEqual(session.point(2).result, AMBER)
        self.assertEqual(judge.support_calls, 0)

    def test_the_model_is_told_when_to_ask_permission_and_never_a_total(self):
        from app.tutor.judge import _questions_note
        from app.tutor.prompts import JUDGE_PROMPT

        session = new_session()
        session.points = four_points()
        self.assertIn("first explanation", _questions_note(session))
        session.questions_allowed, session.questions_asked, session.current_id = 2, 2, 2
        self.assertIn("ask_more", _questions_note(session))
        self.assertIn("2 more", _questions_note(session))
        session.asked_for_more, session.more_offered = True, 2
        session.questions_allowed, session.phase = 4, "follow_up"
        self.assertIn("just said yes", _questions_note(session))
        self.assertNotIn("how many short questions", JUDGE_PROMPT)
        self.assertNotIn("say that it is the last question", JUDGE_PROMPT)



class AgreeingOnTheNextPoint(unittest.TestCase):
    """5 Dec 2026 live check: after explaining a point, the model often moved
    on to another open point than ours, and its reply was thrown away."""

    def test_the_models_choice_of_another_open_point_is_used(self):
        tutor, session = started([verdict(covered=(1,), move="ask", about=3, reply="About three?",
                                          question="About three?")])
        reply = tutor.turn(session, LONG)
        self.assertEqual(reply["text"], "About three?")
        self.assertEqual(session.current_id, 3)
        self.assertEqual(tutor.judge.support_calls, 0)

    def test_a_point_the_learner_got_wrong_still_comes_first(self):
        tutor, session = started([verdict(covered=(1,), wrong=(3,), move="ask", about=2,
                                          reply="About two?", question="About two?")])
        reply = tutor.turn(session, LONG)
        self.assertEqual(session.current_id, 3)
        self.assertNotEqual(reply["text"], "About two?")

    def test_a_closed_point_is_never_asked_about_again(self):
        tutor, session = started([verdict(covered=(1,), move="ask", about=1, reply="About one?",
                                          question="About one?")])
        tutor.turn(session, LONG)
        self.assertEqual(session.current_id, 2)

    def test_after_explaining_the_model_may_pick_the_next_open_point(self):
        judge = FakeJudge(
            plans=[TopicPlan("ok", "Four", "Class 8", key_points=four_points())],
            turns=[
                v4((1,), "ask", 2, "Q two?"),
                v4((1,), "hint1", 2, "Hint one. Try?", hint="Hint one."),
                v4((1,), "hint2", 2, "Hint two. Try?", hint="Hint two."),
                v4((1,), "explain", 4, "Here is two. Now, about four?",
                   explanation="Here is two."),
            ],
        )
        tutor, session = Tutor(judge), new_session()
        tutor.start(session, "Four things", "Class 8")
        for words in (LONG, "no idea", "still no idea"):
            tutor.turn(session, words)
        reply = tutor.turn(session, "give up")
        self.assertEqual(reply["text"], "Here is two. Now, about four?")
        self.assertEqual(session.current_id, 4)
        self.assertEqual(judge.support_calls, 0)

    def test_the_model_is_told_which_hint_comes_next(self):
        from app.tutor.judge import _hints_given

        point = KeyPoint(1, "x")
        self.assertIn("hint1, not explain", _hints_given(point))
        point.hints.append("a")
        self.assertIn("hint2, not explain", _hints_given(point))
        point.hints.append("b")
        self.assertIn("your move is explain.", _hints_given(point))



class TheEndOfASession(unittest.TestCase):
    """5 Dec 2026: Shubham asked for a recorded "please wait" line in every
    language, then a spoken line on what the learner explained."""

    def test_spoken_summary_groups_the_points(self):
        from app.tutor.engine import spoken_summary

        session = new_session()
        session.points = four_points()
        for point, result in zip(session.points, (GREEN, AMBER, GREEN, SKIPPED)):
            point.result = result
        text = spoken_summary(session, ["एक", "दो", "तीन", "चार"])
        self.assertEqual(text, "ये तुमने खुद समझाया: एक और तीन। इनमें थोड़ी मदद लगी: दो। "
                               "इन पर आज बात नहीं हुई: चार। पूरा explanation और diagram नीचे है।")
        session.lang = "english"
        self.assertTrue(spoken_summary(session, ["a", "b", "c", "d"]).startswith(
            "You explained these on your own: a and c."))

    def test_labels_that_do_not_line_up_are_not_read_out(self):
        from app.tutor.engine import spoken_summary
        from app.tutor.judge import clean_labels

        self.assertEqual(clean_labels(["एक।", " दो. "], 2), ["एक", "दो"])
        self.assertEqual(clean_labels(["Sun वाला half day, दूसरा night"], 1), ["Sun वाला half day दूसरा night"])
        self.assertEqual(clean_labels(["एक"], 2), [])
        self.assertEqual(clean_labels(["एक", ""], 2), [])
        self.assertEqual(clean_labels("एक", 1), [])
        session = new_session()
        session.points = moon_points()
        self.assertEqual(spoken_summary(session, []), "पूरा explanation और diagram नीचे है।")

    def test_there_is_a_recorded_wait_line_for_every_language_and_voice(self):
        import pathlib

        from app.tutor.strings import LANGUAGES, say

        clips = pathlib.Path(__file__).parent.parent / "web" / "clips"
        for lang in LANGUAGES:
            for voice in ("male", "female"):
                self.assertTrue(say("summary_wait", lang, voice))
                self.assertGreater((clips / f"summary-wait-{lang}-{voice}.mp3").stat().st_size, 5000)
        self.assertIn("रही", say("summary_wait", "hindi", "female"))

    def test_a_recap_started_in_another_language_is_not_used(self):
        from app.recaps import RecapJobs

        written = []
        jobs = RecapJobs(lambda s: written.append(s.lang) or {"explanation": s.lang})
        session = new_session()
        session.lang = "hindi"
        jobs.start(session)
        jobs.start(session)  # once per language
        session.lang = "english"
        self.assertIsNone(jobs.take(session, timeout=5))
        session.lang = "hindi"
        jobs.start(session)
        self.assertEqual(jobs.take(session, timeout=5), {"explanation": "hindi"})
        self.assertEqual(written, ["hindi", "hindi"])

    def test_the_closing_line_leaves_the_summary_to_what_follows(self):
        from app.tutor.prompts import JUDGE_PROMPT, RECAP_SCHEMA

        self.assertNotIn("is now on their screen", JUDGE_PROMPT)
        self.assertIn("point_labels", RECAP_SCHEMA["required"])



class TheLearnersOwnWish(unittest.TestCase):
    """6 Dec 2026 (samjhao-tutoring-eval, items 1 to 4): "stop", "just tell
    me" and "give me a hint" come before every teaching rule."""

    def wish(self, wants, scope="none", move="", about=None, reply="", covered=(1, 2), **extra):
        return verdict(covered=covered, move=move, about=about, reply=reply,
                       learner_wants=wants, wants_scope=scope, **extra)

    def test_stop_ends_at_once_and_open_points_are_not_discussed(self):
        tutor, session = started([ask((1,), 2), self.wish("stop", move="stop", reply="Sure, we stop here.",
                                                         covered=(1,))])
        tutor.turn(session, LONG)
        reply = tutor.turn(session, "बस करो, मुझे अभी नहीं करना")
        self.assertEqual(reply["action"], "done")
        self.assertEqual(reply["text"], "Sure, we stop here.")
        self.assertEqual(results(session), [GREEN, SKIPPED, SKIPPED])
        self.assertEqual(session.ended_by, "stop")
        self.assertEqual(session.point(2).hints, [])  # no hint was pushed on them

    def test_stop_uses_the_ready_phrase_if_the_model_made_another_move(self):
        tutor, session = started([ask((1,), 2), self.wish("stop", move="hint1", reply="Try again?",
                                                         covered=(1,))])
        tutor.turn(session, LONG)
        reply = tutor.turn(session, "रहने दो, बाद में करूँगा")
        self.assertEqual(reply["action"], "done")
        self.assertIn("यहीं रुकते हैं", reply["text"])

    def test_stopping_keeps_a_wrong_idea_on_record(self):
        first = verdict(covered=(1,), wrong=(3,), move="ask", about=3, reply="Q3?",
                        evidence={1: "the moon goes around", 3: "the earth goes around the moon"})
        stop = self.wish("stop", move="stop", reply="Okay.", covered=(1,), wrong=(3,),
                         evidence={1: "", 3: ""})
        tutor, session = started([first, stop])
        tutor.turn(session, "the moon goes around and the earth goes around the moon")
        tutor.turn(session, "मुझे नहीं करना, बंद करो")
        self.assertEqual(results(session), [GREEN, SKIPPED, AMBER])
        self.assertEqual(session.point(3).outcome, "said_wrong")
        self.assertEqual(session.point(3).wrong_words, "the earth goes around the moon")

    def test_tell_me_everything_goes_straight_to_the_full_explanation(self):
        tutor, session = started([ask((1,), 2), self.wish("answer", "whole_topic", move="tell_all",
                                                         reply="Here is all of it.", covered=(1,))])
        tutor.turn(session, LONG)
        reply = tutor.turn(session, "कल test है, पूरा समझा दो, और सवाल नहीं")
        self.assertEqual(reply["action"], "done")
        self.assertEqual(reply["text"], "Here is all of it.")
        self.assertEqual(session.ended_by, "tell_all")

    def test_tell_me_in_the_first_explanation_means_the_whole_topic(self):
        tutor, session = started([self.wish("answer", "this_point", covered=())])
        reply = tutor.turn(session, "मुझे नहीं आता, सीधा बता दो please")
        self.assertEqual(reply["action"], "done")
        self.assertIn("पूरा explanation", reply["text"])

    def test_tell_me_this_one_explains_it_then_offers_a_choice(self):
        tell = self.wish("answer", "this_point", move="tell", about=3, covered=(1, 2),
                         reply="It orbits the Earth. One more question, or the full explanation?",
                         explanation="It orbits the Earth.")
        tutor, session = Tutor(FakeJudge(
            plans=[TopicPlan("ok", "Four", "Class 8", key_points=four_points())],
            turns=[v4((1, 2), "ask", 3, "Q three?"), tell, v4((1, 2), "ask", 4, "Q four?"),
                   v4((1, 2, 4), "done", None, "All done.")])), new_session()
        tutor.start(session, "Four things", "Class 8")
        tutor.turn(session, LONG)
        reply = tutor.turn(session, "ये वाला बता दो ना")
        self.assertEqual(reply["action"], "ask_more")  # the full-explanation button is the one-tap no
        self.assertEqual(reply["text"], "It orbits the Earth. One more question, or the full explanation?")
        self.assertEqual(session.point(3).outcome, "told")
        self.assertEqual(session.point(3).hints, [])
        self.assertEqual(session.phase, "more")
        reply = tutor.turn(session, "हाँ पूछो")
        self.assertEqual(reply["text"], "Q four?")
        reply = tutor.turn(session, "four")
        self.assertEqual(reply["action"], "done")
        self.assertEqual(results(session), [GREEN, GREEN, AMBER, GREEN])

    def test_after_tell_me_this_one_asking_for_the_explanation_ends_it(self):
        tell = self.wish("answer", "this_point", move="hint1", about=2, covered=(1,))
        tutor, session = started([ask((1,), 2), tell])
        tutor.turn(session, LONG)
        reply = tutor.turn(session, "इसका answer बता दो please")
        self.assertEqual(reply["action"], "ask_more")
        self.assertEqual(reply["text"], "E2. एक और सवाल पूछूँ, या पूरा explanation दिखाऊँ?")
        done = tutor.turn(session, "पूरा explanation दिखाओ")
        self.assertEqual(done["action"], "done")
        self.assertEqual(results(session), [GREEN, AMBER, SKIPPED])

    def test_tell_me_the_last_open_point_ends_the_session(self):
        tell = self.wish("answer", "this_point", move="tell", about=3, covered=(1, 2),
                         reply="It orbits the Earth. Another question?", explanation="It orbits the Earth.")
        tutor, session = started([ask((1, 2), 3), tell])
        tutor.turn(session, LONG)
        reply = tutor.turn(session, "just tell me this one")
        self.assertEqual(reply["action"], "done")
        self.assertEqual(reply["text"], "It orbits the Earth.")  # no question when nothing is left

    def test_a_bare_bas_is_asked_about_once(self):
        tutor, session = started([
            ask((1,), 2),
            self.wish("unclear", move="choice", about=2, reply="रोक दूँ, या hint दूँ?", covered=(1,)),
            self.wish("unclear", move="hint1", about=2, reply="Look at the sky. What do you see?",
                      hint="Look at the sky.", covered=(1,)),
        ])
        tutor.turn(session, LONG)
        first = tutor.turn(session, "बस।")
        self.assertEqual(first["action"], "follow_up")
        self.assertEqual(first["text"], "रोक दूँ, या hint दूँ?")
        self.assertEqual(session.point(2).hints, [])
        self.assertNotEqual(session.last_question, first["text"])
        second = tutor.turn(session, "नहीं।")
        self.assertEqual(second["action"], "hint")  # asked once only; then as today

    def test_asking_for_a_hint_gets_the_hint_not_a_free_answer(self):
        tutor, session = started([
            ask((1,), 2),
            self.wish("hint", move="hint1", about=2, reply="Look at the sky. What do you see?",
                      hint="Look at the sky.", covered=(1,), learner_asked=True),
        ])
        tutor.turn(session, LONG)
        reply = tutor.turn(session, "एक hint मिलेगा?")
        self.assertEqual(reply["action"], "hint")
        self.assertEqual(len(session.point(2).hints), 1)

    def test_the_i_dont_know_button_is_never_read_as_stop(self):
        tutor, session = started([ask((1,), 2), self.wish("stop", move="stop", covered=(1,))])
        tutor.turn(session, LONG)
        reply = tutor.turn(session, "", silent=True)
        self.assertEqual(reply["action"], "hint")

    def test_pata_nahi_still_gets_hints(self):
        tutor, session = started([ask((1,), 2), hint((1,), 2, 1, "small pointer")])
        tutor.turn(session, LONG)
        self.assertEqual(tutor.turn(session, "पता नहीं")["action"], "hint")


class TruthfulSummary(unittest.TestCase):
    """6 Dec 2026: a wrong idea is never "not discussed", and the closing
    explanation is told what the learner got wrong."""

    def test_a_wrong_idea_left_open_shows_as_needed_help(self):
        said = "the moon reflects light and the sun goes around and the moon makes its own light"
        first = verdict(covered=(1,), wrong=(2, 3), move="ask", about=2, reply="Q2?",
                        evidence={1: "the moon reflects light", 2: "the moon makes its own light",
                                  3: "the sun goes around"})
        tutor, session = started([first])
        tutor.turn(session, said)
        reply = tutor.finish_now(session)  # "show me the full explanation"
        self.assertEqual(reply["action"], "done")
        self.assertEqual(results(session), [GREEN, AMBER, AMBER])
        self.assertEqual([p["outcome"] for p in reply["summary"]["points"]],
                         ["own", "said_wrong", "said_wrong"])

    def test_putting_it_right_clears_the_wrong_words(self):
        first = verdict(covered=(1, 2), wrong=(3,), move="ask", about=3, reply="Q3?",
                        evidence={1: "moon reflects light", 2: "half is lit", 3: "the sun goes around"})
        fixed = verdict(covered=(1, 2, 3), move="done", reply="Done.",
                        evidence={1: "moon reflects light", 2: "half is lit", 3: "it goes around the earth"})
        tutor, session = started([first, fixed])
        tutor.turn(session, "the moon reflects light, half is lit and the sun goes around")
        tutor.turn(session, "it goes around the earth")
        self.assertEqual(session.point(3).wrong_words, "")
        self.assertEqual(results(session), [GREEN, GREEN, GREEN])

    def test_wrong_words_must_be_the_learners_own(self):
        first = verdict(covered=(1, 2), wrong=(3,), move="ask", about=3, reply="Q3?",
                        evidence={1: "", 2: "", 3: "words nobody said at all"})
        tutor, session = started([first])
        tutor.turn(session, LONG)
        self.assertEqual(session.point(3).wrong_words, "")
        self.assertEqual(session.point(3).last_status, "wrong")

    def test_an_unsettled_point_never_claims_help(self):
        session = new_session()
        session.points = moon_points()
        self.assertEqual({p["result"] for p in session.summary()["points"]}, {SKIPPED})

    def test_the_closing_explanation_is_told_the_wrong_words(self):
        from app.tutor.judge import LLMJudge

        sent = []

        class Recorder:
            def ask_json(self, prompt, schema, name, light=False):
                sent.append(prompt)
                return {"explanation": "x", "diagram_caption": "", "point_labels": [], "svg": ""}

        session = new_session()
        session.topic, session.points = "Moon phases", moon_points()
        session.points[0].result, session.points[0].last_status = GREEN, "covered"
        session.points[1].result, session.points[1].last_status = AMBER, "explained by the tutor"
        session.points[2].result, session.points[2].last_status = AMBER, "wrong"
        session.points[2].wrong_words = "the sun goes around the earth"
        LLMJudge(Recorder()).write_recap(session)
        self.assertIn("explained it in their own words", sent[0])
        self.assertIn("had it explained by the tutor", sent[0])
        self.assertIn('never sorted out: "the sun goes around the earth"', sent[0])
        self.assertIn("बहुत लोग सोचते हैं", sent[0])

    def test_show_me_the_explanation_is_a_no(self):
        from app.tutor.language import wants_more

        self.assertFalse(wants_more("पूरा explanation दिखाओ"))
        self.assertFalse(wants_more("explanation dikha do"))
        self.assertTrue(wants_more("हाँ पूछो"))
        self.assertTrue(wants_more("सवाल पूछो"))
        self.assertTrue(wants_more("हाँ"))


class ShorterAndSpokenMaths(unittest.TestCase):
    """6 Dec 2026: a 10-word announcement, maths in words, no "don't give up"."""

    def test_the_instructions(self):
        from app.tutor import prompts

        rules = prompts.JUDGE_RULES
        self.assertIn("in 8 to 10 words", rules)
        self.assertNotIn("ताकि मुझे पता लगे", rules)
        self.assertIn("x square minus 5 x plus 6", rules)
        self.assertIn("x square minus 5 x plus 6", prompts.SUPPORT_PROMPT)
        self.assertNotIn("encourage them not to give up", rules)
        self.assertIn("never tell a learner not to give up", rules)
        for field in ("learner_wants", "wants_scope"):
            self.assertIn(field, prompts.JUDGE_SCHEMA["required"])
        self.assertTrue({"stop", "tell", "tell_all", "choice"} <= set(
            prompts.JUDGE_SCHEMA["properties"]["move"]["enum"]))

    def test_new_phrases_exist_in_every_language_and_no_one_is_told_not_to_give_up(self):
        from app.tutor.strings import LANGUAGES, STRINGS, say

        for key in ("stop_ok", "tell_all_ok", "stop_or_hint", "tell_more", "nudge_again"):
            for lang in LANGUAGES:
                self.assertIn(lang, STRINGS[key])
        self.assertIn("देती हूँ", say("tell_all_ok", "hindi", "female"))
        everything = str(STRINGS)
        for phrase in ("हार मत", "Don't give up", "ਹਾਰ ਨਾ"):
            self.assertNotIn(phrase, everything)


class PromptCaching(unittest.TestCase):
    """5 Dec 2026: the fixed rules go first and are marked for caching."""

    def test_the_rules_part_is_the_same_for_every_learner(self):
        from app.tutor.judge import LLMJudge

        sent = []

        class Recorder:
            def ask_json(self, prompt, schema, name, light=False):
                sent.append(prompt)
                return {"points": [], "move": "ask", "reply": "", "reply_lang": "hindi"}

        judge = LLMJudge(Recorder())
        for topic, said in (("Moon phases", "shadow"), ("Compound interest", "same interest")):
            session = new_session("female")
            session.topic, session.points = topic, moon_points()
            session.history = [("learner", said)]
            judge.judge_turn(session, said)
        (rules_a, details_a), (rules_b, details_b) = sent
        self.assertEqual(rules_a, rules_b)
        self.assertNotIn("Moon phases", rules_a)
        self.assertIn("Moon phases", details_a)
        self.assertIn("बताती", rules_a)  # the voice rule is part of the cached rules

    def test_the_rules_are_marked_for_caching_and_cache_hits_are_counted(self):
        from unittest import mock

        from app.config import load_settings
        from app.providers.llm_openrouter import OpenRouter

        reply = mock.Mock(status_code=200)
        reply.json.return_value = {
            "choices": [{"message": {"content": '{"x": "y"}'}}],
            "usage": {"prompt_tokens": 3300, "completion_tokens": 400,
                      "prompt_tokens_details": {"cached_tokens": 3000, "cache_write_tokens": 0}},
        }
        llm = OpenRouter(load_settings())
        with mock.patch("app.providers.llm_openrouter.httpx.post", return_value=reply) as post:
            llm.ask_json(("RULES", "DETAILS"), {"type": "object", "required": ["x"]}, "judgement")
        content = post.call_args.kwargs["json"]["messages"][0]["content"]
        self.assertEqual(content[0], {"type": "text", "text": "RULES", "cache_control": {"type": "ephemeral"}})
        self.assertEqual(content[1], {"type": "text", "text": "DETAILS"})
        self.assertEqual(llm.last_usage["cached"], 3000)
        self.assertEqual(llm.usage_totals["calls"], 1)


if __name__ == "__main__":
    unittest.main()
