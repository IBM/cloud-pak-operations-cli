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

from typing import TypedDict

import click.testing
import pytest

import cpo.lib.cluster
import cpo.lib.cluster.cluster_factory

from cpo.config.cluster_credentials_manager import cluster_credentials_manager
from cpo.cpo import cli
from cpo.lib.cluster.cluster import AbstractCluster, ClusterData


class UnitTestClusterData(TypedDict):
    alias: str
    server: str


class UnitTestCluster(AbstractCluster):
    def __init__(self, server: str, cluster_data: ClusterData):
        super().__init__(server, cluster_data)

    # override
    def get_password(self) -> str:
        return ""

    # override
    def get_username(self) -> str:
        return ""


class UnitTestClusterFactory(cpo.lib.cluster.cluster_factory.AbstractClusterFactory):
    def create_cluster(self, server: str, cluster_data: ClusterData) -> AbstractCluster:
        return UnitTestCluster(server, cluster_data)

    def get_cluster_type_name(self):
        return ""


cpo.lib.cluster.cluster_factories["Unit Test"] = UnitTestClusterFactory()


@pytest.fixture(autouse=True)
def _setup_clusters_file(tmp_path: pathlib.Path, monkeypatch: pytest.MonkeyPatch):
    clusters_file_path = tmp_path / "clusters.json"
    monkeypatch.setattr(cluster_credentials_manager, "get_clusters_file_path", lambda: clusters_file_path)


def test_current_and_use_commands():
    # create cluster-1 and check that current cluster is not set
    cluster_1_data = _cluster_1_data()

    _add_cluster(cluster_1_data)
    assert _get_current_cluster() == ""

    # set cluster-1 as current cluster using alias and check that current
    # cluster is set to cluster-1
    _use_cluster(cluster_1_data["alias"])
    assert _get_current_cluster().rstrip() == cluster_1_data["server"]

    # create cluster-2 and check that current cluster is still set to
    # cluster-1
    cluster_2_data = _cluster_2_data()

    _add_cluster(cluster_2_data)
    assert _get_current_cluster().rstrip() == cluster_1_data["server"]

    # set cluster-2 as current cluster using server URL and check that
    # current cluster is set to cluster-2
    _use_cluster(cluster_2_data["server"])
    assert _get_current_cluster().rstrip() == cluster_2_data["server"]

    # remove cluster-2 and check that current cluster is not set
    _rm_cluster(cluster_2_data["server"])
    assert _get_current_cluster().rstrip() == ""


def test_edit_command():
    # create cluster-1 and cluster-2
    cluster_1_data = _cluster_1_data()
    cluster_2_data = _cluster_2_data()

    _add_cluster(cluster_1_data)
    _add_cluster(cluster_2_data)

    # edit alias and password for cluster-1
    _edit_alias(cluster_1_data["server"], "cluster1-alias-changed")
    _edit_password(cluster_1_data["server"], "password")

    cluster = cluster_credentials_manager.get_cluster(cluster_1_data["server"])

    assert cluster is not None

    cluster_data = cluster.get_cluster_data()

    assert cluster_data["alias"] == "cluster1-alias-changed"
    assert cluster_data["password"] == "password"

    # set alias of cluster-2 to alias of cluster-1
    with pytest.raises(Exception, match="Alias already exists"):
        _edit_alias(
            cluster_2_data["server"],
            "cluster1-alias-changed",
        )


def test_rm_command():
    # create cluster-1
    cluster_1_data = _cluster_1_data()
    cluster_2_data = _cluster_2_data()

    _add_cluster(cluster_1_data)
    assert len(cluster_credentials_manager.get_clusters_file_contents_with_default()["clusters"]) == 1

    # remove cluster-1
    _rm_cluster(cluster_1_data["server"])
    assert len(cluster_credentials_manager.get_clusters_file_contents_with_default()["clusters"]) == 0

    # remove cluster-2
    server = cluster_2_data["server"]

    with pytest.raises(Exception, match=f"Cluster not found \\({server}\\)"):
        _rm_cluster(
            cluster_2_data["server"],
        )


def _add_cluster(cluster_data: UnitTestClusterData):
    cluster_credentials_manager.add_cluster(
        cluster_data["alias"],
        cluster_data["server"],
        "Unit Test",
        {},
    )


def _cluster_1_data() -> UnitTestClusterData:
    return {
        "alias": "cluster1-alias",
        "server": "cluster1.cloud.example.com:12345",
    }


def _cluster_2_data() -> UnitTestClusterData:
    return {
        "alias": "cluster2-alias",
        "server": "cluster2.cloud.example.com:12345",
    }


def _edit_alias(alias_or_server: str, alias: str):
    runner = click.testing.CliRunner()
    result = runner.invoke(
        cli,  # type: ignore
        ["cluster", "edit", "--alias", alias, alias_or_server],
    )

    if result.exception is not None:
        raise result.exception

    assert result.exit_code == 0


def _edit_password(alias_or_server: str, password: str):
    runner = click.testing.CliRunner()
    result = runner.invoke(
        cli,  # type: ignore
        ["cluster", "edit", "--password", password, alias_or_server],
    )

    assert result.exit_code == 0


def _get_current_cluster():
    runner = click.testing.CliRunner()
    result = runner.invoke(
        cli,  # type: ignore
        [
            "cluster",
            "current",
        ],
    )

    assert result.exit_code == 0

    return result.stdout


def _rm_cluster(alias_or_server: str):
    runner = click.testing.CliRunner()
    result = runner.invoke(
        cli,  # type: ignore
        ["cluster", "rm", alias_or_server],
    )

    if result.exception is not None:
        raise result.exception

    assert result.exit_code == 0


def _use_cluster(alias_or_server: str):
    runner = click.testing.CliRunner()
    result = runner.invoke(
        cli,  # type: ignore
        ["cluster", "use", alias_or_server],
    )

    assert result.exit_code == 0
