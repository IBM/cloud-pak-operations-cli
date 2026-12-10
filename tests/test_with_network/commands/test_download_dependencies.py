#  Copyright 2021, 2026 IBM Corporation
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

import os
import pathlib
import re as regex

import click.testing
import pytest

import cpo.config
import cpo.utils.file
import cpo.utils.operating_system

from cpo.config.binaries_manager import binaries_manager
from cpo.cpo import cli


def _check_executable_exists(bin_directory_path: pathlib.Path, executable_name: str):
    executable_exists = False
    executable_extension = (
        ".exe"
        if (cpo.utils.operating_system.get_operating_system() == cpo.utils.operating_system.OperatingSystem.WINDOWS)
        else ""
    )

    pattern = f"{executable_name}-\\d+.\\d+.\\d+{executable_extension}"

    for file in pathlib.Path(bin_directory_path).iterdir():
        if regex.match(pattern, file.name):
            executable_exists = True

            break

    assert executable_exists


def test_command(tmp_path: pathlib.Path, monkeypatch: pytest.MonkeyPatch):
    """Tests that cpo adm download-dependencies downloads
    dependencies"""

    monkeypatch.setattr(
        cpo.config.configuration_manager,
        "get_home_directory_path",
        lambda: tmp_path,
    )

    if binaries_manager.get_binaries_file_path().exists():
        os.remove(binaries_manager.get_binaries_file_path())

    bin_directory_path = cpo.config.configuration_manager.get_bin_directory_path()

    if bin_directory_path.exists():
        for entry in bin_directory_path.iterdir():
            if entry.is_file():
                os.remove(entry)

    runner = click.testing.CliRunner()
    result = runner.invoke(cli, ["adm", "download-dependencies"])  # type: ignore

    assert result.exit_code == 0

    _check_executable_exists(bin_directory_path, "ibmcloud")
    _check_executable_exists(bin_directory_path, "oc")
    _check_executable_exists(bin_directory_path, "openshift-install")
