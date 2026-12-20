"""Offline project page checks. No real account or network access."""

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import store_page
import sync_modrinth_page as page


class ProjectPageTests(unittest.TestCase):
    def setUp(self):
        config = page.properties(page.ROOT / "gradle.properties")
        self.project = config["modrinth_project_id"]
        self.path = f"/v2/project/{self.project}"
        self.text = page.COPY.read_text(encoding="utf-8")
        copy = store_page.page_fields(self.text)
        self.live = dict(id=self.project, slug=config["archives_base_name"], description=copy.summary, body=copy.body)
        self.get = self.enterContext(patch.object(page, "request", return_value=self.live))
        self.http = self.enterContext(patch.object(page.http.client, "HTTPSConnection"))
        self.token = self.enterContext(patch.object(page, "project_token", return_value="test-only"))
        self.enterContext(patch("builtins.print"))

    def test_only_public_sections(self):
        self.assertIn("Fabric", self.live["description"])
        self.assertIn("## Features", self.live["body"])
        self.assertIn("`/hcautopsy`", self.live["body"])
        self.assertIn("https://github.com/ThatMasonGuy/minecraft-hc-autopsy/issues/new", self.live["body"])
        self.assertNotIn("Live Update Record", self.live["body"])
        self.assertNotIn("file workflow", self.live["body"])
        self.assertNotIn("## Sync the listings", self.live["body"])

    def test_bad_sections_are_rejected(self):
        broken_pages = [self.text.replace(self.live["body"], ""),
                        self.text.replace(self.live["description"], ""),
                        self.text.replace(self.live["description"], "x" * 257),
                        self.text.replace(self.live["description"], "one\ntwo"),
                        "## Description\nBody\n## Summary\nSummary\n## Live Update Record\n"]
        for marker in ["## Summary", "## Description", "## Live Update Record"]:
            broken_pages.extend([self.text.replace(marker, "## Notes"), self.text + "\n" + marker + "\n"])
        for i, broken in enumerate(broken_pages):
            with self.subTest(case=i), self.assertRaises(ValueError):
                store_page.page_fields(broken)

    def test_check_and_unchanged_apply_use_only_public_reads(self):
        self.assertEqual(page.sync(apply=True), 0)
        self.get.assert_called_once_with("modrinth", self.path, public=True)
        self.get.return_value = dict(self.live, description="Old summary")
        self.assertEqual(page.sync(), 1)
        self.token.assert_not_called()
        self.http.assert_not_called()

    def test_wrong_project_never_writes(self):
        for field in ["id", "slug"]:
            self.get.return_value = dict(self.live, **{field: "other"})
            with self.assertRaises(ValueError):
                page.sync(apply=True)
        self.token.assert_not_called()

    def test_incomplete_project_never_writes(self):
        for field in ("description", "body"):
            for value in ("", None, [], "   "):
                self.get.return_value = dict(self.live, **{field: value})
                with self.assertRaisesRegex(ValueError, "Missing"):
                    page.sync(apply=True)
            self.get.return_value = {k: v for k, v in self.live.items() if k != field}
            with self.assertRaisesRegex(ValueError, "Missing"):
                page.sync(apply=True)
        self.token.assert_not_called()
        self.http.assert_not_called()

    def test_changed_configuration_fails_before_reading(self):
        for project, slug in [("other", "hc-autopsy"), ("4eBkeUAl", "other")]:
            config = dict(modrinth_project_id=project, archives_base_name=slug)
            with patch.object(page, "properties", return_value=config), self.assertRaises(ValueError):
                page.sync()
        self.get.assert_not_called()

    def test_summary_only_patch_leaves_body_and_install_requirements_alone(self):
        self.live.update(server_side="required", client_side="unsupported")
        self.get.side_effect = [dict(self.live, description="Old"), self.live]
        conn = self.http.return_value
        conn.getresponse.return_value.status = 204
        self.assertEqual(page.sync(apply=True), 0)
        self.token.assert_called_once_with("MODRINTH_TOKEN")
        self.assertEqual(json.loads(conn.request.call_args.args[2]), {"description": self.live["description"]})
        self.assertEqual(self.get.call_count, 2)

    def test_patch_only_changed_fields_and_read_back(self):
        self.get.side_effect = [dict(self.live, body="Previous"), self.live]
        conn = self.http.return_value
        conn.getresponse.return_value.status = 204
        self.assertEqual(page.sync(apply=True), 0)
        self.http.assert_called_once_with("api.modrinth.com", timeout=30)
        method, path, data, headers = conn.request.call_args.args
        self.assertEqual((method, path, json.loads(data)), ("PATCH", self.path, {"body": self.live["body"]}))
        self.assertEqual(headers["Authorization"], "test-only")
        self.assertEqual(self.get.call_count, 2)

    def test_failed_or_stale_write_is_not_retried(self):
        self.get.return_value = dict(self.live, body="Previous", description="Old summary")
        conn = self.http.return_value
        for status in [307, 401, 204]:
            conn.reset_mock()
            conn.getresponse.return_value.status = status
            with self.assertRaises(RuntimeError):
                page.sync(apply=True)
            conn.request.assert_called_once()
            self.assertEqual(set(json.loads(conn.request.call_args.args[2])), {"description", "body"})


class CliTests(unittest.TestCase):
    def test_default_is_read_only_and_propagates_drift(self):
        sync = Mock(return_value=1)
        with patch.object(sys, "argv", ["sync"]), self.assertRaises(SystemExit) as result:
            store_page.run_cli(sync, "check")
        sync.assert_called_once_with(False)
        self.assertEqual(result.exception.code, 1)

    def test_network_error_does_not_print_response_contents(self):
        sync = Mock(side_effect=page.http.client.BadStatusLine("offline-secret"))
        with patch.object(sys, "argv", ["sync"]), self.assertRaises(SystemExit) as result:
            store_page.run_cli(sync, "check")
        self.assertIn("BadStatusLine", str(result.exception))
        self.assertNotIn("offline-secret", str(result.exception))

    def test_reject_abbreviated_write_flag(self):
        sync = Mock()
        with patch.object(sys, "argv", ["sync", "--app"]), patch("sys.stderr"), self.assertRaises(SystemExit):
            store_page.run_cli(sync, "check")
        sync.assert_not_called()


class TokenTests(unittest.TestCase):
    def test_token_sources(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(store_page, "ROOT", Path(folder)), \
                patch.dict(os.environ, {"MODRINTH_TOKEN": "", "CURSEFORGE_TOKEN": ""}):
            with self.assertRaises(ValueError):
                store_page.project_token("MODRINTH_TOKEN")
            (store_page.ROOT / ".env").write_text('MODRINTH_TOKEN="local-test"\nCURSEFORGE_TOKEN=cf-test\n', encoding="utf-8")
            self.assertEqual(store_page.project_token("MODRINTH_TOKEN"), "local-test")
            self.assertEqual(store_page.project_token("CURSEFORGE_TOKEN"), "cf-test")
            os.environ["MODRINTH_TOKEN"] = "environment-test"
            self.assertEqual(store_page.project_token("MODRINTH_TOKEN"), "environment-test")
            os.environ["MODRINTH_TOKEN"] = "invalid test"
            with self.assertRaisesRegex(ValueError, "^Invalid MODRINTH_TOKEN format$"):
                store_page.project_token("MODRINTH_TOKEN")
