#  Copyright 2026 IBM Corporation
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
import sys

from email.message import Message
from unittest.mock import MagicMock

import click.testing
import pytest

from cpo.cpo import cli
from cpo.utils.error import CloudPakOperationsCLIException


def test_update_dev_success(monkeypatch: pytest.MonkeyPatch):
    """Tests 'cpo adm update-dev' when running with a dev version and uv available"""

    monkeypatch.setattr(
        "cpo.commands.adm.update_dev.metadata.version",
        lambda _dist: "0.14.1.post1+git.afd84ef0",
    )

    msg = Message()
    msg["Project-URL"] = "repository, https://github.com/IBM/cloud-pak-operations-cli"

    monkeypatch.setattr(
        "cpo.commands.adm.update_dev.metadata.metadata",
        lambda _dist: msg,
    )

    monkeypatch.setattr(
        "cpo.commands.adm.update_dev.shutil.which",
        lambda cmd: "/usr/local/bin/uv" if cmd == "uv" else None,
    )

    execute_command_mock = MagicMock()

    monkeypatch.setattr("cpo.utils.process.execute_command", execute_command_mock)

    runner = click.testing.CliRunner()
    result = runner.invoke(cli, ["adm", "update-dev"])

    assert result.exit_code == 0

    execute_command_mock.assert_called_once_with(
        pathlib.Path("/usr/local/bin/uv"),
        [
            "pip",
            "install",
            "--python",
            sys.executable,
            "--upgrade",
            "git+https://git@github.com/IBM/cloud-pak-operations-cli.git",
        ],
    )


def test_update_dev_release_version_error(monkeypatch: pytest.MonkeyPatch):
    """Tests that 'cpo adm update-dev' fails if the current version is a release version"""

    monkeypatch.setattr(
        "cpo.commands.adm.update_dev.metadata.version",
        lambda _dist: "0.14.1",
    )

    runner = click.testing.CliRunner()
    result = runner.invoke(cli, ["adm", "update-dev"])

    assert result.exit_code != 0
    assert isinstance(result.exception, CloudPakOperationsCLIException)
    assert "Current version is not a development version" in str(result.exception)
    assert "uv tool upgrade cloud-pak-operations-cli" in str(result.exception)


def test_update_dev_uv_not_found(monkeypatch: pytest.MonkeyPatch):
    """Tests that 'cpo adm update-dev' fails if uv is not in PATH"""

    monkeypatch.setattr(
        "cpo.commands.adm.update_dev.metadata.version",
        lambda _dist: "0.0.1",
    )

    monkeypatch.setattr(
        "cpo.commands.adm.update_dev.shutil.which",
        lambda _cmd: None,
    )

    runner = click.testing.CliRunner()
    result = runner.invoke(cli, ["adm", "update-dev"])

    assert result.exit_code != 0
    assert isinstance(result.exception, CloudPakOperationsCLIException)
    assert "uv executable not found in PATH" in str(result.exception)


def test_update_dev_git_url_missing(monkeypatch: pytest.MonkeyPatch):
    """Tests that 'cpo adm update-dev' fails if the repository URL cannot be determined"""

    monkeypatch.setattr(
        "cpo.commands.adm.update_dev.metadata.version",
        lambda _dist: "0.0.1",
    )

    monkeypatch.setattr(
        "cpo.commands.adm.update_dev.shutil.which",
        lambda cmd: "/usr/local/bin/uv" if cmd == "uv" else None,
    )

    monkeypatch.setattr(
        "cpo.commands.adm.update_dev.metadata.metadata",
        lambda _dist: Message(),
    )

    runner = click.testing.CliRunner()
    result = runner.invoke(cli, ["adm", "update-dev"])

    assert result.exit_code != 0
    assert isinstance(result.exception, CloudPakOperationsCLIException)
    assert "Git repository URL could not be determined" in str(result.exception)
