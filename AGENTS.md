# Repository Guidelines

## Project Structure

The workspace contains two empty Python files, `main.py` and `skillscorner.py`. The following conventions are starting points for the first implementation.

Use `main.py` to coordinate the analysis. Keep reusable data-loading and transformation functions in `skillscorner.py`. Put tests in a top-level `tests/` directory and small synthetic datasets in `tests/fixtures/` when needed.

## Local Development

Run these commands from the project root with Python 3. No build step or third-party dependencies are currently configured.

- `python3 main.py` runs the entry point. It currently exits without output.
- `python3 -m py_compile main.py skillscorner.py` checks both modules for syntax errors.
- `python3 -m unittest discover -s tests` runs the test suite once the `tests/` directory exists.

## Coding Style

Follow PEP 8 with four spaces per indentation level. Use `snake_case` for functions and variables, `PascalCase` for classes, and `UPPER_CASE` for constants. Include units in names where they matter, such as `distance_m`.

Keep file reads and analysis runs behind an `if __name__ == "__main__":` guard so tests can import functions without triggering the full workflow. No formatter or linter is configured.

## Testing Guidelines

Use Python’s built-in `unittest` for initial tests. Name files `test_*.py` and methods `test_*`. For each transformation, check a known input and expected output, then cover relevant edge cases such as missing values or duplicate rows. No coverage threshold is set.

## Commits and Pull Requests

This workspace has no Git history to establish a commit convention. Use short, imperative subjects such as `Validate required input columns`.

In pull requests, describe the change, link any related issue, and list the checks you ran. For analysis changes, identify the input sample and explain any differences in the results.
