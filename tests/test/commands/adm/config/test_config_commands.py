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


def test_set_unset(tmp_path: pathlib.Path, monkeypatch: pytest.MonkeyPatch):
    """Tests 'cpo adm config set-bool' and 'cpo adm config unset'"""

    settings_file_path = tmp_path / "settings.json"

    monkeypatch.setattr(
        cpo.config.configuration_manager,
        "get_settings_file_path",
        lambda: settings_file_path,
    )

    # check that key-value pairs were added to settings.json
    runner = click.testing.CliRunner()
    runner.invoke(
        cli,  # type: ignore
        [
            "adm",
            "config",
            "set-bool",
            "--key",
            "key",
            "--value",
            "true",
        ],
    )

    value = cpo.config.configuration_manager.get_config_value("key", bool)

    assert value is True

    # check that key-value pairs were removed from settings.json
    runner = click.testing.CliRunner()
    runner.invoke(
        cli,  # type: ignore
        [
            "adm",
            "config",
            "unset",
            "--key",
            "key",
        ],
    )

    value = cpo.config.configuration_manager.get_config_value("key", bool, False)

    assert value is False
    assert not settings_file_path.exists()
