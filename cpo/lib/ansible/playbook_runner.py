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

import logging
import os
import pathlib
import re as regex
import sys

from abc import ABC
from typing import Any, cast

import ansible_runner

from ansible_runner.runner import Runner

from cpo.config import configuration_manager
from cpo.lib.jmespath import get_jmespath_string, get_jmespath_value
from cpo.utils.error import CloudPakOperationsCLIException

logger = logging.getLogger(__name__)


class PlaybookRunner(ABC):
    """Base class to be inherited by all playbook runners"""

    def __init__(
        self,
        playbook_name: str,
        *,
        ansible_library_paths: list[pathlib.Path] = [],
        private_data_dir=configuration_manager.get_deps_directory_path() / "playbooks",
        variables: dict[str, Any] = {},
    ):
        self._ansible_library_paths = ansible_library_paths
        self._error_event_data = None
        self._fact_cache: dict[str, Any] = {}
        self._playbook_name = playbook_name
        self._private_data_dir = private_data_dir

        for name, value in variables.items():
            setattr(self, name, value)

    @property
    def error_event_data(self) -> Any:
        return self._error_event_data

    def run_playbook(self) -> dict[str, Any]:
        """Runs a playbook

        Returns
        -------
        dict[str, str]
            fact cache
        """

        runner = self._run_playbook()

        if runner.status == "failed":
            raise CloudPakOperationsCLIException("Ansible playbook failed")

        return self._fact_cache

    def _event_handler(self, event_data: Any):
        """Callback invoked by Ansible Runner in case Ansible Runner itself
        receives an event

        Parameters
        ----------
        event_data
            Ansible Runner event data
        """

        if "event" in event_data:
            if event_data["event"] in ("runner_on_failed", "runner_item_on_failed"):
                # For looped tasks, the failure is reported by 'runner_item_on_failed' events (one per failed item), not
                # by 'runner_on_failed'.
                if ("stdout" in event_data) and (event_data["stdout"] != ""):
                    log_as_error = self._raise_exception_if_runner_on_failed()

                    if self._error_event_data is None:
                        self._error_event_data = event_data
                    elif event_data["event"] == "runner_item_on_failed":
                        # only report the first failed item as an error to
                        # avoid flooding the console
                        log_as_error = False

                    if log_as_error:
                        logger.error(event_data["stdout"].removeprefix("\r\n"))
                    else:
                        logger.debug(event_data["stdout"].removeprefix("\r\n"))
            elif event_data["event"] == "runner_on_ok":
                self._runner_on_ok_event_handler(event_data)

                if ("stdout" in event_data) and (event_data["stdout"] != ""):
                    logger.info(event_data["stdout"].removeprefix("\r\n"))
            elif event_data["event"] == "runner_item_on_ok":
                self._runner_item_on_ok_event_handler(event_data)

                if ("stdout" in event_data) and (event_data["stdout"] != ""):
                    logger.info(event_data["stdout"].removeprefix("\r\n"))
            elif event_data["event"] == "playbook_on_task_start":
                if ("stdout" in event_data) and (event_data["stdout"] != ""):
                    logger.info(event_data["stdout"].removeprefix("\r\n"))
            else:
                if ("stdout" in event_data) and (event_data["stdout"] != ""):
                    logger.debug(event_data["stdout"].removeprefix("\r\n"))

    def _get_extra_vars(self) -> dict[str, Any]:
        """Returns extra vars/additional variables

        Returns
        -------
        dict
            dictionary of extra vars/additional variables
        """

        return cast(dict[str, Any], self.__dict__)

    def _get_playbook_name_from_class_name(self) -> str:
        """Returns the playbook name

        The playbook name is computed by removing the "Runner" suffix from the
        class name, converting the resulting string from camel case to snake
        case, and appending ".yml".

        Returns
        -------
        str
            playbook name
        """

        class_name_without_runner_suffix = self.__class__.__name__.removesuffix("Runner")
        # AAABbbbCccc → AAA_BbbbCccc
        class_name_using_snake_case = regex.sub("([0-9A-Z])([A-Z][a-z]+)", r"\1_\2", class_name_without_runner_suffix)
        # AAA_BbbbCccc → AAA_Bbbb_Cccc
        class_name_using_snake_case = regex.sub("([0-9a-z])([A-Z])", r"\1_\2", class_name_using_snake_case)
        # AAA_Bbbb_Cccc → aaa_bbbb_cccc.yml
        playbook_name = f"{class_name_using_snake_case}.yaml".lower()

        return playbook_name

    def _raise_exception_if_runner_on_failed(self) -> bool:
        return True

    def _run_playbook(self) -> Runner:
        """Runs the playbook with the name passed in the constructor

        Returns
        -------
        Runner
            object returned by Ansible Runner for post-processing purposes"""

        base_library_path = configuration_manager.get_root_package_path() / "lib" / "ansible" / "modules"
        ansible_library = ":".join(str(p) for p in [base_library_path] + self._ansible_library_paths)

        # Ansible Runner locates ansible-playbook using PATH. If the CLI is installed as an isolated tool (e.g., using
        # uv or pipx), the directory containing ansible-playbook is not on PATH, therefore prepend the directory
        # containing the running Python interpreter.
        python_bin_directory_path = str(pathlib.Path(sys.executable).parent)
        path = os.pathsep.join([python_bin_directory_path, os.environ.get("PATH", "")])

        runner = ansible_runner.run(
            artifact_dir=configuration_manager.get_cli_data_directory_path() / "artifacts",
            envvars={
                "ANSIBLE_INVENTORY_UNPARSED_WARNING": False,
                "ANSIBLE_LIBRARY": ansible_library,
                "ANSIBLE_LOCALHOST_WARNING": False,
                "PATH": path,
            },
            extravars=self._sanitize_extra_vars(self._get_extra_vars()),
            event_handler=self._event_handler,
            playbook=self._playbook_name,
            private_data_dir=self._private_data_dir,
            quiet=True,
            suppress_env_files=True,
        )

        assert isinstance(runner, Runner)

        return runner

    def _runner_on_ok_event_handler(self, event_data: Any):
        """Handles Ansible runner events of type 'runner_on_ok'

        If a non-looped 'set_fact' task was executed, store the set facts in a
        fact cache.

        For looped 'set_fact' tasks, the summary 'runner_on_ok' event carries
        each iteration's own incremental value in res['results'] and is ignored
        here. The per-iteration facts are handled by
        _runner_item_on_ok_event_handler() instead.

        Note that runner.get_fact_cache() is deprecated:
        https://github.com/ansible/ansible-runner/issues/1441
        """

        if get_jmespath_string("event_data.task_action", event_data) == "set_fact":
            res = get_jmespath_value("event_data.res", event_data)

            if "ansible_facts" in res:
                for key, value in res["ansible_facts"].items():
                    self._fact_cache[key] = value

    def _runner_item_on_ok_event_handler(self, event_data: Any):
        """Handles Ansible runner events of type 'runner_item_on_ok'

        These events are fired once per loop iteration for a looped 'set_fact'
        task. Each event carries the fact value as it stands after that
        iteration directly in res['ansible_facts'], making them the
        authoritative source of truth for accumulated facts.
        """

        if get_jmespath_string("event_data.task_action", event_data) == "set_fact":
            res = get_jmespath_value("event_data.res", event_data)

            if "ansible_facts" in res:
                for key, value in res["ansible_facts"].items():
                    self._fact_cache[key] = value

    def _sanitize_extra_vars(self, extravars: dict[str, Any]) -> dict:
        """Sanitizes the given dictionary by removing pairs whose key starts
        with an underscore or whose value is None

        Parameters
        ----------
        extravars
            dictionary to be sanitized

        Returns
        -------
        dict
            sanitized dictionary
        """

        sanitized_extravars = {
            key: value for key, value in extravars.items() if not key.startswith("_") and (value is not None)
        }

        return sanitized_extravars
