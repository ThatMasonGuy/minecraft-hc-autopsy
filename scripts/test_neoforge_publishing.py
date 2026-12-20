"""Release and recovery checks for both loaders. No store credentials or network required."""

import contextlib
import hashlib
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zipfile

import publish


class NeoForgePublishingTest(unittest.TestCase):
    def setUp(self):
        self.config = publish.properties("gradle.properties")
        self.selection = publish.profiles(self.config, "")
        self.neo = {k: v for k, v in self.selection.items() if v["loader"] == "neoforge"}
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.notes = publish.release_notes(self.config, "neoforge")
        self.enterContext(contextlib.redirect_stdout(io.StringIO()))
        self.ids = {label: i for i, label in enumerate(
            ["NeoForge", "Server", *[g for p in self.neo.values() for g in p["runtimes"]]], 1)}

    def fixture(self, key, version=None):
        profile = self.neo[key]
        label = profile["range"]
        folder = self.root / f"validated-{key}"
        logs = folder / "smoke-logs" / key
        release = folder / "release" / key
        for directory in [logs, release, folder / "modrinth"]:
            directory.mkdir(parents=True, exist_ok=True)
        jar = release / f"hc-autopsy-neoforge-mc{label}-{self.config['mod_version']}.jar"
        games = list(profile["runtimes"])
        with zipfile.ZipFile(jar, "w") as archive:
            archive.writestr("tempeststudios/hcautopsy/HCAutopsyNeoForge.class", b"")
            archive.writestr("tempeststudios/hcautopsy/mixin/ServerPlayerMixin.class", b"")
            archive.writestr("hc-autopsy.mixins.json", json.dumps(dict(
                required=True, mixins=["ServerPlayerMixin"], compatibilityLevel="JAVA_17")))
            legacy = [game for game in games if game in {"1.20.2", "1.20.3", "1.20.4"}]
            for file, group in (("mods.toml", legacy), ("neoforge.mods.toml", [g for g in games if g not in legacy])):
                if group:
                    intervals = []
                    for game in group:
                        pin = profile["runtimes"][game]
                        parts = [int(n) for n in pin.split(".")[:-1]]
                        parts[-1] += 1
                        intervals.append(f"[{pin},{'.'.join(map(str, parts))})")
                    archive.writestr(f"META-INF/{file}", f"""
[[mixins]]
config="hc-autopsy.mixins.json"
[[mods]]
modId="hcautopsy"
version="{version or self.config['mod_version']}"
[[dependencies.hcautopsy]]
side="SERVER"
type="required"
mandatory=true
modId="neoforge"
versionRange="{','.join(intervals)}"
[[dependencies.hcautopsy]]
side="SERVER"
type="required"
mandatory=true
modId="minecraft"
versionRange="{','.join(f'[{game}]' for game in group)}"
""")
        checks = []
        for game, pin in profile["runtimes"].items():
            checks.append(dict(minecraft=game, neoforge=pin, side="server", passed=True))
            (logs / f"{game}-server.log").write_text(
                f"NeoForge {pin}\nStarting minecraft server version {game}\n"
                f"HCAUTOPSY_SERVER_SMOKE_TEST_PASS gameVersion={game} releaseProfile={label} "
                "installSet=neoforge-server-only deathMixin=true commandRegistered=true "
                "commandsExecuted=true functionalAssertions=true\nServer stopping - cleaning up run manager")
        report = dict(profile=label, sha256=hashlib.sha256(jar.read_bytes()).hexdigest(), checks=checks)
        (logs / "report.json").write_text(json.dumps(report))
        plan, _ = publish.neoforge_plan(self.config, profile, folder, "beta", "listed")
        (folder / "modrinth/upload-plan.json").write_text(json.dumps([plan]))
        return logs, jar

    def validate(self):
        return publish.validated(self.config, self.neo, self.root, "beta", "listed")

    def test_notes_default_to_shared_file_with_optional_loader_copy(self):
        with contextlib.chdir(self.root):
            shared = Path("gradle/release-notes") / (self.config["mod_version"] + ".md")
            shared.parent.mkdir(parents=True)
            shared.write_text("Shared notes")
            self.assertEqual(publish.release_notes(self.config, "neoforge"), "Shared notes")
            override = shared.parent / "neoforge" / shared.name
            override.parent.mkdir()
            override.write_text("NeoForge notes")
            self.assertEqual(publish.release_notes(self.config, "neoforge"), "NeoForge notes")
            self.assertEqual(publish.release_notes(self.config), "Shared notes")
            override.write_text("")
            with self.assertRaisesRegex(ValueError, "Empty"):
                publish.release_notes(self.config, "neoforge")

    def test_default_matrix_and_independent_filters(self):
        self.assertEqual(set(self.neo), {"neoforge-1.20.2-26.4.1"})
        self.assertEqual(len(self.selection), 3)
        self.assertEqual([len(p["runtimes"]) for p in self.neo.values()], [24])
        self.assertEqual(len({p["profile_id"] for p in self.selection.values()}), 3)
        mixed = publish.profiles(self.config, "26.1-26.4.1, neoforge-1.20.2-26.4.1")
        self.assertEqual([p["loader"] for p in mixed.values()], ["fabric", "neoforge"])
        for profile in mixed.values():
            self.assertEqual(profile["modrinth_game_versions"].split(",")[-2:], ["26.4", "26.4.1"])
        for bad in ("1.20.2-26.4.1", "neoforge-1.21.8", "neoforge-../", "26.1-26.4", "neoforge-1.21.2-26.4",
                    "neoforge-1.20.2-26.4.1,neoforge-1.20.2-26.4.1"):
            with self.assertRaises(ValueError):
                publish.profiles(self.config, bad)
        with patch.object(Path, "read_bytes", return_value=b'{"future": {"release": false}}'):
            with self.assertRaises(ValueError):
                publish.profiles(self.config, "neoforge-future")

    @patch("publish.request")
    def test_preflight_only_requires_selected_loaders(self, request):
        request.return_value = [dict(name=label, id=i, gameVersionTypeID=5) for label, i in self.ids.items()]
        output = self.root / "outputs"
        with patch.dict(os.environ, GITHUB_OUTPUT=str(output)):
            publish.preflight(self.neo, ["curseforge"])
            request.assert_called_once_with("curseforge", "/api/game/versions")
            values = dict(line.split("=", 1) for line in output.read_text().splitlines())
            self.assertEqual(json.loads(values["profiles"]), list(self.neo))
            self.assertEqual(json.loads(values["curseforge_ids"]), self.ids)
            request.return_value = request.return_value[1:]
            with self.assertRaisesRegex(ValueError, "NeoForge"):
                publish.preflight(self.neo, ["curseforge"])

    def test_rejects_candidate_version(self):
        with self.assertRaisesRegex(ValueError, "Wrong mod or version"):
            self.fixture(next(iter(self.neo)), version=self.config["mod_version"] + "-candidate")

    def test_mismatched_smoke_does_not_reach_either_store(self):
        for key in self.neo:
            logs, jar = self.fixture(key)
        report = json.loads((logs / "report.json").read_bytes())
        first = report["checks"][0]
        for edit in [{"passed": False}, {"minecraft": "26.5"}, {"neoforge": "0"}, {"side": "client"}]:
            (logs / "report.json").write_text(json.dumps(dict(report, checks=[dict(first, **edit), *report["checks"][1:]])))
            with self.assertRaisesRegex(ValueError, "smoke"):
                self.validate()
        (logs / "report.json").write_text(json.dumps(report))
        jar.write_bytes(jar.read_bytes() + b"changed")
        with self.assertRaisesRegex(ValueError, "smoke"):
            self.validate()

    def test_rejects_wrong_loader_dependencies_or_hash(self):
        for key in self.neo:
            self.fixture(key)
        path = self.root / f"validated-{key}/modrinth/upload-plan.json"
        [plan] = json.loads(path.read_bytes())
        for edit in [{"loaders": ["fabric"]}, {"dependencies": [{"project_id": "P7dR8mSH"}]},
                     {"version_type": "release"}, {"game_versions": ["26.4"]}, {"changelog": "different"}]:
            path.write_text(json.dumps([dict(plan, metadata=dict(plan["metadata"], **edit))]))
            with self.assertRaisesRegex(ValueError, "upload plan"):
                self.validate()
        path.write_text(json.dumps([dict(plan, sha512="wrong")]))
        with self.assertRaisesRegex(ValueError, "upload plan"):
            self.validate()

    @patch.dict(os.environ, {"MODRINTH_TOKEN": "mock", "CURSEFORGE_TOKEN": "mock"}, clear=True)
    @patch("publish.request")
    def test_both_stores_send_identical_neoforge_bytes_and_no_fabric_dependency(self, request):
        for key in self.neo:
            self.fixture(key)
        jars = self.validate()
        request.side_effect = [[], {"id": "m1"}, {"id": 1}]
        with contextlib.chdir(self.root):
            publish.deliver(self.config, jars, ["modrinth", "curseforge"], self.ids, False)
            request.assert_not_called()
            publish.deliver(self.config, jars, ["modrinth", "curseforge"], self.ids, True)
        self.assertEqual(request.call_count, 3)
        report = self.root / "release-report"
        self.assertEqual(len((report / "uploaded.txt").read_text().splitlines()), 2)
        for index, (key, data, filename, jar) in enumerate(jars):
            label = self.neo[key]["range"]
            self.assertEqual(data["version_number"], self.config["mod_version"] + "+neoforge-mc" + label)
            self.assertEqual(data["loaders"], ["neoforge"])
            self.assertEqual(data["dependencies"], [])
            self.assertEqual(data["game_versions"], list(self.neo[key]["runtimes"]))
            cf = json.loads((report / f"curseforge-{key}.json").read_bytes())
            self.assertEqual(cf["file"], filename)
            self.assertEqual(cf["sha512"], hashlib.sha512(jar).hexdigest())
            self.assertEqual(cf["metadata"]["releaseType"], "beta")
            self.assertEqual(cf["metadata"]["changelog"], self.notes)
            self.assertNotIn("relations", cf["metadata"])
            self.assertEqual(cf["metadata"]["gameVersions"],
                             [self.ids[x] for x in [*data["game_versions"], "NeoForge", "Server"]])
            for call in request.call_args_list[1 + 2 * index:3 + 2 * index]:
                self.assertIn(jar, call.args[3])

    @patch("publish.request")
    def test_recovery_rejects_a_fabric_listing_with_a_matching_filename(self, request):
        for key in self.neo:
            self.fixture(key)
        jars = self.validate()
        listed = [dict(data, status="listed", id=key, files=[dict(primary=True, filename=filename,
                       hashes={"sha512": hashlib.sha512(jar).hexdigest()})]) for key, data, filename, jar in jars]
        request.return_value = listed
        publish.check_listed(self.config, jars)
        listed[0]["loaders"] = ["fabric"]
        with self.assertRaisesRegex(ValueError, "one listed"):
            publish.check_listed(self.config, jars)
