---
nav_order: 10
---

# Development Guide

## Setting up the development environment

- Install [uv](https://docs.astral.sh/uv/getting-started/installation/).

- Clone the IBM Cloud Pak Operations CLI GitHub repository:

  ```shell
  git clone https://github.com/IBM/cloud-pak-operations-cli
  ```

- Execute the following commands to create a virtual environment (`.venv`) within the directory the GitHub repository was cloned into and to install the IBM Cloud Pak Operations CLI in editable mode together with the development tools (`basedpyright`, `dulwich`, `pytest`, and `ruff`):

  ```shell
  cd cloud-pak-operations-cli
  uv sync
  ```

- Use `uv run` to execute commands within the virtual environment without activating it:

  ```shell
  uv run cpo --help
  ```

### Locked dependencies

The `uv.lock` file pins the exact versions of all dependencies, including transitive ones. It is used by the CI/CD pipeline and for building the Docker image. It is not used when installing the IBM Cloud Pak Operations CLI via `pip`, which only considers the version ranges specified in `pyproject.toml`.

Execute one of the following commands to update the lock file and commit the result:

```shell
uv lock --upgrade
uv lock --upgrade-package $PACKAGE
```

The first command updates all dependencies, whereas the second command only updates a single dependency.

### Developing the IBM Cloud Pak Operations CLI together with plug-ins

`uv sync` removes all packages from the virtual environment that are not part of the project's lock file. If you want to develop the IBM Cloud Pak Operations CLI together with one or more plug-ins in a single virtual environment, do not execute `uv sync` within the repository of the IBM Cloud Pak Operations CLI. Instead, create a separate project that lists the IBM Cloud Pak Operations CLI and the plug-ins as editable dependencies, and execute `uv sync` only there.

- Create the file `pyproject.toml` in a new directory (e.g., `cloud-pak-operations-cli-dev`) next to the repositories:

  ```toml
  [project]
  dependencies = [
      "cloud-pak-operations-cli",
      "$PLUGIN_PACKAGE_NAME",
  ]
  name = "cloud-pak-operations-cli-dev"
  requires-python = ">=3.12,<3.13"
  version = "0"

  [dependency-groups]
  dev = [
      "basedpyright<1.31.0",
      "dulwich",
      "pytest",
      "ruff",
  ]

  [tool.uv]
  package = false

  [tool.uv.sources]
  cloud-pak-operations-cli = { path = "../cloud-pak-operations-cli", editable = true }
  $PLUGIN_PACKAGE_NAME = { path = "../$PLUGIN_REPOSITORY_NAME", editable = true }
  ```

- Create the virtual environment and install all packages:

  ```shell
  cd cloud-pak-operations-cli-dev
  uv sync
  ```

- To allow IDEs to detect the virtual environment, create a `.venv` symbolic link in the repository of the IBM Cloud Pak Operations CLI and in the repository of each plug-in (Linux/macOS):

  ```shell
  ln -s ../cloud-pak-operations-cli-dev/.venv .venv
  ```

## Extending the IBM Cloud Pak Operations CLI

The IBM Cloud Pak Operations CLI is based on the [Click package](https://palletsprojects.com/p/click/).

### Registering a new Click command

To register a new Click command, add the Python module containing the command to the `commands` directory or one of its subdirectories.

### Registering a new Click group

To register a new Click group (e.g., `click-group-name`), add a Python package (i.e., a directory containing a file named `__init__.py`) to the `commands` directory or one of its subdirectories (e.g., `click_group_name`). For each Python package below the `commands` directory, a new Click group (i.e., an instance of [LazyLoadingMultiCommand](https://github.com/IBM/cloud-pak-operations-cli/blob/master/cpo/lib/click/lazy_loading_multi_command.py)) is implictly created.

## Writing an IBM Cloud Pak Operations CLI plug-in

The IBM Cloud Pak Operations CLI is extensible via plug-ins, which are regular distribution packages managed by `pip`.

To add Click commands or command groups to a built-in command group, CLI plug-ins (i.e., distribution packages) must export packages by specifying one or more entry points within the `cloud_pak_operations_cli_plugins` group in their configuration file.

To specify the built-in command group, the `__doc__` attribute of the `__init__.py` module of an entry point package must be set to the path of the built-in command group in the command hierarchy. Nested built-in command groups must be separated by slashes. If the `__doc__` attribute is not set, Click commands or command groups are added to the root command group.

### Examples

1. Package structure

```
package_1
| __init__.py (__doc__ = "")
| … (modules and subpackages)

package_2
| __init__.py (__doc__ = "adm/config")
| … (modules and subpackages)
```

2. setup.cfg:

```
[options.entry_points]
cloud_pak_operations_cli_plugins =
    entry_point_1 = package_1
    entry_point_2 = package_2
```

## Running unit tests

Unit tests are based on [pytest](https://docs.pytest.org/) and contained in the `tests/test` directory. Execute the following command to execute all unit tests within your virtual environment:

```shell
uv run pytest tests/test
```

## Profiling using FunctionTrace (Linux/macOS)

Use [FunctionTrace](https://functiontrace.com/) to profile an IBM Cloud Pak Operations CLI command as follows:

- [Install Rust and Cargo](https://doc.rust-lang.org/cargo/getting-started/installation.html#install-rust-and-cargo)

- Install the FunctionTrace server:

  ```shell
  cargo install functiontrace-server
  ```

- Install the Python client in your virtual environment (the package is removed again by the next execution of `uv sync`):

  ```shell
  uv pip install functiontrace
  ```

- Execute the following command to profile an IBM Cloud Pak Operations CLI command:

  ```shell
  uv run python -m functiontrace .venv/bin/cpo $COMMAND
  ```

- After having executed the CLI command, the FunctionTrace server prints the location of the profiling data file:

  ```shell
  [FunctionTrace] Wrote profile data to …
  ```

- Use [Firefox Profiler](https://profiler.firefox.com/) to analyze the profiling data file.

## Correcting copyright headers

Execute the following command to automatically correct copyright headers of source code files (the required `dulwich` package is part of the development tools installed by `uv sync`):

```shell
uv run python -m scripts.scripts update-copyright-headers $REPO_PATH
```

## Testing the release of a new version using semantic versioning

- Create a new branch, commit the code leading to a new release, and tag the commit with a semantic version:

  ```shell
  git tag v$MAJOR.$MINOR.$PATCH
  ```

- Push the branch and the tag:

  ```shell
  git push --atomic origin $BRANCH_NAME v$MAJOR.$MINOR.$PATCH
  ```

- Delete the tag:

  ```shell
  git tag --delete v$MAJOR.$MINOR.$PATCH
  ```

- Delete the remote tag:

  ```shell
  git push --delete origin v$MAJOR.$MINOR.$PATCH
  ```

After having pushed the branch and the tag, the following actions are performed:

- Linting and all unit tests are executed. If one of them fails, the following actions are skipped.
- The locked dependencies are exported from `uv.lock`. The export fails if `uv.lock` is out of date, i.e., after changing the dependencies in `pyproject.toml`, execute `uv lock` and commit `uv.lock` before tagging.
- A Python distribution is built using the tagged version as the package version.
- The Python distribution is published to [TestPyPI](https://test.pypi.org/).

To install a specific IBM Cloud Pak Operations CLI version from TestPyPI, execute the following command:

```shell
uv tool install --default-index https://test.pypi.org/simple/ --index https://pypi.org/simple/ cloud-pak-operations-cli==$VERSION
```

If you are satisfied with the result and would like to publish the Python distribution to [PyPI](https://pypi.org/), continue as follows:

- Create a pull request based on the created branch
- Merge the reviewed pull request

## Releasing a new version using semantic versioning

- On the master branch, tag the latest commit with a semantic version:

  ```shell
  git tag v$MAJOR.$MINOR.$PATCH
  ```

- Push the tag:

  ```shell
  git push origin v$MAJOR.$MINOR.$PATCH
  ```

After having pushed the tag, the following actions are performed:

- Linting and all unit tests are executed. If one of them fails, the following actions are skipped.
- The locked dependencies are exported from `uv.lock`. The export fails if `uv.lock` is out of date, i.e., after changing the dependencies in `pyproject.toml`, execute `uv lock` and commit `uv.lock` before tagging.
- A Python distribution is built using the tagged version as the package version.
- The Python distribution is published to [PyPI](https://pypi.org/).
- A Docker image containing the installed Python distribution is built and pushed to Quay. The dependencies of the Docker image are the exact versions (including hashes) specified in `uv.lock`, whereas the Python distribution published to PyPI only specifies version ranges.
- A GitHub release draft is created, which must be manually published.

## References

- [Coding Guidelines](coding_guidelines.md)
