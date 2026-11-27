# Python venv & Packaging Gotchas (for a Java/Maven brain)

## Gotcha 1: `ModuleNotFoundError: No module named 'common'`

```
$ python examples/01_first_programs/provider_tour.py
ModuleNotFoundError: No module named 'common'
```

**Why:** running `python path/to/script.py` puts only the *script's own folder*
(`examples/01_first_programs/`) and the venv's installed packages on the import
path. A sibling folder like `common/` at the project root is in neither.

**Fix (permanent):** install the project into its venv in editable mode, once:

```bash
cd my-project            # folder containing pyproject.toml
source .venv/bin/activate
pip install -e .
```

**Fix (current shell only):**

```bash
export PYTHONPATH=$PWD
```

## Gotcha 2: venvs can't be moved — `bad interpreter`

```
$ pip install -r requirements.txt
bash: .../new-path/.venv/bin/pip: /old-path/.venv/bin/python: bad interpreter: No such file or directory
```

**Why:** every script in `.venv/bin/` (`pip`, etc.) starts with a hardcoded
absolute path to the venv's Python (`#!/old-path/.venv/bin/python`), written at
creation time. Move/rename the project folder → every one of them breaks.
An old `pip install -e .` also still points at the old folder, so imports break too.

**Fix:** recreate the venv (only installed packages are lost; they reinstall):

```bash
deactivate
rm -rf .venv
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pip install -e .
```

> `python -m pip ...` dodges the broken `pip` script, but NOT the stale
> editable-install path. Recreating is the clean fix.

## What `pip install -e .` means

- `pip install` → normally copies a package into the venv.
- `.` → "the package is this folder" (the one with `pyproject.toml`).
- `-e` (editable) → don't copy; store a **pointer** to this folder. Edits to the
  source are live, no reinstall needed.

Analogy: a normal install photocopies the book into the library; `-e` leaves a
note saying "the book is on my desk". Catch: the note has the desk's address —
move the folder and the note is wrong (see Gotcha 2).

## Maven → Python cheat sheet

| Java / Maven | Python |
|---|---|
| `pom.xml` | `pyproject.toml` |
| `<dependency>` | `dependencies = [...]` in `pyproject.toml` |
| `.jar` | `.whl` (wheel) |
| `mvn package` | `python -m build` → `dist/*.whl` |
| `mvn install` → `~/.m2` | **No equivalent.** No shared local repo |
| `mvn deploy` → Artifactory | `twine upload` → private PyPI index |
| Maven Central | PyPI |
| Artifactory Maven repo | Artifactory / Nexus **PyPI** repo |
| `settings.xml` repositories | `pip install --index-url ...` / `pip.conf` |
| Multi-module reactor | `uv` workspaces |
| Project classpath | Project venv |

Key difference: Maven resolves jars from a **shared** `~/.m2` store. Python
**copies** packages into **each** venv; projects never share installs.
(`~/.cache/pip` is only a download cache — you can't publish to it.)

## Using project A inside project B

**1. Editable path install** — local dev, like an IDE module dependency (A's edits are live in B):

```bash
cd project-b && source .venv/bin/activate
pip install -e ../project-a
```

**2. Build a wheel, install the file** — like copying a jar by hand:

```bash
cd project-a && python -m build        # -> dist/project_a-0.1.0-py3-none-any.whl
cd ../project-b && pip install ../project-a/dist/project_a-0.1.0-py3-none-any.whl
```

**3. Straight from git** — no repo server needed:

```bash
pip install "project-a @ git+https://github.com/you/project-a@v0.1.0"
```

or in B's `pyproject.toml`:

```toml
dependencies = ["project-a @ git+https://github.com/you/project-a@v0.1.0"]
```

**4. Private package index** — the real `mvn deploy` + Artifactory flow, what CI uses:

```bash
# publish A
cd project-a && python -m build
twine upload --repository-url https://artifactory.example.com/api/pypi/pypi-local dist/*

# consume in B
pip install project-a --extra-index-url https://artifactory.example.com/api/pypi/pypi/simple
```

B's `pyproject.toml`: `dependencies = ["project-a>=0.1.0"]`

**Modern: `uv`** (closest thing to Maven) — declare a local path source, `uv sync` wires it:

```toml
[project]
dependencies = ["project-a"]

[tool.uv.sources]
project-a = { path = "../project-a", editable = true }
```

**Rule of thumb:** #1 or `uv` for local dev · #3 for small/personal projects · #4 for teams/CI.
