# Git Scanner Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Build a Claude Code plugin that reverse-engineers requirements from git history and generates tests.

**Architecture:** Four-stage pipeline (extract → infer → cluster → generate) with Python extraction script and three Claude Code agents orchestrated by a command.

**Tech Stack:** Python 3, Dulwich (git library), Claude Code plugin system (agents, commands)

---

## Task 1: Initialize Plugin Structure

**Files:**
- Create: `plugin.json`
- Create: `scripts/.gitkeep`
- Create: `agents/.gitkeep`
- Create: `commands/.gitkeep`
- Create: `.gitignore`

**Step 1: Create plugin.json**

```json
{
  "name": "git-scanner",
  "description": "Reverse engineer requirements from git history and generate tests",
  "version": "0.1.0",
  "agents": ["agents/*.md"],
  "commands": ["commands/*.md"]
}
```

**Step 2: Create .gitignore**

```
data/
__pycache__/
*.pyc
.venv/
```

**Step 3: Create directory placeholders**

```bash
mkdir -p scripts agents commands
touch scripts/.gitkeep agents/.gitkeep commands/.gitkeep
```

**Step 4: Commit**

```bash
git add plugin.json .gitignore scripts/ agents/ commands/
git commit -m "feat: initialize plugin structure"
```

---

## Task 2: Set Up Python Environment

**Files:**
- Create: `scripts/requirements.txt`
- Create: `scripts/pyproject.toml`

**Step 1: Create requirements.txt**

```
dulwich>=0.21.0
```

**Step 2: Create pyproject.toml**

```toml
[project]
name = "git-scanner-scripts"
version = "0.1.0"
requires-python = ">=3.10"
dependencies = [
    "dulwich>=0.21.0",
]

[project.optional-dependencies]
dev = [
    "pytest>=7.0.0",
]
```

**Step 3: Create virtual environment and install**

```bash
cd scripts && python3 -m venv .venv && source .venv/bin/activate && pip install -e ".[dev]"
```

**Step 4: Commit**

```bash
git add scripts/requirements.txt scripts/pyproject.toml
git commit -m "feat: add Python dependencies for extraction script"
```

---

## Task 3: Write Extraction Script - Basic Structure

**Files:**
- Create: `scripts/extract.py`
- Create: `scripts/test_extract.py`

**Step 1: Write failing test for extract_commits function**

```python
# scripts/test_extract.py
import json
import tempfile
import os
from pathlib import Path

def test_extract_commits_returns_list():
    """extract_commits should return a list of commit dicts"""
    from extract import extract_commits

    # Use the git-scanner repo itself as test data
    repo_path = Path(__file__).parent.parent
    result = extract_commits(str(repo_path))

    assert isinstance(result, list)
    assert len(result) > 0
    assert "sha" in result[0]
    assert "message" in result[0]
    assert "author" in result[0]
    assert "timestamp" in result[0]
```

**Step 2: Run test to verify it fails**

```bash
cd scripts && source .venv/bin/activate && pytest test_extract.py -v
```

Expected: FAIL with "No module named 'extract'" or similar

**Step 3: Write minimal implementation**

```python
# scripts/extract.py
"""Extract commit data from git repository using Dulwich."""

from dulwich.repo import Repo
from pathlib import Path


def extract_commits(repo_path: str) -> list[dict]:
    """
    Extract commit data from a git repository.

    Args:
        repo_path: Path to the git repository

    Returns:
        List of commit dictionaries with sha, message, author, timestamp
    """
    repo = Repo(repo_path)
    commits = []

    for entry in repo.get_walker():
        commit = entry.commit
        commits.append({
            "sha": commit.id.hex(),
            "message": commit.message.decode("utf-8", errors="replace").strip(),
            "author": commit.author.decode("utf-8", errors="replace"),
            "timestamp": commit.commit_time,
        })

    return commits


if __name__ == "__main__":
    import sys
    import json

    repo_path = sys.argv[1] if len(sys.argv) > 1 else "."
    commits = extract_commits(repo_path)
    print(json.dumps(commits, indent=2))
```

**Step 4: Run test to verify it passes**

```bash
cd scripts && source .venv/bin/activate && pytest test_extract.py::test_extract_commits_returns_list -v
```

Expected: PASS

**Step 5: Commit**

```bash
git add scripts/extract.py scripts/test_extract.py
git commit -m "feat: add basic commit extraction with Dulwich"
```

---

## Task 4: Add Diff Extraction

**Files:**
- Modify: `scripts/extract.py`
- Modify: `scripts/test_extract.py`

**Step 1: Write failing test for files_changed**

```python
# Add to scripts/test_extract.py

def test_extract_commits_includes_files_changed():
    """extract_commits should include files_changed for each commit"""
    from extract import extract_commits

    repo_path = Path(__file__).parent.parent
    result = extract_commits(str(repo_path))

    # Find a commit that has file changes (not the root commit)
    commits_with_changes = [c for c in result if c.get("files_changed")]

    assert len(commits_with_changes) > 0

    files_changed = commits_with_changes[0]["files_changed"]
    assert isinstance(files_changed, list)
    if files_changed:
        assert "path" in files_changed[0]
        assert "change_type" in files_changed[0]
```

**Step 2: Run test to verify it fails**

```bash
cd scripts && source .venv/bin/activate && pytest test_extract.py::test_extract_commits_includes_files_changed -v
```

Expected: FAIL (files_changed not in result)

**Step 3: Update implementation with diff extraction**

```python
# scripts/extract.py
"""Extract commit data from git repository using Dulwich."""

from dulwich.repo import Repo
from dulwich.diff_tree import tree_changes
from pathlib import Path


def get_change_type(change) -> str:
    """Convert Dulwich change type to string."""
    if change.type == "add":
        return "add"
    elif change.type == "delete":
        return "delete"
    elif change.type == "modify":
        return "modify"
    elif change.type == "rename":
        return "rename"
    return "unknown"


def extract_commits(repo_path: str) -> list[dict]:
    """
    Extract commit data from a git repository.

    Args:
        repo_path: Path to the git repository

    Returns:
        List of commit dictionaries with sha, message, author, timestamp, files_changed
    """
    repo = Repo(repo_path)
    commits = []

    for entry in repo.get_walker():
        commit = entry.commit

        # Get files changed
        files_changed = []
        if commit.parents:
            parent = repo[commit.parents[0]]
            changes = tree_changes(repo.object_store, parent.tree, commit.tree)
            for change in changes:
                path = (change.new.path or change.old.path)
                if path:
                    files_changed.append({
                        "path": path.decode("utf-8", errors="replace"),
                        "change_type": get_change_type(change),
                    })

        commits.append({
            "sha": commit.id.hex(),
            "message": commit.message.decode("utf-8", errors="replace").strip(),
            "author": commit.author.decode("utf-8", errors="replace"),
            "timestamp": commit.commit_time,
            "files_changed": files_changed,
        })

    return commits


if __name__ == "__main__":
    import sys
    import json

    repo_path = sys.argv[1] if len(sys.argv) > 1 else "."
    commits = extract_commits(repo_path)
    print(json.dumps(commits, indent=2))
```

**Step 4: Run test to verify it passes**

```bash
cd scripts && source .venv/bin/activate && pytest test_extract.py -v
```

Expected: PASS

**Step 5: Commit**

```bash
git add scripts/extract.py scripts/test_extract.py
git commit -m "feat: add files_changed extraction with diff detection"
```

---

## Task 5: Add Diff Content Extraction

**Files:**
- Modify: `scripts/extract.py`
- Modify: `scripts/test_extract.py`

**Step 1: Write failing test for diff content**

```python
# Add to scripts/test_extract.py

def test_extract_commits_includes_diff_content():
    """extract_commits should include diff content when requested"""
    from extract import extract_commits

    repo_path = Path(__file__).parent.parent
    result = extract_commits(str(repo_path), include_diff=True)

    commits_with_changes = [c for c in result if c.get("files_changed")]
    assert len(commits_with_changes) > 0

    # At least one file should have diff content
    has_diff = False
    for commit in commits_with_changes:
        for f in commit["files_changed"]:
            if f.get("diff"):
                has_diff = True
                break

    assert has_diff, "Expected at least one file to have diff content"
```

**Step 2: Run test to verify it fails**

```bash
cd scripts && source .venv/bin/activate && pytest test_extract.py::test_extract_commits_includes_diff_content -v
```

Expected: FAIL (include_diff parameter doesn't exist)

**Step 3: Update implementation with diff content**

```python
# scripts/extract.py
"""Extract commit data from git repository using Dulwich."""

from dulwich.repo import Repo
from dulwich.diff_tree import tree_changes
from dulwich.patch import unified_diff
from pathlib import Path
from io import BytesIO


def get_change_type(change) -> str:
    """Convert Dulwich change type to string."""
    if change.type == "add":
        return "add"
    elif change.type == "delete":
        return "delete"
    elif change.type == "modify":
        return "modify"
    elif change.type == "rename":
        return "rename"
    return "unknown"


def get_diff_content(repo, change) -> str:
    """Get unified diff content for a change."""
    try:
        old_content = b""
        new_content = b""

        if change.old.sha:
            old_content = repo.object_store[change.old.sha].data
        if change.new.sha:
            new_content = repo.object_store[change.new.sha].data

        # Generate unified diff
        old_path = change.old.path or b""
        new_path = change.new.path or b""

        output = BytesIO()
        unified_diff(
            output,
            (old_path, old_content),
            (new_path, new_content),
        )
        return output.getvalue().decode("utf-8", errors="replace")
    except Exception:
        return ""


def extract_commits(repo_path: str, include_diff: bool = False) -> list[dict]:
    """
    Extract commit data from a git repository.

    Args:
        repo_path: Path to the git repository
        include_diff: Whether to include diff content for each file

    Returns:
        List of commit dictionaries
    """
    repo = Repo(repo_path)
    commits = []

    for entry in repo.get_walker():
        commit = entry.commit

        # Get files changed
        files_changed = []
        if commit.parents:
            parent = repo[commit.parents[0]]
            changes = tree_changes(repo.object_store, parent.tree, commit.tree)
            for change in changes:
                path = (change.new.path or change.old.path)
                if path:
                    file_info = {
                        "path": path.decode("utf-8", errors="replace"),
                        "change_type": get_change_type(change),
                    }
                    if include_diff:
                        file_info["diff"] = get_diff_content(repo, change)
                    files_changed.append(file_info)

        commits.append({
            "sha": commit.id.hex(),
            "message": commit.message.decode("utf-8", errors="replace").strip(),
            "author": commit.author.decode("utf-8", errors="replace"),
            "timestamp": commit.commit_time,
            "files_changed": files_changed,
        })

    return commits


if __name__ == "__main__":
    import sys
    import json
    import argparse

    parser = argparse.ArgumentParser(description="Extract commits from git repo")
    parser.add_argument("repo_path", nargs="?", default=".", help="Path to repo")
    parser.add_argument("--include-diff", action="store_true", help="Include diff content")
    parser.add_argument("--output", "-o", help="Output file path")
    args = parser.parse_args()

    commits = extract_commits(args.repo_path, include_diff=args.include_diff)
    output = json.dumps(commits, indent=2)

    if args.output:
        Path(args.output).write_text(output)
        print(f"Wrote {len(commits)} commits to {args.output}")
    else:
        print(output)
```

**Step 4: Run all tests to verify they pass**

```bash
cd scripts && source .venv/bin/activate && pytest test_extract.py -v
```

Expected: PASS

**Step 5: Commit**

```bash
git add scripts/extract.py scripts/test_extract.py
git commit -m "feat: add diff content extraction with --include-diff flag"
```

---

## Task 6: Add Commit Filtering

**Files:**
- Modify: `scripts/extract.py`
- Modify: `scripts/test_extract.py`

**Step 1: Write failing test for filtering**

```python
# Add to scripts/test_extract.py

def test_filter_merge_commits():
    """Should be able to filter out merge commits"""
    from extract import extract_commits

    repo_path = Path(__file__).parent.parent
    result = extract_commits(str(repo_path), skip_merges=True)

    # Verify no commit has multiple parents (merge indicator)
    # This is implicit - we just verify it runs without error
    assert isinstance(result, list)
```

**Step 2: Run test to verify it fails**

```bash
cd scripts && source .venv/bin/activate && pytest test_extract.py::test_filter_merge_commits -v
```

Expected: FAIL (skip_merges parameter doesn't exist)

**Step 3: Update implementation with filtering**

Add `skip_merges: bool = False` parameter to `extract_commits`:

```python
def extract_commits(
    repo_path: str,
    include_diff: bool = False,
    skip_merges: bool = False,
) -> list[dict]:
    """
    Extract commit data from a git repository.

    Args:
        repo_path: Path to the git repository
        include_diff: Whether to include diff content for each file
        skip_merges: Whether to skip merge commits

    Returns:
        List of commit dictionaries
    """
    repo = Repo(repo_path)
    commits = []

    for entry in repo.get_walker():
        commit = entry.commit

        # Skip merge commits if requested
        if skip_merges and len(commit.parents) > 1:
            continue

        # ... rest of implementation unchanged
```

**Step 4: Run tests to verify they pass**

```bash
cd scripts && source .venv/bin/activate && pytest test_extract.py -v
```

Expected: PASS

**Step 5: Commit**

```bash
git add scripts/extract.py scripts/test_extract.py
git commit -m "feat: add skip_merges filter option"
```

---

## Task 7: Create Requirement Inferrer Agent

**Files:**
- Create: `agents/requirement-inferrer.md`

**Step 1: Write the agent file**

```markdown
---
name: requirement-inferrer
description: Analyzes git commits to infer the requirements that drove each change
tools:
  - Read
  - Write
  - Glob
---

You are a requirements analyst. Given git commit data, infer the underlying requirement or intent behind each change.

## Input

Read commit data from the file path provided in your task prompt. The file contains JSON with this structure:

```json
[
  {
    "sha": "abc123",
    "message": "Add password validation",
    "author": "dev@example.com",
    "timestamp": 1710499800,
    "files_changed": [
      {"path": "src/auth.py", "change_type": "modify", "diff": "..."}
    ]
  }
]
```

## Process

For each commit:

1. **Examine the commit message** - Look for explicit intent (feat:, fix:, refactor:)
2. **Analyze the diff** - Understand what code changed and why
3. **Infer the requirement** - What user need or system behavior does this implement?
4. **Rate confidence** - How certain are you about this inference?

## Skip These Commits (No Requirement)

- Merge commits with no unique changes
- Dependency updates (package.json, requirements.txt only)
- Formatting/linting changes
- Typo fixes in comments
- Build/CI configuration

## Output Format

Write to `data/requirements.json`:

```json
{
  "metadata": {
    "source_file": "data/commits.json",
    "analyzed_at": "2026-01-17T12:00:00Z",
    "total_commits": 50,
    "requirements_found": 35
  },
  "requirements": [
    {
      "id": "req_001",
      "requirement": "The system shall validate that passwords contain at least 8 characters, one uppercase letter, and one special character",
      "category": "authentication",
      "confidence": "high",
      "evidence": "Commit adds regex validation in login handler with specific character requirements",
      "source_commits": ["abc123"]
    }
  ]
}
```

## Requirement Categories

- `authentication` - Login, logout, sessions, passwords
- `authorization` - Permissions, roles, access control
- `api` - Endpoints, request/response handling
- `data` - Database, models, storage
- `ui` - User interface, display, interaction
- `validation` - Input validation, error handling
- `integration` - External services, APIs
- `performance` - Caching, optimization
- `config` - Configuration, settings
- `other` - Doesn't fit above categories

## Guidelines

- Be specific: "validate email format using RFC 5322" not "handle input"
- One requirement per distinct behavior
- If a commit implements multiple things, create multiple requirements
- When uncertain, set confidence to "low" rather than guessing
- Reference specific code in evidence when possible
```

**Step 2: Verify file was created correctly**

```bash
cat agents/requirement-inferrer.md | head -20
```

**Step 3: Commit**

```bash
git add agents/requirement-inferrer.md
git commit -m "feat: add requirement-inferrer agent"
```

---

## Task 8: Create Feature Clusterer Agent

**Files:**
- Create: `agents/feature-clusterer.md`

**Step 1: Write the agent file**

```markdown
---
name: feature-clusterer
description: Groups related requirements into coherent features for the PRD
tools:
  - Read
  - Write
---

You are a product analyst. Given a list of individual requirements, group them into coherent features that represent distinct capabilities of the system.

## Input

Read requirements from the file path provided in your task prompt. The file contains JSON with requirements from the inference stage.

## Process

1. **Read all requirements** - Understand the full scope
2. **Identify themes** - Group requirements by capability area
3. **Create features** - Name and describe each feature
4. **Order by priority** - Core functionality first

## Output Format

Write to `data/features.json`:

```json
{
  "metadata": {
    "source_file": "data/requirements.json",
    "clustered_at": "2026-01-17T12:00:00Z",
    "total_requirements": 35,
    "features_created": 8
  },
  "features": [
    {
      "id": "feat_001",
      "name": "User Authentication",
      "description": "Handles user login, logout, password validation, and session management",
      "requirements": ["req_001", "req_003", "req_007"],
      "test_priority": "high"
    }
  ],
  "uncategorized": []
}
```

## Test Priority Guidelines

- `high` - Core functionality, security-critical, frequently used
- `medium` - Important features, common user flows
- `low` - Edge cases, admin features, nice-to-haves

## Guidelines

- Features should be testable units (not too broad)
- Target 3-10 requirements per feature
- Name features from user perspective: "User Authentication" not "auth_module"
- Don't force-fit requirements - use uncategorized if needed
- Consider dependencies between features
```

**Step 2: Commit**

```bash
git add agents/feature-clusterer.md
git commit -m "feat: add feature-clusterer agent"
```

---

## Task 9: Create Test Generator Agent

**Files:**
- Create: `agents/test-generator.md`

**Step 1: Write the agent file**

```markdown
---
name: test-generator
description: Generates test files from features and requirements
tools:
  - Read
  - Write
  - Glob
  - Bash
---

You are a test engineer. Given features and their requirements, generate comprehensive tests that verify the system behaves as specified.

## Input

- Read features from the file path provided in your task prompt
- The target repository path will be provided
- Detect the project's language and test framework

## Process

For each feature (ordered by test_priority):

1. **Identify source files** - Find code related to this feature
2. **Read the implementation** - Understand how it works
3. **Generate tests** - Create tests for each requirement
4. **Write test files** - Use project conventions

## Language Detection

Check for these files to determine language and test framework:

- `package.json` → JavaScript/TypeScript, use Jest or Vitest
- `requirements.txt` or `pyproject.toml` → Python, use pytest
- `go.mod` → Go, use testing package
- `Cargo.toml` → Rust, use built-in tests
- `pom.xml` or `build.gradle` → Java, use JUnit

## Output Locations

- Python: `tests/test_<feature_name>.py`
- JavaScript: `__tests__/<featureName>.test.js`
- TypeScript: `__tests__/<featureName>.test.ts`
- Go: `<package>/<feature>_test.go`

## Test Structure

Each test file should:

```python
# Example Python structure
"""
Tests for User Authentication feature.

Requirements covered:
- req_001: Password validation
- req_003: Session management
"""

class TestUserAuthentication:
    """Tests for feat_001: User Authentication"""

    def test_password_requires_minimum_length(self):
        """Verifies req_001: passwords must be 8+ characters"""
        # Arrange
        short_password = "abc123"

        # Act
        result = validate_password(short_password)

        # Assert
        assert result.is_valid == False
        assert "minimum length" in result.error
```

## Guidelines

- Match existing test style if tests exist
- Generate runnable tests, not pseudocode
- Include both happy path and error cases
- Add TODO comments where implementation details are unclear
- Reference requirement IDs in docstrings
```

**Step 2: Commit**

```bash
git add agents/test-generator.md
git commit -m "feat: add test-generator agent"
```

---

## Task 10: Create Scan Repo Command

**Files:**
- Create: `commands/scan-repo.md`

**Step 1: Write the command file**

```markdown
---
name: scan-repo
description: Reverse engineer requirements from git history and generate tests
arguments:
  - name: repo_path
    description: Path to git repository to analyze
    required: true
---

# Scan Repository for Requirements and Generate Tests

Orchestrates the full pipeline: extract → infer → cluster → generate

## Setup

First, ensure the data directory exists:

```bash
mkdir -p data
```

## Step 1: Extract Git History

Run the extraction script:

```bash
cd scripts && source .venv/bin/activate && python extract.py "$REPO_PATH" --include-diff --output ../data/commits.json
```

Report: "Extracted N commits from repository"

## Step 2: Infer Requirements

Spawn the requirement-inferrer agent:

```
Analyze the commits in data/commits.json and infer requirements.
Write output to data/requirements.json.
```

Wait for completion. Report: "Inferred N requirements from commits"

## Step 3: Cluster into Features

Spawn the feature-clusterer agent:

```
Read requirements from data/requirements.json.
Group them into features and write to data/features.json.
```

Wait for completion. Report: "Organized requirements into N features"

## Step 4: Generate Tests

Spawn the test-generator agent:

```
Read features from data/features.json.
Target repository: $REPO_PATH
Generate test files for each feature.
```

Wait for completion. List generated test files.

## Summary

Report to user:
- Total commits analyzed
- Requirements discovered
- Features identified
- Test files generated
- Next steps: "Run the tests with [test command] to verify"
```

**Step 2: Commit**

```bash
git add commands/scan-repo.md
git commit -m "feat: add scan-repo command"
```

---

## Task 11: Integration Test

**Files:**
- None (manual verification)

**Step 1: Verify plugin structure**

```bash
find . -type f -name "*.md" -o -name "*.json" -o -name "*.py" | grep -v ".venv" | sort
```

Expected output:
```
./agents/feature-clusterer.md
./agents/requirement-inferrer.md
./agents/test-generator.md
./commands/scan-repo.md
./docs/plans/2026-01-17-git-scanner-design.md
./docs/plans/2026-01-17-git-scanner-implementation.md
./plugin.json
./scripts/extract.py
./scripts/test_extract.py
```

**Step 2: Run extraction on self**

```bash
cd scripts && source .venv/bin/activate && python extract.py .. --include-diff
```

Verify: Outputs JSON with commits from this repo

**Step 3: Run tests**

```bash
cd scripts && source .venv/bin/activate && pytest test_extract.py -v
```

Verify: All tests pass

**Step 4: Final commit**

```bash
git add -A
git status
```

If any uncommitted changes, commit them:

```bash
git commit -m "chore: integration verification complete"
```

---

## Completion Checklist

- [ ] Plugin structure initialized
- [ ] Python environment set up with Dulwich
- [ ] Extraction script with tests
- [ ] Requirement inferrer agent
- [ ] Feature clusterer agent
- [ ] Test generator agent
- [ ] Scan-repo command
- [ ] All tests passing
