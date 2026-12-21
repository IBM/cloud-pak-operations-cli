#  Copyright 2022, 2026 IBM Corporation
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

import importlib.metadata
import logging

from typing import Any

import click
import semver

import cpo.config.cluster_credentials_manager
import cpo.lib.click.utils

from cpo.lib.click.utils import get_semver_version
from cpo.lib.ibm_internal_plugin.ibm_internal_plugin_manager import IBMInternalPluginInstaller
from cpo.utils.logging import loglevel_command

logger = logging.getLogger(__name__)


@loglevel_command(
    context_settings=cpo.lib.click.utils.create_default_map_from_dict(
        cpo.config.cluster_credentials_manager.cluster_credentials_manager.get_current_credentials()
    )
)
@click.option(
    "--artifactory-username",
    help="Artifactory username (IBM e-mail address)",
    required=True,
)
@click.option(
    "--artifactory-password",
    help="Artifactory identity token (Artifactory website → 'Edit Profile' → 'Identity Tokens')",
    required=True,
)
@click.option(
    "--repository-url",
    default="https://na.artifactory.swg-devops.com/artifactory/api/pypi/hyc-cloud-pak-operations-cli-team-pypi-local/"
    "simple",
)
@click.option(
    "--store-credentials",
    help="Store Artifactory credentials in the uv credential store (required by 'uv tool upgrade' to upgrade the CLI "
    "when plug-ins are installed)",
    is_flag=True,
)
@click.option("--version", callback=get_semver_version, help="Plug-in version")
@click.argument("distribution-package-names", nargs=-1)
def install(
    artifactory_username: str,
    artifactory_password: str,
    distribution_package_names: list[str],
    repository_url: str,
    store_credentials: bool,
    version: semver.Version | None,
):
    """Install IBM-internal CLI plug-ins"""

    if version is not None and len(distribution_package_names) > 1:
        raise click.UsageError("--version can only be used with a single plug-in")

    kwargs: dict[str, Any] = {"store_credentials": store_credentials, "version": version}
    package_names_to_install: list[str] = []

    for distribution_package_name in distribution_package_names:
        if version is not None:
            if (
                local_distribution_package_version := _get_distribution_package_version(distribution_package_name)
            ) is not None:
                if version == local_distribution_package_version:
                    logger.info(f"Plug-in '{distribution_package_name}' (version: {version}) is already installed")

                    continue

                if version > local_distribution_package_version:
                    logger.info(
                        f"Upgrading plug-in '{distribution_package_name}' from version "
                        f"{local_distribution_package_version} to {version}"
                    )
                else:
                    logger.info(
                        f"Downgrading plug-in '{distribution_package_name}' from version "
                        f"{local_distribution_package_version} to {version}"
                    )

                kwargs["upgrade"] = True

        package_names_to_install.append(distribution_package_name)

    IBMInternalPluginInstaller(artifactory_username, artifactory_password, repository_url).install(
        package_names_to_install, **kwargs
    )


def _get_distribution_package_version(distribution_package_name: str) -> semver.Version | None:
    distribution_package_version: semver.Version | None = None

    try:
        distribution_package_version = semver.Version.parse(importlib.metadata.version(distribution_package_name))
    except importlib.metadata.PackageNotFoundError:
        pass

    return distribution_package_version
