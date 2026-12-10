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

import filecmp
import pathlib
import shutil

from datetime import datetime

import click.testing
import dulwich.repo

from dulwich import porcelain

from scripts.scripts import cli


def test_update_copyright_headers(tmp_path: pathlib.Path):
    """Tests that update-copyright-headers updates copyright headers as
    expected"""

    # create Git repository in temporary directory and commit test files
    repo = dulwich.repo.Repo.init(str(tmp_path))

    for element in sorted((pathlib.Path(__file__).parent / "dependencies").iterdir()):
        if element.name.endswith(".py_input"):
            shutil.copy(element, tmp_path / f"{element.stem}.py")

            porcelain.add(repo, [f"{element.stem}.py"])
        elif element.name.endswith(".py_expected"):
            with open(element) as input_file, open(tmp_path / element.name, "w") as output_file:
                for line in input_file:
                    output_file.write(line.replace("{current_year}", str(datetime.today().year)))

    porcelain.commit(
        repo,
        message=b" ",
        author=b"Test User <test@example.com>",
        committer=b"Test User <test@example.com>",
        env={},
    )

    # run "update-copyright-headers" command
    runner = click.testing.CliRunner()
    result = runner.invoke(
        cli,
        [
            "update-copyright-headers",
            str(tmp_path),
        ],
    )

    if result.exception is not None:
        raise result.exception

    assert result.exit_code == 0

    # compare contents of modified files with contents of expected files
    for element in sorted((pathlib.Path(__file__).parent / "dependencies").iterdir()):
        if element.name.endswith(".py_input"):
            file_1 = tmp_path / f"{element.stem}.py_expected"
            file_2 = tmp_path / f"{element.stem}.py"

            assert filecmp.cmp(file_1, file_2, shallow=False), f"{file_1} and {file_2} are not equal"
