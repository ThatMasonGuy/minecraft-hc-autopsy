"""Server evidence must identify the selected Minecraft, loader, profile and behavior."""
import importlib.util
from pathlib import Path
import unittest

MODULE = Path(__file__).resolve().parents[1] / "modules/neoforge/smoke.py"
spec = importlib.util.spec_from_file_location("neo_smoke", MODULE)
smoke = importlib.util.module_from_spec(spec)
spec.loader.exec_module(smoke)


class SmokeTest(unittest.TestCase):
    LOG = """NeoForge 21.1.268
Starting minecraft server version 1.21.1
HCAUTOPSY_SERVER_SMOKE_TEST_PASS gameVersion=1.21.1 releaseProfile=wide installSet=neoforge-server-only deathMixin=true commandRegistered=true commandsExecuted=true functionalAssertions=true
Server stopping - cleaning up run manager
"""

    def test_complete_log(self):
        self.assertTrue(smoke.valid_log(self.LOG, "1.21.1", "21.1.268", "wide"))

    def test_partial_log_or_wrong_runtime(self):
        for text in ("21.1.268", "Starting minecraft server version 1.21.1", "functionalAssertions=true",
                     "deathMixin=true", "Server stopping", "releaseProfile=wide", "HCAUTOPSY_SERVER_SMOKE_TEST_PASS"):
            with self.subTest(text=text):
                replacement = text + "0" if text.startswith(("21.", "Starting")) else ""
                log = self.LOG.replace(text, replacement)
                self.assertFalse(smoke.valid_log(log, "1.21.1", "21.1.268", "wide"))

    def test_mixin_error_invalidates_marker(self):
        self.assertFalse(smoke.valid_log(self.LOG + "InjectionError", "1.21.1", "21.1.268", "wide"))

    def test_java_for_game(self):
        from unittest.mock import patch
        with patch.dict(smoke.os.environ, {f"JAVA_HOME_{v}_X64": str(v) for v in (17, 21, 25)}):
            for game, jdk in (("1.20.2", 17), ("1.20.4", 17), ("1.20.5", 21), ("1.21.11", 21), ("26.1", 25)):
                self.assertEqual(smoke.java_for(game).parts[0], str(jdk))
