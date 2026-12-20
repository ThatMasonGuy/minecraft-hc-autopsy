"""Offline CurseForge listing and request contract checks."""

import io
import json
import os
import unittest
from collections import deque
from unittest.mock import Mock, patch

import sync_curseforge_page as page

PROJECT = 1866986
SLUG = "hc-autopsy"
ISSUES = "https://github.com/ThatMasonGuy/minecraft-hc-autopsy/issues/new"
COPY = page.Page("HC Autopsy", f"## Check\n\nSet `/hcautopsy status` & [read]({ISSUES}).\n\n- **Fabric**")
HTML = ('<h2>Check</h2>\n<p>Set <code>/hcautopsy status</code> &amp; '
        f'<a target="_blank" href="{ISSUES}" rel="nofollow">read</a>.</p>'
        '<ul>\n<li><strong>Fabric</strong></li>\n</ul>')
WIDGET = dict(id=PROJECT, game="minecraft", summary=COPY.summary, description=HTML,
              urls={"curseforge": f"https://www.curseforge.com/minecraft/mc-mods/{SLUG}"})


class CurseForgeTests(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch.dict(os.environ, CURSEFORGE_CORE_API_KEY="", CURSEFORGE_TOKEN="offline-author"))
        self.enterContext(patch.object(page, "read_page", return_value=COPY))
        self.output = self.enterContext(patch("builtins.print"))
        self.http = self.enterContext(patch.object(page.http.client, "HTTPSConnection"))
        self.responses = deque()
        self.conn = self.http.return_value
        self.conn.getresponse.side_effect = self.responses.popleft

    def reply(self, data, status=200, media="application/json"):
        response = io.BytesIO(json.dumps(data).encode())
        response.status = status
        response.getheader = Mock(return_value=media)
        self.responses.append(response)

    def test_check_and_matching_apply_never_use_author_token(self):
        with patch.object(page, "project_token") as token:
            for apply in [False, True]:
                self.reply(WIDGET)
                self.assertEqual(page.sync(apply), 0)
                self.http.assert_called_with("api.cfwidget.com", timeout=30)
                self.conn.request.assert_called_with("GET", f"/{PROJECT}", headers={
                    "User-Agent": page.AGENT, "Accept": "application/json"})
            token.assert_not_called()

    def test_text_format_and_link_differences_are_detected(self):
        for body in [HTML.replace("Check", "Previous"), HTML.replace("h2>", "p>"),
                     HTML.replace("issues/new", "pulls"), HTML.replace("/hcautopsy status", "/hcautopsy reload"),
                     HTML.replace("<code>/hcautopsy status</code>", "/hcautopsy status"),
                     HTML.replace("li>", "p>"), HTML.replace("strong>", "em>"), COPY.body]:
            self.reply(dict(WIDGET, description=body))
            self.assertEqual(page.sync(), 1)
        self.assertTrue(all(c.args[0] == "GET" for c in self.conn.request.call_args_list))

    def test_soft_wraps_and_paragraph_boundaries(self):
        copy = page.Page("HC Autopsy", "First\nparagraph.\n\nNext.\n\n- List\n  item.")
        with patch.object(page, "read_page", return_value=copy):
            self.reply(dict(WIDGET, description="<p>First paragraph.</p><p>Next.</p><ul><li>List item.</li></ul>"))
            self.assertEqual(page.sync(), 0)
            for text in ["<p>First paragraph.\nNext.</p>", "<p>First</p><p>paragraph.</p><p>Next.</p>",
                         "<p>First<br>paragraph.</p><p>Next.</p>"]:
                self.reply(dict(WIDGET, description=text + "<ul><li>List item.</li></ul>"))
                self.assertEqual(page.sync(), 1)

    def test_summary_alone_never_triggers_a_post(self):
        self.reply(dict(WIDGET, summary="Different"))
        with patch.object(page, "project_token") as token:
            self.assertEqual(page.sync(apply=True), 1)
            token.assert_not_called()
        self.assertIn("summary differs", self.output.call_args.args[0])
        self.assertEqual([c.args[0] for c in self.conn.request.call_args_list], ["GET"])

    def test_changed_configuration_fails_before_reading(self):
        for project, slug in [("123", SLUG), (str(PROJECT), "other")]:
            config = dict(curseforge_project_id=project, archives_base_name=slug)
            with patch.object(page, "properties", return_value=config), self.assertRaises(ValueError):
                page.sync()
        self.http.assert_not_called()

    def test_wrong_or_incomplete_response_never_writes(self):
        for change in [dict(id=123), dict(game="wow"), dict(urls={"curseforge": "https://example.com"}),
                       dict(summary=None), dict(description=""), dict(description="<p>incomplete"),
                       dict(description="<p></p>"), dict(description="<p><a>missing</a></p>")]:
            self.reply({**WIDGET, "description": "<p>Previous</p>", **change})
            with self.assertRaises(ValueError):
                page.sync(apply=True)
        self.reply({}, 403)
        with self.assertRaisesRegex(RuntimeError, "HTTP 403"):
            page.sync(apply=True)
        self.assertTrue(all(c.args[0] == "GET" for c in self.conn.request.call_args_list))

    def test_one_markdown_post_and_public_readback(self):
        self.reply(dict(WIDGET, description="<p>Previous</p>"))
        self.reply({})
        self.reply(WIDGET)
        self.assertEqual(page.sync(apply=True), 0)
        self.assertEqual([c.args[0] for c in self.http.call_args_list],
                         ["api.cfwidget.com", "minecraft.curseforge.com", "api.cfwidget.com"])
        first, write, last = self.conn.request.call_args_list
        self.assertEqual(first, last)
        self.assertNotIn("offline-author", repr(first))
        method, route, payload, headers = write.args
        self.assertEqual((method, route), ("POST", f"/api/projects/{PROJECT}/update-project"))
        self.assertEqual(headers["X-Api-Token"], "offline-author")
        media, boundary = headers["Content-Type"].split("; boundary=")
        self.assertEqual(media, "multipart/form-data")
        start, disposition, blank, metadata, end, trailing = payload.decode().split("\r\n")
        self.assertEqual((start, end, blank, trailing), ("--" + boundary, "--" + boundary + "--", "", ""))
        self.assertEqual(disposition, 'Content-Disposition: form-data; name="metadata"')
        self.assertEqual(json.loads(metadata), {"description": COPY.body, "descriptionType": "markdown"})

    def test_unverified_or_rejected_updates_are_never_retried(self):
        old = dict(WIDGET, description="<p>Previous</p>")
        for status, media, readback in [(307, "text/html", None), (401, "application/json", None),
                                        (200, "text/html", None), (200, "application/json", old),
                                        (200, "application/json", dict(WIDGET, summary="Different"))]:
            self.conn.request.reset_mock()
            self.reply(old)
            self.reply({}, status, media)
            if readback:
                self.reply(readback)
            with self.assertRaises(RuntimeError):
                page.sync(apply=True)
            methods = [c.args[0] for c in self.conn.request.call_args_list]
            self.assertEqual(methods, ["GET", "POST"] + (["GET"] if readback else []))

    def test_direct_api_uses_its_own_key_and_validates_project(self):
        os.environ["CURSEFORGE_CORE_API_KEY"] = "offline-read"
        info = dict(id=PROJECT, slug=SLUG, gameId=432, summary=COPY.summary)
        self.reply({"data": info})
        self.reply({"data": HTML})
        self.assertEqual(page.sync(), 0)
        self.reply({"data": dict(info, slug="other")})
        with self.assertRaises(ValueError):
            page.sync(apply=True)
        self.assertEqual([c.args[1] for c in self.conn.request.call_args_list],
                         [f"/v1/mods/{PROJECT}", f"/v1/mods/{PROJECT}/description", f"/v1/mods/{PROJECT}"])
        self.assertTrue(all(c.args[0] == "api.curseforge.com" for c in self.http.call_args_list))
        for c in self.conn.request.call_args_list:
            self.assertEqual(c.kwargs["headers"]["x-api-key"], "offline-read")
            self.assertNotIn("offline-author", repr(c))

    def test_core_read_key_and_author_token_stay_on_separate_requests(self):
        os.environ["CURSEFORGE_CORE_API_KEY"] = "offline-read"
        info = dict(id=PROJECT, slug=SLUG, gameId=432, summary=COPY.summary)
        for result in [info, "<p>Old</p>", {}, info, HTML]:
            self.reply({"data": result})
        self.assertEqual(page.sync(apply=True), 0)
        self.assertEqual([c.args[0] for c in self.conn.request.call_args_list], ["GET", "GET", "POST", "GET", "GET"])
        for request in self.conn.request.call_args_list:
            if request.args[0] == "POST":
                self.assertEqual(request.args[3]["X-Api-Token"], "offline-author")
                self.assertNotIn("offline-read", repr(request))
            else:
                self.assertEqual(request.kwargs["headers"]["x-api-key"], "offline-read")
                self.assertNotIn("offline-author", repr(request))
