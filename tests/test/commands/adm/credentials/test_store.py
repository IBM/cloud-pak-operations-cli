#  Copyright 2024, 2026 IBM Corporation
#
#  Licensed under the Apache License, Version 2.0 (the "License");
#  you may not use this file except in compliance with the License.
#  You may obtain a copy of the License at
#
#  http://www.apache.org/licenses/LICENSE-2.0
#
#  Unless required by applicable law or agreed to in writing, software
#  distributed under the License is distributed on an "AS IS" BASIS,
#  WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
#  See the License for the specific language governing permissions and
#  limitations under the License.

import pathlib

import click.testing
import pytest

import cpo.commands.adm.credentials.store
import cpo.config
import cpo.lib.click.utils

from cpo.cpo import cli


def test_store(tmp_path: pathlib.Path, monkeypatch: pytest.MonkeyPatch):
    """Tests that cpo adm credentials store creates credentials.json"""

    credentials_file_path = tmp_path / "credentials.json"

    monkeypatch.setattr(
        cpo.config.configuration_manager,
        "get_credentials_file_path",
        lambda: credentials_file_path,
    )

    # check that key-value pairs were added to credentials.json
    runner = click.testing.CliRunner()
    runner.invoke(
        cli,  # type: ignore
        [
            "adm",
            "credentials",
            "store",
            "--credentials-key",
            "credentials_key",
            "--credentials-value",
            "credentials_value",
        ],
    )

    default_map = _load_credentials_file(credentials_file_path)

    assert "credentials_key" in default_map
    assert default_map["credentials_key"] == "credentials_value"

    # check that key-value pairs were removed from credentials.json
    runner = click.testing.CliRunner()
    runner.invoke(
        cli,  # type: ignore
        [
            "adm",
            "credentials",
            "rm",
            "--credentials-key",
            "credentials_key",
        ],
    )

    default_map = _load_credentials_file(credentials_file_path)

    assert "credentials_key" not in default_map


def _load_credentials_file(credentials_file_path: pathlib.Path):
    json = cpo.lib.click.utils.create_default_map_from_json_file(credentials_file_path)

    assert "default_map" in json

    default_map = json["default_map"]

    return default_map
