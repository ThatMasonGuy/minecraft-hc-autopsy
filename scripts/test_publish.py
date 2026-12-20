import contextlib
import hashlib
import io
import json
import os
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

import publish


class PublishingTest(unittest.TestCase):
    def setUp(self):
        self.config = publish.properties("gradle.properties")
        self.name = self.config["supported_minecraft_version_profiles"].split(",")[-1]
        self.selection = publish.profiles(self.config, self.name)
        p = self.selection[self.name]
        self.pid = p["profile_id"]
        self.games = p["modrinth_game_versions"].split(",")
        self.ids = {label: n for n, label in enumerate(self.games + ["Server", "Fabric"], 1)}
        version = self.config["mod_version"]
        self.data = {
            "name": f"HC Autopsy {version} for Minecraft {self.pid}",
            "file_parts": ["file"], "primary_file": "file", "featured": False,
            "project_id": self.config["modrinth_project_id"],
            "version_number": f"{version}+mc{self.pid}",
            "game_versions": self.games,
            "loaders": ["fabric"],
            "dependencies": [{"project_id": self.config["modrinth_fabric_api_project_id"],
                              "dependency_type": "required"}],
            "changelog": Path(f"gradle/release-notes/{version}.md").read_text(encoding="utf-8").strip(),
            "version_type": "release",
            "requested_status": "listed",
        }
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        folder = self.root / f"validated-{self.name}"
        jar = folder / "release" / self.pid / f"hc-autopsy-{version}.jar"
        jar.parent.mkdir(parents=True)
        with zipfile.ZipFile(jar, "w") as archive:
            archive.writestr("tempeststudios/hcautopsy/HCAutopsyFabric.class", b"")
            archive.writestr("tempeststudios/hcautopsy/mixin/ServerPlayerMixin.class", b"")
            archive.writestr("hc-autopsy.mixins.json", json.dumps(dict(
                required=True, mixins=["ServerPlayerMixin"], compatibilityLevel="JAVA_25")))
            archive.writestr("fabric.mod.json", json.dumps({
                "id": "hc-autopsy", "version": version, "environment": "server",
                "entrypoints": {"main": ["tempeststudios.hcautopsy.HCAutopsyFabric"]},
                "mixins": ["hc-autopsy.mixins.json"],
                "depends": {"java": ">=25", "fabric-api": "*", "fabricloader": ">=" + p["loader_version"],
                            "minecraft": ["=" + g for g in self.games]}}))
        self.content = jar.read_bytes()
        for game in self.games:
            pins = publish.properties(f"gradle/version-profiles/{game}.properties")
            loader, api = pins["loader_version"], pins["fabric_api_version"]
            self.log = folder / "smoke-logs" / self.pid / game / "hc-autopsy-server-only.log"
            self.log.parent.mkdir(parents=True)
            self.log.write_text(
                f"Loading Minecraft {game} with Fabric Loader {loader}\n- fabric-api {api}\n- java 25\n"
                f"HCAUTOPSY_SERVER_SMOKE_TEST_PASS minecraftProfile={game} gameVersion={game} "
                f"releaseProfile={self.pid} installSet=hc-autopsy-server-only deathMixin=true "
                "commandRegistered=true commandsExecuted=true functionalAssertions=true "
                "configLoaded=true activeRun=true\nServer stopping - cleaning up run manager\n"
                f"HC_AUTOPSY_ARTIFACT sha512={hashlib.sha512(self.content).hexdigest()} "
                f"game={game} loader={loader} api={api} java=25\n")
        self.plan = folder / "modrinth/upload-plan.json"
        self.plan.parent.mkdir()
        self.plan.write_text(json.dumps([{"profile_id": self.pid, "data": self.data,
                                          "sha512": hashlib.sha512(self.content).hexdigest()}]))

    def validated(self):
        return publish.validated(self.config, self.selection, self.root, "release", "listed")

    def test_filters_are_supported_and_unique(self):
        for selection in ["26.3-snapshot-1", "../unknown", f"{self.name},{self.name}"]:
            with self.assertRaises(ValueError):
                publish.profiles(self.config, selection)

    def test_catalog_requires_exact_unambiguous_labels(self):
        catalog = [{"id": n, "name": name, "gameVersionTypeID": 83806} for name, n in self.ids.items()]
        self.assertEqual(publish.curseforge_ids(catalog, self.games), self.ids)
        for bad in (catalog[1:], catalog + catalog[:1]):
            with self.assertRaises(ValueError):
                publish.curseforge_ids(bad, self.games)

    def test_mod_versions_exclude_duplicate_cross_version_categories(self):
        catalog = [{"id": n, "name": name, "gameVersionTypeID": 75208}
                   for n, name in enumerate(["Server", "Fabric"])]
        catalog += [
            {"id": 9970, "name": "1.20", "gameVersionTypeID": 615},
            {"id": 9974, "name": "1.20", "gameVersionTypeID": 1},
            {"id": 9971, "name": "1.20", "gameVersionTypeID": 75125},
        ]
        self.assertEqual(publish.curseforge_ids(catalog, ["1.20"])["1.20"], 9971)
        with self.assertRaisesRegex(ValueError, "Missing"):
            publish.curseforge_ids(catalog[:-1], ["1.20"])

    def test_validation_rejects_changed_jar_or_metadata(self):
        self.assertEqual(self.validated()[0][3], self.content)
        original = json.loads(self.plan.read_text())
        for key, value in (("sha512", "0"), ("data", dict(self.data, game_versions=["wrong"]))):
            self.plan.write_text(json.dumps([dict(original[0], **{key: value})]))
            with self.assertRaises(ValueError):
                self.validated()

    @patch.dict(os.environ, {"GITHUB_REPOSITORY": "owner/repo"})
    @patch("publish.subprocess.check_output")
    def test_recovery_requires_verified_main_artifacts(self, command):
        source = {"head_repository": {"full_name": "owner/repo"}, "head_branch": "main",
                  "path": ".github/workflows/modrinth-publish.yml", "event": "workflow_dispatch",
                  "head_sha": "abc", "status": "completed", "conclusion": "failure"}
        passed = {"jobs": [{"name": f"validate ({self.name})", "conclusion": "success"}]}
        with self.assertRaisesRegex(ValueError, "numeric"):
            publish.check_source("../other", self.selection)
        command.assert_not_called()
        command.side_effect = [json.dumps(source), "scripts/publish.py\n", json.dumps(passed)]
        with contextlib.redirect_stdout(io.StringIO()):
            publish.check_source("123", self.selection)
        for bad in [dict(source, head_branch="other"), dict(source, event="pull_request"),
                    dict(source, head_repository={"full_name": "fork/repo"}),
                    dict(source, path="other.yml"), dict(source, status="in_progress")]:
            command.side_effect = [json.dumps(bad)]
            with self.assertRaisesRegex(ValueError, "completed main"):
                publish.check_source("123", self.selection)
        command.side_effect = [json.dumps(source), "build.gradle\n"]
        with self.assertRaisesRegex(ValueError, "publisher"):
            publish.check_source("123", self.selection)
        command.side_effect = [json.dumps(source), "", '{"jobs":[]}']
        with self.assertRaisesRegex(ValueError, "successful profile"):
            publish.check_source("123", self.selection)

    @patch("publish.request")
    def test_recovery_checks_public_primary_hash(self, request):
        jars = self.validated()
        file = {"primary": True, "filename": jars[0][2],
                "hashes": {"sha512": hashlib.sha512(self.content).hexdigest()}}
        version = dict(self.data, status="listed", id="mockMR", files=[file])
        request.return_value = [version]
        with contextlib.redirect_stdout(io.StringIO()):
            publish.check_listed(self.config, jars)
        request.assert_called_once_with("modrinth", "/v2/project/4eBkeUAl/version", public=True)
        for bad in [[], [version, version], [dict(version, status="draft")]]:
            request.return_value = bad
            with self.assertRaisesRegex(ValueError, "one listed"):
                publish.check_listed(self.config, jars)
        request.return_value = [version]
        file["hashes"]["sha512"] = "different"
        with self.assertRaisesRegex(ValueError, "file mismatch"):
            publish.check_listed(self.config, jars)

    @patch("publish.request")
    def test_dry_run_writes_both_plans_without_posts(self, request):
        jars = self.validated()
        with contextlib.chdir(self.root), contextlib.redirect_stdout(io.StringIO()):
            publish.deliver(self.config, jars, ["modrinth", "curseforge"], self.ids, False)
            report = Path("release-report")
            cf = json.loads((report / f"curseforge-{self.pid}.json").read_text())
            mr = json.loads((report / f"modrinth-{self.pid}.json").read_text())
        request.assert_not_called()
        self.assertEqual(mr["sha512"], cf["sha512"])
        self.assertEqual(set(cf["metadata"]["gameVersions"]), set(self.ids.values()))
        self.assertEqual(cf["metadata"]["changelog"], self.data["changelog"])
        self.assertIn(self.pid, cf["file"])
        [dep] = cf["metadata"]["relations"]["projects"]
        self.assertEqual(dep["projectID"], 306612)
        self.assertEqual((dep["slug"], dep["type"]), ("fabric-api", "requiredDependency"))

    @patch.dict(os.environ, {"MODRINTH_TOKEN": "mock", "CURSEFORGE_TOKEN": "mock"}, clear=True)
    @patch("publish.request")
    def test_posts_exact_bytes_and_records_ids(self, request):
        request.side_effect = [[], {"id": "mockMR"}, {"id": 120}]
        jars = self.validated()
        with contextlib.chdir(self.root), contextlib.redirect_stdout(io.StringIO()):
            publish.deliver(self.config, jars, ["modrinth", "curseforge"], self.ids, True)
            receipts = Path("release-report/uploaded.txt").read_text()
        self.assertIn("mockMR", receipts)
        self.assertIn("120", receipts)
        _, mr, cf = request.call_args_list
        self.assertEqual(mr.args[:2], ("modrinth", "/v2/version"))
        self.assertEqual(cf.args[:2], ("curseforge", "/api/projects/1866986/upload-file"))
        metadata = json.loads(cf.args[3].split(b"\r\n\r\n", 1)[1].split(b"\r\n", 1)[0])
        self.assertIsInstance(metadata["relations"]["projects"][0]["projectID"], int)
        for call, field in [(mr, b'data'), (cf, b'metadata')]:
            self.assertIn(b'name="' + field + b'"', call.args[3])
            self.assertIn(self.content, call.args[3])

    @patch.dict(os.environ, {"MODRINTH_TOKEN": "mock"}, clear=True)
    @patch("publish.request")
    def test_missing_secret_or_duplicate_prevents_posts(self, request):
        jars = self.validated()
        with contextlib.chdir(self.root), contextlib.redirect_stdout(io.StringIO()):
            with self.assertRaisesRegex(ValueError, "CURSEFORGE_TOKEN"):
                publish.deliver(self.config, jars, ["modrinth", "curseforge"], self.ids, True)
            request.assert_not_called()
            request.return_value = [self.data]
            with self.assertRaisesRegex(ValueError, "Already on Modrinth"):
                publish.deliver(self.config, jars, ["modrinth"], {}, True)
        request.assert_called_once()

    def test_missing_runtime_proof(self):
        original = self.log.read_text()
        for marker in ("deathMixin=true", "HC_AUTOPSY_ARTIFACT", "java 25", "- fabric-api", "activeRun=true"):
            self.log.write_text(original.replace(marker, "wrong"))
            with self.assertRaisesRegex(ValueError, "smoke"):
                self.validated()

    def test_project_ids(self):
        for name in ("modrinth_project_id", "curseforge_project_id", "curseforge_fabric_api_project_id"):
            with self.assertRaisesRegex(ValueError, "project"):
                publish.profiles(dict(self.config, **{name: "other"}), "")

    @patch.dict(os.environ, {"CURSEFORGE_TOKEN": "mock"}, clear=True)
    @patch("publish.request")
    def test_recover_one_file_without_replaying_modrinth(self, request):
        jars = self.validated()
        request.return_value = {"id": 40}
        with contextlib.chdir(self.root), contextlib.redirect_stdout(io.StringIO()):
            publish.deliver(self.config, jars, ["curseforge"], self.ids, True)
        request.assert_called_once()
        self.assertEqual(request.call_args.args[0], "curseforge")

    @patch.dict(os.environ, {"MODRINTH_TOKEN": "mock", "CURSEFORGE_TOKEN": "mock"}, clear=True)
    @patch("publish.request")
    def test_partial_failure_records_success_and_stops(self, request):
        jars = self.validated()
        request.side_effect = [[], {"id": "ok"}, RuntimeError("offline")]
        with contextlib.chdir(self.root), contextlib.redirect_stdout(io.StringIO()):
            with self.assertRaisesRegex(RuntimeError, "offline"):
                publish.deliver(self.config, jars, ["modrinth", "curseforge"], self.ids, True)
            self.assertEqual(Path("release-report/uploaded.txt").read_text().splitlines(),
                             [f"Published modrinth {self.pid} ID ok"])
        self.assertEqual(request.call_count, 3)

    def test_prerelease_game_ids_cannot_enter_either_loader(self):
        for game in ("24w33a", "26.3-snapshot-1", "26.3-alpha.1", "26.2-pre-3", "1.21.11-rc1"):
            fabric = dict(self.selection[self.name], modrinth_game_versions="26.2," + game)
            with self.subTest(loader="fabric", game=game), patch("publish.properties", return_value=fabric):
                with self.assertRaisesRegex(ValueError, "stable Minecraft"):
                    publish.profiles(self.config, "")
            neo = {"probe": {"release": True, "anchor": "1.21.1", "java": 17,
                             "runtimes": {"1.21.1": "21.1.268", game: "26.4.1.3-beta"}}}
            with self.subTest(loader="neoforge", game=game), patch.object(
                    Path, "read_bytes", return_value=json.dumps(neo).encode()):
                with self.assertRaisesRegex(ValueError, "stable Minecraft"):
                    publish.profiles(self.config, "")

    def test_stable_games_have_the_same_store_and_smoke_coverage(self):
        matrix = json.loads(Path("gradle/smoke-tests.json").read_bytes())["profiles"]
        for profile in publish.profiles(self.config, "").values():
            games = profile["modrinth_game_versions"].split(",")
            self.assertEqual(set(games), set(matrix[profile["profile_id"]]["game_versions"]))
        self.assertEqual(self.games, ["26.1", "26.1.1", "26.1.2", "26.2", "26.3", "26.4", "26.4.1"])
        catalog = [dict(id=n, name=name, gameVersionTypeID=83806) for name, n in self.ids.items()]
        with self.assertRaisesRegex(ValueError, "Missing"):
            publish.curseforge_ids(catalog, [*self.games, "26.3-snapshot-1"])
        data = publish.curseforge_metadata(self.data, self.ids, "306612", self.pid)
        self.assertEqual(data["gameVersions"], [self.ids[g] for g in [*self.games, "Fabric", "Server"]])

    def test_rejects_legacy_ranges_and_extra_snapshot_predicates(self):
        profile = self.selection[self.name]
        for predicate in (">=26.1 <=26.4.1", ["=" + g for g in self.games] + ["=26.3-alpha.1"]):
            result = io.BytesIO()
            with zipfile.ZipFile(io.BytesIO(self.content)) as original, zipfile.ZipFile(result, "w") as output:
                for name in original.namelist():
                    data = original.read(name)
                    if name == "fabric.mod.json":
                        meta = json.loads(data)
                        meta["depends"]["minecraft"] = predicate
                        data = json.dumps(meta)
                    output.writestr(name, data)
            with self.assertRaisesRegex(ValueError, "Wrong Fabric metadata"):
                publish.verify_fabric(self.config["mod_version"], profile, result.getvalue(), self.root)
