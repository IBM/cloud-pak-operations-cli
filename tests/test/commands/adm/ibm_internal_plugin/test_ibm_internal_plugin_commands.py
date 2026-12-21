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

from unittest.mock import MagicMock

import click.testing
import pytest

from cpo.cpo import cli


def test_install_command(monkeypatch: pytest.MonkeyPatch):
    """Tests 'cpo adm ibm-internal-plugin install' command"""

    install_mock = MagicMock()

    monkeypatch.setattr(
        "cpo.commands.adm.ibm_internal_plugin.install.IBMInternalPluginInstaller.install",
        install_mock,
    )

    runner = click.testing.CliRunner()
    result = runner.invoke(
        cli,
        [
            "adm",
            "ibm-internal-plugin",
            "install",
            "--artifactory-username",
            "user@ibm.com",
            "--artifactory-password",
            "secret",
            "plugin-1",
        ],
    )

    assert result.exit_code == 0

    install_mock.assert_called_once_with(["plugin-1"], store_credentials=False, version=None)


def test_install_command_version_with_multiple_plugins(monkeypatch: pytest.MonkeyPatch):
    """Tests that 'cpo adm ibm-internal-plugin install' rejects --version in combination with several plug-ins"""

    install_mock = MagicMock()

    monkeypatch.setattr(
        "cpo.commands.adm.ibm_internal_plugin.install.IBMInternalPluginInstaller.install",
        install_mock,
    )

    runner = click.testing.CliRunner()
    result = runner.invoke(
        cli,
        [
            "adm",
            "ibm-internal-plugin",
            "install",
            "--artifactory-username",
            "user@ibm.com",
            "--artifactory-password",
            "secret",
            "--version",
            "1.0.0",
            "plugin-1",
            "plugin-2",
        ],
    )

    assert result.exit_code == 2
    assert "--version can only be used with a single plug-in" in result.output

    install_mock.assert_not_called()


def test_upgrade_plugins_command(monkeypatch: pytest.MonkeyPatch):
    """Tests 'cpo adm ibm-internal-plugin upgrade-plugins' command"""

    get_packages_mock = MagicMock(return_value=[["plugin-1", "2.0.0"]])
    install_mock = MagicMock()

    monkeypatch.setattr(
        "cpo.commands.adm.ibm_internal_plugin.upgrade_plugins.IBMInternalPluginInstaller.get_packages",
        get_packages_mock,
    )

    monkeypatch.setattr(
        "cpo.commands.adm.ibm_internal_plugin.upgrade_plugins.IBMInternalPluginInstaller.install",
        install_mock,
    )

    monkeypatch.setattr(
        "cpo.commands.adm.ibm_internal_plugin.upgrade_plugins.importlib.metadata.version",
        lambda _pkg: "1.0.0",
    )

    runner = click.testing.CliRunner()
    result = runner.invoke(
        cli,
        [
            "adm",
            "ibm-internal-plugin",
            "upgrade-plugins",
            "--artifactory-username",
            "user@ibm.com",
            "--artifactory-password",
            "secret",
        ],
    )

    assert result.exit_code == 0

    install_mock.assert_called_once_with(["plugin-1"], store_credentials=False, upgrade=True)
