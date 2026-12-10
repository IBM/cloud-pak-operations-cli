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

import pytest

import cpo.utils.network


@pytest.mark.parametrize(
    ("hostname", "expected"),
    [
        ("localhost", True),
        ("127.0.0.1", True),
        ("127.0.0.254", False),
    ],
)
def test_is_hostname_localhost(hostname: str, expected: bool):
    """Tests cpo.utils.network.is_hostname_localhost()"""

    assert cpo.utils.network.is_hostname_localhost(hostname) is expected


def test_parse_hostname_result():
    """Tests cpo.utils.network()"""

    hostname_result = "9.0.0.1 10.0.0.1"
    ipv4_addresses = cpo.utils.network.parse_hostname_result(hostname_result)

    assert len(ipv4_addresses) == 2
    assert str(ipv4_addresses[0]) == "9.0.0.1"
    assert str(ipv4_addresses[1]) == "10.0.0.1"
