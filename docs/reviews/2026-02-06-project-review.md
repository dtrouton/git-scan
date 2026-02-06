# Git Scanner — Project Review

**Date:** 2026-02-06
**Reviewer:** Claude
**Version Reviewed:** 0.1.0

## Overview

Git Scanner is a Claude Code plugin that reverse-engineers requirements from git repository history and generates tests. The four-stage pipeline (extract → infer → cluster → generate) is well-architected with clean separation of concerns. Below are concrete findings grouped by priority.

---

## High Priority

### 1. Initial commit files_changed is always empty

**File:** `scripts/extract.py:86`

`extract_commits` only computes file changes when `commit.parents` is non-empty. The first commit in any repository has no parent, so `files_changed` is always `[]` for it. Every file introduced in the initial commit is invisible to the pipeline.

**Fix:** Diff against an empty tree for root commits:

```python
from dulwich.objects import Tree
if commit.parents:
    parent = repo[commit.parents[0]]
    parent_tree = parent.tree
else:
    parent_tree = Tree().id  # empty tree
changes = tree_changes(repo.object_store, parent_tree, commit.tree)
```

### 2. `--skip-merges` CLI flag is missing from argparse

**File:** `scripts/extract.py:122-128`

The `argparse` setup never adds `--skip-merges`, and the call on line 128 never passes it:

```python
commits = extract_commits(args.repo_path, include_diff=args.include_diff)
```

The parameter exists in `extract_commits()` but is unreachable from the command line.

### 3. Silent exception swallowing in `get_diff_content`

**File:** `scripts/extract.py:54`

A bare `except Exception` returns `""` with no logging. If Dulwich fails to produce a diff (binary files, encoding issues), the pipeline silently loses data.

**Fix:** Add logging:

```python
except Exception as e:
    import logging
    logging.warning(f"Failed to get diff for {change}: {e}")
    return ""
```

### 4. `test_filter_merge_commits` doesn't verify behavior

**File:** `scripts/test_extract.py:60-69`

The test calls `extract_commits` with `skip_merges=True` and only asserts the result is a list. It never checks that merge commits are actually excluded, so it passes trivially.

**Fix:** Compare counts or use a fixture with known merges:

```python
all_commits = extract_commits(str(repo_path))
non_merge = extract_commits(str(repo_path), skip_merges=True)
assert len(non_merge) <= len(all_commits)
```

---

## Medium Priority

### 5. `get_change_type` is a redundant passthrough

**File:** `scripts/extract.py:10-20`

Maps `"add"` → `"add"`, `"delete"` → `"delete"`, etc. Can be simplified:

```python
KNOWN_TYPES = {"add", "delete", "modify", "rename"}
def get_change_type(change) -> str:
    return change.type if change.type in KNOWN_TYPES else "unknown"
```

### 6. No commit limit / pagination for large repos

**File:** `scripts/extract.py:77`

`extract_commits` walks the entire commit history into memory. Large repositories will cause memory issues and produce JSON that exceeds AI agent context windows. Add a `--max-commits` flag.

### 7. Timestamps are raw Unix epochs

**File:** `scripts/extract.py:110`

`commit.commit_time` is stored as an integer, but agent prompts and output schemas show ISO 8601 strings. This inconsistency can confuse the inference agent.

### 8. `scan-repo.md` hardcodes virtualenv path

**File:** `commands/scan-repo.md:27`

`cd scripts && source .venv/bin/activate` assumes specific directory structure and pre-existing virtualenv. No error handling if venv is missing.

### 9. Missing `license` field in `plugin.json`

README states MIT but `plugin.json` doesn't declare it. Plugin registries typically look for this field.

---

## Low Priority / Enhancements

### 10. Tests use the repo itself as a non-deterministic fixture

All tests in `test_extract.py` use the git-scanner repo itself. Test assertions depend on the current state of the repo. Use `pytest tmp_path` to create isolated test repos with known commits.

### 11. Hardcoded output paths in agent prompts

`requirement-inferrer.md` hardcodes `data/requirements.json`. The scan-repo command should pass explicit file paths to agents to support different working directories.

### 12. No inter-stage schema validation

No validation occurs when one stage reads the previous stage's output. Malformed JSON or unexpected fields produce opaque errors. Add lightweight key-presence checks at stage boundaries.

### 13. `feature-clusterer` lacks Glob tool access

`feature-clusterer.md` only declares `Read` and `Write`. If it needs to inspect the target codebase to improve feature grouping, it cannot. Consider adding `Glob`.

### 14. `data/` directory not tracked in git

`scripts/.gitkeep` exists but `data/` (the actual output directory) relies on `mkdir -p data` in scan-repo. Either add a `.gitkeep` in `data/` or have `extract.py` create the directory when using `--output`.

### 15. Placeholder GitHub URL in README

`README.md` lines 29 and 145 contain `https://github.com/youruser/git-scanner.git`.

---

## Summary

| # | Issue | Severity | Location |
|---|-------|----------|----------|
| 1 | Initial commit files_changed always empty | High | `extract.py:86` |
| 2 | `--skip-merges` CLI flag missing | High | `extract.py:122-128` |
| 3 | Silent exception swallowing in diffs | High | `extract.py:54` |
| 4 | Merge filter test is a no-op | High | `test_extract.py:60` |
| 5 | Redundant `get_change_type` function | Medium | `extract.py:10-20` |
| 6 | No commit limit for large repos | Medium | `extract.py:77` |
| 7 | Timestamps are Unix epochs, not ISO 8601 | Medium | `extract.py:110` |
| 8 | Hardcoded venv path in command | Medium | `scan-repo.md:27` |
| 9 | Missing license in plugin.json | Medium | `plugin.json` |
| 10 | Non-deterministic test fixtures | Low | `test_extract.py` |
| 11 | Hardcoded output paths in agents | Low | `requirement-inferrer.md:49` |
| 12 | No inter-stage schema validation | Low | Architecture |
| 13 | Feature-clusterer missing Glob tool | Low | `feature-clusterer.md` |
| 14 | `data/` directory not tracked | Low | Project structure |
| 15 | Placeholder GitHub URL in README | Low | `README.md` |

## Verdict

Well-architected proof-of-concept with clean code and thorough documentation for its maturity level. The highest-value fixes are items 1-4 (functional bugs/gaps affecting correctness). Items 5-9 improve robustness. Items 10-15 are polish for maintainability.
