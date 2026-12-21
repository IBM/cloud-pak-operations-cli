#  Copyright 2023, 2026 IBM Corporation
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
import shutil
import sys
import tomllib
import urllib.parse

from typing import Any

import click
import semver

from pypi_simple import PyPISimple

import cpo.utils.process

from cpo import distribution_package_name as cli_distribution_package_name
from cpo.utils.error import CloudPakOperationsCLIException


class IBMInternalPluginInstaller:
    def __init__(self, artifactory_username: str, artifactory_password: str, repository_url: str):
        self._artifactory_password = artifactory_password
        self._artifactory_username = artifactory_username

        if repository_url.startswith("http://"):
            self._repository_url = repository_url.removeprefix("http://")
            self._scheme = "http"
        elif repository_url.startswith("https://"):
            self._repository_url = repository_url.removeprefix("https://")
            self._scheme = "https"
        else:
            self._repository_url = repository_url
            self._scheme = "https"

    def get_packages(self) -> list[list[str]]:
        """Lists IBM-internal CLI plug-ins"""

        package_list: list[list[str]] = []

        with PyPISimple(
            auth=(self._artifactory_username, self._artifactory_password),
            endpoint=f"{self._scheme}://{self._repository_url}",
        ) as client:
            for project_name in client.get_index_page().projects:
                packages = client.get_project_page(project_name).packages
                sdists = list(filter(lambda package: package.package_type == "sdist", packages))
                sdists.sort(
                    key=lambda distribution_package: (
                        semver.Version.parse(distribution_package.version)
                        if distribution_package.version is not None
                        else semver.Version(0)
                    ),
                    reverse=True,
                )

                wheels = list(filter(lambda package: package.package_type == "wheel", packages))
                wheels.sort(
                    key=lambda distribution_package: (
                        semver.Version.parse(distribution_package.version)
                        if distribution_package.version is not None
                        else semver.Version(0)
                    ),
                    reverse=True,
                )

                if (len(wheels) != 0) and (wheels[0].version is not None):
                    package_list.append([project_name, wheels[0].version])
                elif (len(sdists) != 0) and (sdists[0].version is not None):
                    package_list.append([project_name, sdists[0].version])

        return package_list

    def install(self, distribution_package_names: list[str], **kwargs):
        """Install IBM-internal CLI plug-ins

        The "upgrade" and "version" keyword arguments apply to all given plug-ins.
        """

        if len(distribution_package_names) == 0:
            return

        if (uv_path := shutil.which("uv")) is None:
            raise CloudPakOperationsCLIException("uv executable not found in PATH")

        if (receipt := self._get_uv_tool_receipt()) is not None:
            self._install_into_uv_tool(pathlib.Path(uv_path), receipt, distribution_package_names, **kwargs)

            return

        args = [
            "pip",
            "install",
            "--default-index",
            "https://pypi.org/simple",
            "--index",
            f"{self._scheme}://{urllib.parse.quote(self._artifactory_username)}:"
            f"{urllib.parse.quote(self._artifactory_password)}@{self._repository_url}",
            "--python",
            sys.executable,
        ]

        if ((upgrade := kwargs.get("upgrade")) is not None) and upgrade:
            args.append("--upgrade")

        version = kwargs.get("version")

        args.extend(
            distribution_package_name if version is None else f"{distribution_package_name}=={version}"
            for distribution_package_name in distribution_package_names
        )

        cpo.utils.process.execute_command(pathlib.Path(uv_path), args)

    def _get_uv_tool_receipt(self) -> dict[str, Any] | None:
        """Returns the content of uv-receipt.toml if the CLI has been installed
        using 'uv tool install'"""

        receipt_path = pathlib.Path(sys.prefix) / "uv-receipt.toml"

        if not receipt_path.is_file():
            return None

        with receipt_path.open("rb") as file:
            return tomllib.load(file)

    def _install_into_uv_tool(
        self, uv_path: pathlib.Path, receipt: dict[str, Any], plugin_distribution_package_names: list[str], **kwargs
    ):
        """Installs CLI plug-ins in a way that is recorded in the uv tool receipt

        Packages installed using "uv pip install" into a tool environment are not part of the tool's requirements and
        are therefore removed by "uv tool upgrade". Plug-ins are thus added to the tool's "--with" requirements.
        """

        main_requirement: str | None = None
        normalized_plugin_names = {self._normalize_name(name) for name in plugin_distribution_package_names}
        with_requirements: list[str] = []

        for requirement in receipt.get("tool", {}).get("requirements", []):
            requirement_string = self._to_requirement_string(requirement)

            if self._normalize_name(requirement["name"]) == self._normalize_name(cli_distribution_package_name):
                main_requirement = requirement_string
            elif self._normalize_name(requirement["name"]) not in normalized_plugin_names:
                with_requirements.append(requirement_string)

        if main_requirement is None:
            raise CloudPakOperationsCLIException(
                f"Requirement for '{cli_distribution_package_name}' not found in uv tool receipt"
            )

        version = kwargs.get("version")

        with_requirements.extend(
            plugin_distribution_package_name if version is None else f"{plugin_distribution_package_name}=={version}"
            for plugin_distribution_package_name in plugin_distribution_package_names
        )

        repository_url = f"{self._scheme}://{self._repository_url}"

        if kwargs.get("store_credentials"):
            click.echo(f"Storing credentials for '{repository_url}' in the uv credential store")

            # store credentials so that "uv tool upgrade" can access the index
            cpo.utils.process.execute_command(
                uv_path,
                [
                    "auth",
                    "login",
                    repository_url,
                    "--username",
                    self._artifactory_username,
                    "--password",
                    self._artifactory_password,
                ],
            )
        else:
            click.echo(
                f"Warning: credentials for '{repository_url}' are not stored, 'uv tool upgrade' will fail to access "
                f"the repository unless credentials are provided (use the --store-credentials option or run 'uv auth "
                f"login {repository_url} --username {self._artifactory_username}')",
                err=True,
            )

        args = [
            "tool",
            "install",
            "--default-index",
            "https://pypi.org/simple",
            "--index",
            f"{self._scheme}://{urllib.parse.quote(self._artifactory_username)}:"
            f"{urllib.parse.quote(self._artifactory_password)}@{self._repository_url}",
        ]

        for with_requirement in with_requirements:
            args.extend(["--with", with_requirement])

        if kwargs.get("upgrade"):
            for plugin_distribution_package_name in plugin_distribution_package_names:
                args.extend(["--upgrade-package", plugin_distribution_package_name])

        args.append(main_requirement)

        cpo.utils.process.execute_command(uv_path, args)

    @staticmethod
    def _normalize_name(name: str) -> str:
        return name.lower().replace("_", "-").replace(".", "-")

    @staticmethod
    def _to_requirement_string(requirement: dict[str, Any]) -> str:
        extras = f"[{','.join(requirement['extras'])}]" if requirement.get("extras") else ""

        return f"{requirement['name']}{extras}{requirement.get('specifier', '')}"
