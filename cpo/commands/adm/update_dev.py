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

import pathlib
import re as regex
import shutil
import sys

from importlib import metadata

import cpo.utils.process

from cpo import distribution_package_name
from cpo.utils.error import CloudPakOperationsCLIException
from cpo.utils.logging import loglevel_command


@loglevel_command()
def update_dev():
    """Update the CLI to the latest development code"""

    if not _is_development_version(metadata.version(distribution_package_name)):
        raise CloudPakOperationsCLIException(
            f"Current version is not a development version (use 'uv tool upgrade {distribution_package_name}' "
            f"to upgrade a release version)"
        )

    if (uv_path := shutil.which("uv")) is None:
        raise CloudPakOperationsCLIException("uv executable not found in PATH")

    git_hub_url = _get_git_repository_url()

    cpo.utils.process.execute_command(
        pathlib.Path(uv_path),
        ["pip", "install", "--python", sys.executable, "--upgrade", git_hub_url],
    )


def _get_git_repository_url() -> str:
    package_metadata = metadata.metadata(distribution_package_name)
    candidates: list[str] = []

    if download_url := package_metadata.get("Download-URL"):
        candidates.append(download_url)

    for entry in package_metadata.get_all("Project-URL") or []:
        candidates.append(entry.split(",", 1)[-1].strip())

    for url in candidates:
        if search_result := regex.search(r"https://(.*)", url):
            git_hub_url_without_scheme = search_result.group(1).removesuffix(".git")

            return f"git+https://git@{git_hub_url_without_scheme}.git"

    raise CloudPakOperationsCLIException("Git repository URL could not be determined from package metadata")


def _is_development_version(version: str) -> bool:
    return version == "0.0.1" or "+" in version or ".dev" in version or ".post" in version
