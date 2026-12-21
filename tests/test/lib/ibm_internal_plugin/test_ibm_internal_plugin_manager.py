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

from unittest.mock import MagicMock

import pytest

from cpo.lib.ibm_internal_plugin.ibm_internal_plugin_manager import IBMInternalPluginInstaller
from cpo.utils.error import CloudPakOperationsCLIException


def test_install_success(monkeypatch: pytest.MonkeyPatch):
    """Tests that IBMInternalPluginInstaller.install runs uv pip install with correct parameters"""

    monkeypatch.setattr(
        "cpo.lib.ibm_internal_plugin.ibm_internal_plugin_manager.shutil.which",
        lambda cmd: "/usr/local/bin/uv" if cmd == "uv" else None,
    )

    execute_command_mock = MagicMock()

    monkeypatch.setattr("cpo.utils.process.execute_command", execute_command_mock)

    installer = IBMInternalPluginInstaller("user@ibm.com", "secret", "https://artifactory.example.com/simple")
    installer.install(["my-plugin"], version="1.0.0", upgrade=True)

    execute_command_mock.assert_called_once_with(
        pathlib.Path("/usr/local/bin/uv"),
        [
            "pip",
            "install",
            "--default-index",
            "https://pypi.org/simple",
            "--index",
            "https://user%40ibm.com:secret@artifactory.example.com/simple",
            "--python",
            sys.executable,
            "--upgrade",
            "my-plugin==1.0.0",
        ],
    )


def test_install_uv_not_found(monkeypatch: pytest.MonkeyPatch):
    """Tests that IBMInternalPluginInstaller.install raises error when uv is not found"""

    monkeypatch.setattr(
        "cpo.lib.ibm_internal_plugin.ibm_internal_plugin_manager.shutil.which",
        lambda _cmd: None,
    )

    installer = IBMInternalPluginInstaller("user@ibm.com", "secret", "https://artifactory.example.com/simple")

    with pytest.raises(CloudPakOperationsCLIException, match="uv executable not found in PATH"):
        installer.install(["my-plugin"])


def test_install_no_plugins(monkeypatch: pytest.MonkeyPatch):
    """Tests that IBMInternalPluginInstaller.install does nothing if there are no plug-ins to install"""

    execute_command_mock = MagicMock()

    monkeypatch.setattr("cpo.utils.process.execute_command", execute_command_mock)

    IBMInternalPluginInstaller("user@ibm.com", "secret", "https://artifactory.example.com/simple").install([])

    execute_command_mock.assert_not_called()


def test_install_uv_tool(monkeypatch: pytest.MonkeyPatch, tmp_path: pathlib.Path):
    """Tests that IBMInternalPluginInstaller.install records plug-ins in the uv tool receipt"""

    (tmp_path / "uv-receipt.toml").write_text(
        '[tool]\nrequirements = [{ name = "cloud-pak-operations-cli" }, { name = "other-plugin" }]\n'
    )

    monkeypatch.setattr("cpo.lib.ibm_internal_plugin.ibm_internal_plugin_manager.sys.prefix", str(tmp_path))
    monkeypatch.setattr(
        "cpo.lib.ibm_internal_plugin.ibm_internal_plugin_manager.shutil.which",
        lambda cmd: "/usr/local/bin/uv" if cmd == "uv" else None,
    )

    monkeypatch.setattr(
        "cpo.lib.ibm_internal_plugin.ibm_internal_plugin_manager.cli_distribution_package_name",
        "cloud-pak-operations-cli",
    )

    execute_command_mock = MagicMock()

    monkeypatch.setattr("cpo.utils.process.execute_command", execute_command_mock)

    installer = IBMInternalPluginInstaller("user@ibm.com", "secret", "https://artifactory.example.com/simple")
    installer.install(["my-plugin"], version="1.0.0", upgrade=True, store_credentials=True)

    assert execute_command_mock.call_args_list[0].args == (
        pathlib.Path("/usr/local/bin/uv"),
        [
            "auth",
            "login",
            "https://artifactory.example.com/simple",
            "--username",
            "user@ibm.com",
            "--password",
            "secret",
        ],
    )

    assert execute_command_mock.call_args_list[1].args == (
        pathlib.Path("/usr/local/bin/uv"),
        [
            "tool",
            "install",
            "--default-index",
            "https://pypi.org/simple",
            "--index",
            "https://user%40ibm.com:secret@artifactory.example.com/simple",
            "--with",
            "other-plugin",
            "--with",
            "my-plugin==1.0.0",
            "--upgrade-package",
            "my-plugin",
            "cloud-pak-operations-cli",
        ],
    )


def test_install_uv_tool_multiple_plugins(monkeypatch: pytest.MonkeyPatch, tmp_path: pathlib.Path):
    """Tests that IBMInternalPluginInstaller.install installs several plug-ins using a single uv invocation"""

    (tmp_path / "uv-receipt.toml").write_text(
        '[tool]\nrequirements = [{ name = "cloud-pak-operations-cli" }, { name = "plugin-a" }, { name = "other" }]\n'
    )

    monkeypatch.setattr("cpo.lib.ibm_internal_plugin.ibm_internal_plugin_manager.sys.prefix", str(tmp_path))
    monkeypatch.setattr(
        "cpo.lib.ibm_internal_plugin.ibm_internal_plugin_manager.shutil.which",
        lambda cmd: "/usr/local/bin/uv" if cmd == "uv" else None,
    )
    monkeypatch.setattr(
        "cpo.lib.ibm_internal_plugin.ibm_internal_plugin_manager.cli_distribution_package_name",
        "cloud-pak-operations-cli",
    )

    execute_command_mock = MagicMock()

    monkeypatch.setattr("cpo.utils.process.execute_command", execute_command_mock)

    IBMInternalPluginInstaller("user@ibm.com", "secret", "https://artifactory.example.com/simple").install(
        ["plugin-a", "plugin-b"], upgrade=True
    )

    execute_command_mock.assert_called_once_with(
        pathlib.Path("/usr/local/bin/uv"),
        [
            "tool",
            "install",
            "--default-index",
            "https://pypi.org/simple",
            "--index",
            "https://user%40ibm.com:secret@artifactory.example.com/simple",
            "--with",
            "other",
            "--with",
            "plugin-a",
            "--with",
            "plugin-b",
            "--upgrade-package",
            "plugin-a",
            "--upgrade-package",
            "plugin-b",
            "cloud-pak-operations-cli",
        ],
    )


def test_install_uv_tool_without_storing_credentials(monkeypatch: pytest.MonkeyPatch, tmp_path: pathlib.Path):
    """Tests that IBMInternalPluginInstaller.install does not run 'uv auth login' unless requested"""

    (tmp_path / "uv-receipt.toml").write_text('[tool]\nrequirements = [{ name = "cloud-pak-operations-cli" }]\n')

    monkeypatch.setattr("cpo.lib.ibm_internal_plugin.ibm_internal_plugin_manager.sys.prefix", str(tmp_path))
    monkeypatch.setattr(
        "cpo.lib.ibm_internal_plugin.ibm_internal_plugin_manager.shutil.which",
        lambda cmd: "/usr/local/bin/uv" if cmd == "uv" else None,
    )

    monkeypatch.setattr(
        "cpo.lib.ibm_internal_plugin.ibm_internal_plugin_manager.cli_distribution_package_name",
        "cloud-pak-operations-cli",
    )

    execute_command_mock = MagicMock()

    monkeypatch.setattr("cpo.utils.process.execute_command", execute_command_mock)

    IBMInternalPluginInstaller("user@ibm.com", "secret", "https://artifactory.example.com/simple").install(
        ["my-plugin"]
    )

    execute_command_mock.assert_called_once()

    assert execute_command_mock.call_args.args[1][:2] == ["tool", "install"]
