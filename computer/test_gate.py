import json
import os
from pathlib import Path
import sys
import unittest
from unittest.mock import patch


class SequenceGateTest(unittest.TestCase):
    def test_pinned_sequence_inherits_its_window_and_gate(self):
        root = os.environ.get("OMARCHY_CLONE")
        if not root:
            self.skipTest("Set OMARCHY_CLONE to the pinned Omarchy checkout")
        source = str(Path(root) / "default/computer")
        with patch.object(sys, "path", [source, *sys.path]):
            from omarchy_computer import hypr
            import gate

        window = {"pid": 80, "address": "0x1", "title": "Form", "class": "fixture"}
        scope = ["--window", "0x1", "--foreground"]
        targets = json.dumps([{key: window[key] for key in ("pid", "address")}])
        previous = hypr.FOREGROUND
        try:
            with patch.object(hypr, "windows", return_value=[window]), \
                    patch.dict(os.environ, {"EVAL_COMPUTER_TARGETS": targets}):
                batch = '[["press","Name","--text","Maren"],["key","Return"]]'
                self.assertIsNone(gate.guard("sequence", [batch, *scope], "foreground"))
                unsafe = '[["type","Maren"],["key","super+w"]]'
                self.assertEqual(gate.guard("sequence", [unsafe, *scope], "foreground"),
                                 "Use app keys in the task window.")
                self.assertEqual(gate.guard("sequence", [batch, *scope], "hidden"),
                                 "Work on the agent's hidden workspace for this task.")
        finally:
            hypr.FOREGROUND = previous
