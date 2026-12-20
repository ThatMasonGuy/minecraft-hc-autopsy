"""Offline checks for the login diagnostic. No JVM, display or network needed."""
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import vanilla_wipe


class LoginControlTests(unittest.TestCase):
    def test_control_rejects_release_mods_before_launch(self):
        for extra in (["--jar", "mod.jar"], ["--fabric-api", "api.jar"]):
            argv = ["vanilla_wipe", "--install", "test", "--clean-neoforge", *extra]
            with patch.object(sys, "argv", argv), patch("sys.stderr"), self.assertRaises(SystemExit) as result:
                vanilla_wipe.main()
            self.assertEqual(result.exception.code, 2)

    def test_first_join_does_not_hide_second_failure(self):
        with tempfile.TemporaryDirectory() as folder:
            log = Path(folder) / "server.log"
            log.write_text("AutopsyOne joined the game\n"
                           "AutopsyTwo (test) lost connection: Network Protocol Error\n")
            process = Mock()
            vanilla_wipe.wait_for(process, log, "AutopsyOne joined the game", player="AutopsyOne")
            with self.assertRaisesRegex(RuntimeError, "AutopsyTwo disconnected before joining"):
                vanilla_wipe.wait_for(process, log, "AutopsyTwo joined the game", player="AutopsyTwo")
            process.poll.assert_not_called()
