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
    installer.install("my-plugin", version="1.0.0", upgrade=True)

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
        installer.install("my-plugin")
