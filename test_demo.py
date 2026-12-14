"""Regression tests for the extracted runtime using a synthetic two-beat story."""

from __future__ import annotations

import unittest
from copy import deepcopy

from demo import SCENARIO, actor_input, opening, resolve
from runtime import adjudicate_beat_done, progress_view, reveal_view

FIRST, SECOND = SCENARIO.plot.beats


class ClueTests(unittest.TestCase):
    def setUp(self):
        self.state = {**opening(), "turn": 1}

    def test_first_turn_holds_clue_and_completion_rule(self):
        state = opening()
        view = reveal_view(SCENARIO, state)
        self.assertTrue(view.held)
        self.assertNotIn(FIRST.reveal, str(actor_input(state)))
        self.assertNotIn("done_when", view.recorder_beat)
        self.assertEqual(progress_view(SCENARIO, state)["revealed"], [])

    def test_no_completion_on_first_reply_even_with_literal_evidence(self):
        state, reason = resolve(opening(), "試試看吧", "錶殼外緣有撬痕", "外緣有撬痕")
        self.assertEqual(reason, "first_reply")
        self.assertEqual(state["plot"], opening()["plot"])

    def test_second_turn_reveals_only_current_clue_to_actor(self):
        actor = actor_input(self.state)
        self.assertEqual(actor["clue"], FIRST.reveal)
        self.assertNotIn(SECOND.reveal, str(actor))
        self.assertNotIn(FIRST.done_when, str(actor))
        player = progress_view(SCENARIO, self.state)
        self.assertEqual(player["revealed"], [])
        self.assertIsNone(player["beats"][1]["title"])

    def test_quote_must_be_in_dialogue_even_if_clue_is_available(self):
        result, reason = resolve(self.state, "打開吧", "稍等一下", FIRST.reveal)
        self.assertEqual(reason, "evidence_not_in_turn")
        self.assertEqual(result["plot"], self.state["plot"])

    def test_punctuation_and_invisible_characters_do_not_pad_short_quote(self):
        quote = "刻、\u200b字！"
        _, reason = resolve(self.state, "打開吧", quote, quote)
        self.assertEqual(reason, "evidence_too_short")

    def test_completion_preserves_parent_and_hides_future_title(self):
        original = deepcopy(self.state)
        result, reason = resolve(self.state, "打開吧", f"上面寫著{FIRST.reveal}", FIRST.reveal)
        self.assertIsNone(reason)
        self.assertEqual(self.state, original)
        self.assertEqual(result["plot"], {"index": 1, "started": False, "done": ["b1"]})
        player = progress_view(SCENARIO, result)
        self.assertEqual(player["revealed"], [FIRST.reveal])
        self.assertNotIn(SECOND.title, str(player))
        self.assertIsNone(actor_input(result)["clue"])

    def test_newly_started_beat_cannot_finish_in_same_turn(self):
        state = {"turn": 2, "plot": {"index": 1, "started": False, "done": ["b1"]}}
        quote = "我要去北站"
        plot, reason = adjudicate_beat_done(
            SCENARIO,
            state,
            {**state["plot"], "started": True},
            {"beat_done": {"done": True, "evidence": quote}},
            user_message=quote,
            reply="走吧",
        )
        self.assertEqual(reason, "started_this_turn")
        self.assertEqual(plot["done"], ["b1"])

    def test_player_only_quote_and_terminal_state(self):
        state = {"turn": 3, "plot": {"index": 1, "started": True, "done": ["b1"]}}
        quote = "我要去北站"
        _, reason = resolve(state, "好啊", quote, quote)
        self.assertEqual(reason, "evidence_not_from_player")
        final, reason = resolve(state, quote, "走吧", quote)
        self.assertIsNone(reason)
        self.assertTrue(progress_view(SCENARIO, final)["all_done"])
        again, reason = resolve(final, quote, "走吧", quote)
        self.assertEqual(reason, "no_current_beat")
        self.assertEqual(again["plot"]["done"], ["b1", "b2"])

    def test_literal_quote_is_not_a_semantic_check(self):
        quote = "今天下雨了"
        result, reason = resolve(self.state, quote, "是啊", quote)
        self.assertIsNone(reason)
        self.assertEqual(result["plot"]["done"], ["b1"])


if __name__ == "__main__":
    unittest.main()
