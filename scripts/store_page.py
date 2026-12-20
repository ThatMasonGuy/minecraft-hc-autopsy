"""Shared copy, credentials and CLI for the two store listings."""

import argparse
import http.client
import os
import re
import sys
from pathlib import Path
from typing import NamedTuple

ROOT = Path(__file__).resolve().parents[1]
COPY = ROOT / "gradle/modrinth-project-pages.md"
AGENT = "ThatMasonGuy/minecraft-hc-autopsy (project page)"


class Page(NamedTuple):
    summary: str
    body: str


def page_fields(markdown):
    parts = re.split(r"^## (Summary|Description|Live Update Record)[ \t]*\r?$", markdown, flags=re.MULTILINE)
    if parts[1::2] != ["Summary", "Description", "Live Update Record"]:
        raise ValueError("Expected one Summary, Description and Live Update Record in that order")
    summary, body = parts[2].strip(), parts[4].strip()
    if not summary or len(summary) > 256 or "\n" in summary or not body:
        raise ValueError("Expected a one-line summary up to 256 characters and a nonempty description")
    return Page(summary, body)


def read_page():
    return page_fields(COPY.read_text(encoding="utf-8"))


def project_token(name):
    value = os.environ.get(name, "").strip()
    if not value and (ROOT / ".env").is_file():
        for line in (ROOT / ".env").read_text(encoding="utf-8-sig").splitlines():
            key, _, raw = line.partition("=")
            if key.strip() == name:
                value = raw.strip().strip("\"'")
                break
    if not value:
        raise ValueError(f"Set {name} in the environment or the ignored .env file")
    if not value.isascii() or not value.isprintable() or " " in value:
        raise ValueError(f"Invalid {name} format")
    return value


def run_cli(sync, description):
    cli = argparse.ArgumentParser(description=description, allow_abbrev=False)
    cli.add_argument("--apply", action="store_true", help="Write changed supported fields and check the result")
    try:
        sys.exit(sync(cli.parse_args().apply))
    except (OSError, http.client.HTTPException) as error:
        # A malformed server response may include request headers. Do not log it.
        sys.exit(f"Project page sync failed: {type(error).__name__}. Check the listing before retrying.")
    except (KeyError, ValueError, RuntimeError) as error:
        sys.exit(f"Project page sync failed: {error}")
