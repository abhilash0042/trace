"""The call brief may only say what the transcript supports."""

import unittest

from layer4.brief import _supported, brief_last_call


class BriefTest(unittest.TestCase):
    def test_a_sentence_needs_its_facts_in_the_call(self):
        dialogue = "customer: I can pay 200 dollars on Friday."
        self.assertTrue(_supported("The customer offered 200 on Friday.", dialogue))
        self.assertFalse(_supported("The customer offered 900 on Monday.", dialogue))
        self.assertFalse(_supported("The customer offered 200 on Monday.", dialogue))

    def test_no_key_means_no_sentence(self, monkeypatch=None):
        import layer4.brief as brief

        original = brief._key
        brief._key = lambda: None
        try:
            self.assertEqual(brief_last_call([{"speaker": "customer", "text": "I will pay Friday."}]), "")
        finally:
            brief._key = original

    def test_a_reply_is_kept_only_when_the_call_supports_it(self):
        import layer4.brief as brief

        turns = [
            {"speaker": "agent", "text": "Your balance is 885 dollars. Can you pay by the third?"},
            {"speaker": "customer", "text": "I will pay 885 through the app on Friday."},
        ]
        original_key = brief._key
        original_complete = brief._complete

        class _Message:
            def __init__(self, content):
                self.content = content

        class _Choice:
            def __init__(self, content):
                self.message = _Message(content)

        class _Reply:
            def __init__(self, content):
                self.choices = [_Choice(content)]

        brief._key = lambda: "test-key"
        try:
            brief._complete = lambda messages: _Reply("The customer agreed to pay 885 on Friday.")
            self.assertEqual(brief_last_call(turns), "The customer agreed to pay 885 on Friday.")
            brief._complete = lambda messages: _Reply("The customer agreed to pay 885 on Monday.")
            self.assertEqual(brief_last_call(turns), "")
            brief._complete = lambda messages: _Reply("The customer agreed to pay 900 on Friday.")
            self.assertEqual(brief_last_call(turns), "")
        finally:
            brief._key = original_key
            brief._complete = original_complete


if __name__ == "__main__":
    unittest.main()
