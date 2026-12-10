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

import cpo.lib.ibmcloud.oc.cluster
import cpo.utils.process

from cpo.config.cluster_credentials_manager import cluster_credentials_manager
from cpo.cpo import cli
from cpo.lib.cluster.cluster import AbstractCluster
from cpo.lib.ibmcloud.ibm_cloud_api_manager import IBMCloudAPIManager
from cpo.utils.process import ProcessResult


class ClusterData(TypedDict):
    alias: str
    cluster_name: str
    server: str


def test_add_cluster_command(tmp_path: pathlib.Path, monkeypatch: pytest.MonkeyPatch):
    clusters_file_path = tmp_path / "clusters.json"

    monkeypatch.setattr(cluster_credentials_manager, "get_clusters_file_path", lambda: clusters_file_path)

    # create cluster-1 and check that the number of clusters is 1
    _add_cluster_1(monkeypatch)
    # create cluster-2 and check that the number of clusters is 2
    _add_cluster_2(monkeypatch)

    # create cluster-1 and check that the exit code of the command is 1 as
    # the server already exists
    with pytest.raises(Exception, match="Server already exists"):
        _add_cluster_1(monkeypatch)

    # create cluster-3 and check that the exit code of the command is 1 as
    # the alias already exists
    with pytest.raises(Exception, match="Alias already exists"):
        _add_cluster_3(monkeypatch)


def _add_cluster(cluster_data: ClusterData, num_expected_cluster: int, monkeypatch: pytest.MonkeyPatch):
    server = cluster_data["server"]

    monkeypatch.setattr(
        IBMCloudAPIManager,
        "execute_ibmcloud_command",
        lambda self, args, capture_output=False, check=True, print_captured_output=False: ProcessResult(
            command=[],
            stderr=[],
            stdout=[f'{{"serverURL": "{server}"}}'],
            return_code=0,
        ),
    )

    runner = click.testing.CliRunner()
    result = runner.invoke(
        cli,  # type: ignore
        [
            "ibmcloud",
            "oc",
            "cluster",
            "add",
            "--alias",
            cluster_data["alias"],
            "--cluster-name",
            cluster_data["cluster_name"],
        ],
    )

    if result.exception is not None:
        raise result.exception

    assert result.exit_code == 0
    assert (
        len(cluster_credentials_manager.get_clusters_file_contents_with_default()["clusters"]) == num_expected_cluster
    )

    cluster = cluster_credentials_manager.get_cluster(cluster_data["server"])

    assert cluster is not None
    _check_cluster(cluster, cluster_data)


def _add_cluster_1(monkeypatch: pytest.MonkeyPatch) -> ClusterData:
    cluster_1_data: ClusterData = {
        "alias": "cluster-1-alias",
        "cluster_name": "cluster-1",
        "server": "https://cluster-1.us-south.containers.cloud.ibm.com:12345",
    }

    _add_cluster(cluster_1_data, 1, monkeypatch)

    return cluster_1_data


def _add_cluster_2(monkeypatch: pytest.MonkeyPatch) -> ClusterData:
    cluster_2_data: ClusterData = {
        "alias": "",
        "cluster_name": "cluster-2",
        "server": "https://cluster-2.us-south.containers.cloud.ibm.com:12345",
    }

    _add_cluster(cluster_2_data, 2, monkeypatch)

    return cluster_2_data


def _add_cluster_3(monkeypatch: pytest.MonkeyPatch) -> ClusterData:
    cluster_3_data: ClusterData = {
        "alias": "cluster-1-alias",
        "cluster_name": "cluster-1",
        "server": "https://cluster-3.us-south.containers.cloud.ibm.com:12345",
    }

    _add_cluster(cluster_3_data, 1, monkeypatch)

    return cluster_3_data


def _check_cluster(cluster: AbstractCluster, cluster_data: ClusterData):
    cluster_name = cluster_data["cluster_name"]
    returned_cluster_data = cluster.get_cluster_data()

    assert returned_cluster_data["alias"] == cluster_data["alias"]
    assert returned_cluster_data["cluster_name"] == cluster_name
    assert returned_cluster_data["type"] == cpo.lib.ibmcloud.oc.cluster.CLUSTER_TYPE_ID
