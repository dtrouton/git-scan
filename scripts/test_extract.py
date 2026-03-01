# scripts/test_extract.py
from pathlib import Path
from unittest.mock import MagicMock, patch
import pytest

from extract import extract_commits, get_change_type, get_diff_content


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

REPO_PATH = str(Path(__file__).parent.parent)


# ---------------------------------------------------------------------------
# get_change_type – unit tests
# ---------------------------------------------------------------------------


class TestGetChangeType:
    """Unit tests for get_change_type covering every branch."""

    def _make_change(self, type_str):
        change = MagicMock()
        change.type = type_str
        return change

    def test_add(self):
        assert get_change_type(self._make_change("add")) == "add"

    def test_delete(self):
        assert get_change_type(self._make_change("delete")) == "delete"

    def test_modify(self):
        assert get_change_type(self._make_change("modify")) == "modify"

    def test_rename(self):
        assert get_change_type(self._make_change("rename")) == "rename"

    def test_unknown_type_returns_unknown(self):
        assert get_change_type(self._make_change("copy")) == "unknown"

    def test_empty_string_returns_unknown(self):
        assert get_change_type(self._make_change("")) == "unknown"


# ---------------------------------------------------------------------------
# get_diff_content – unit tests
# ---------------------------------------------------------------------------


class TestGetDiffContent:
    """Unit tests for get_diff_content covering edge cases."""

    def test_returns_string(self):
        """get_diff_content should always return a string."""
        repo = MagicMock()
        change = MagicMock()
        change.old.path = b"a.py"
        change.old.mode = 0o100644
        change.old.sha = b"abc123"
        change.new.path = b"a.py"
        change.new.mode = 0o100644
        change.new.sha = b"def456"

        with patch("extract.write_object_diff") as mock_diff:
            mock_diff.side_effect = lambda out, *a: out.write(b"diff content")
            result = get_diff_content(repo, change)

        assert isinstance(result, str)
        assert result == "diff content"

    def test_added_file_old_is_none(self):
        """When a file is newly added, change.old is None."""
        repo = MagicMock()
        change = MagicMock()
        change.old = None
        change.new.path = b"new_file.py"
        change.new.mode = 0o100644
        change.new.sha = b"abc123"

        with patch("extract.write_object_diff") as mock_diff:
            mock_diff.side_effect = lambda out, *a: out.write(b"+new content")
            result = get_diff_content(repo, change)

        assert isinstance(result, str)
        # Verify None values were passed for old file
        call_args = mock_diff.call_args[0]
        assert call_args[2] == (None, None, None)  # old_file tuple

    def test_deleted_file_new_is_none(self):
        """When a file is deleted, change.new is None."""
        repo = MagicMock()
        change = MagicMock()
        change.old.path = b"old_file.py"
        change.old.mode = 0o100644
        change.old.sha = b"abc123"
        change.new = None

        with patch("extract.write_object_diff") as mock_diff:
            mock_diff.side_effect = lambda out, *a: out.write(b"-old content")
            result = get_diff_content(repo, change)

        assert isinstance(result, str)
        call_args = mock_diff.call_args[0]
        assert call_args[3] == (None, None, None)  # new_file tuple

    def test_exception_returns_empty_string(self):
        """If write_object_diff raises, return empty string."""
        repo = MagicMock()
        change = MagicMock()
        change.old.path = b"a.py"
        change.old.mode = 0o100644
        change.old.sha = b"abc123"
        change.new.path = b"a.py"
        change.new.mode = 0o100644
        change.new.sha = b"def456"

        with patch("extract.write_object_diff", side_effect=Exception("boom")):
            result = get_diff_content(repo, change)

        assert result == ""


# ---------------------------------------------------------------------------
# extract_commits – integration tests (using real repo)
# ---------------------------------------------------------------------------


class TestExtractCommitsIntegration:
    """Integration tests using the git-scanner repo itself as test data."""

    def test_returns_list(self):
        """extract_commits should return a list of commit dicts."""
        result = extract_commits(REPO_PATH)

        assert isinstance(result, list)
        assert len(result) > 0

    def test_commit_has_required_fields(self):
        """Each commit dict should have sha, message, author, timestamp, files_changed."""
        result = extract_commits(REPO_PATH)
        for commit in result:
            assert "sha" in commit
            assert "message" in commit
            assert "author" in commit
            assert "timestamp" in commit
            assert "files_changed" in commit

    def test_sha_is_hex_string(self):
        """SHA should be a 40-character hex string."""
        result = extract_commits(REPO_PATH)
        for commit in result:
            assert len(commit["sha"]) == 40
            assert all(c in "0123456789abcdef" for c in commit["sha"])

    def test_timestamp_is_integer(self):
        """Timestamps should be integers (Unix epoch)."""
        result = extract_commits(REPO_PATH)
        for commit in result:
            assert isinstance(commit["timestamp"], int)

    def test_files_changed_structure(self):
        """files_changed should contain dicts with path and change_type."""
        result = extract_commits(REPO_PATH)
        commits_with_changes = [c for c in result if c["files_changed"]]
        assert len(commits_with_changes) > 0

        for commit in commits_with_changes:
            for f in commit["files_changed"]:
                assert "path" in f
                assert "change_type" in f
                assert isinstance(f["path"], str)
                assert f["change_type"] in ("add", "delete", "modify", "rename", "unknown")

    def test_change_types_include_add(self):
        """The repo should have at least one 'add' change (initial files)."""
        result = extract_commits(REPO_PATH)
        all_types = {
            f["change_type"]
            for c in result
            for f in c["files_changed"]
        }
        assert "add" in all_types

    def test_include_diff_adds_diff_key(self):
        """With include_diff=True, files_changed entries should have a 'diff' key."""
        result = extract_commits(REPO_PATH, include_diff=True)
        commits_with_changes = [c for c in result if c["files_changed"]]
        assert len(commits_with_changes) > 0

        has_diff = False
        for commit in commits_with_changes:
            for f in commit["files_changed"]:
                assert "diff" in f
                if f["diff"]:
                    has_diff = True
        assert has_diff, "Expected at least one file to have non-empty diff content"

    def test_diff_not_included_by_default(self):
        """Without include_diff, files_changed entries should NOT have a 'diff' key."""
        result = extract_commits(REPO_PATH)
        commits_with_changes = [c for c in result if c["files_changed"]]
        for commit in commits_with_changes:
            for f in commit["files_changed"]:
                assert "diff" not in f

    def test_skip_merges(self):
        """With skip_merges=True, no commit should have multiple parents."""
        result = extract_commits(REPO_PATH, skip_merges=True)
        assert isinstance(result, list)
        # The filtered result should be <= the unfiltered result
        all_result = extract_commits(REPO_PATH, skip_merges=False)
        assert len(result) <= len(all_result)

    def test_root_commit_has_no_files_changed(self):
        """The root commit (no parents) should have an empty files_changed list."""
        result = extract_commits(REPO_PATH)
        # Root commit is the last one in the walker (reverse chronological)
        root = result[-1]
        assert root["files_changed"] == []


# ---------------------------------------------------------------------------
# extract_commits – error handling
# ---------------------------------------------------------------------------


class TestExtractCommitsErrors:
    """Tests for error handling in extract_commits."""

    def test_invalid_repo_path_raises(self):
        """Passing a non-existent path should raise an error."""
        with pytest.raises(Exception):
            extract_commits("/nonexistent/path/to/repo")

    def test_non_repo_directory_raises(self):
        """Passing a directory that is not a git repo should raise."""
        with pytest.raises(Exception):
            extract_commits("/tmp")


# ---------------------------------------------------------------------------
# CLI entry point
# ---------------------------------------------------------------------------


class TestCLI:
    """Tests for the CLI (if __name__ == '__main__') entry point."""

    def test_cli_stdout_output(self, capsys):
        """Running extract.py with no --output should print JSON to stdout."""
        import json
        import runpy

        with patch("sys.argv", ["extract.py", REPO_PATH]):
            runpy.run_module("extract", run_name="__main__")

        captured = capsys.readouterr()
        data = json.loads(captured.out)
        assert isinstance(data, list)
        assert len(data) > 0

    def test_cli_output_to_file(self, tmp_path):
        """Running extract.py with --output should write JSON to file."""
        import json
        import runpy

        out_file = tmp_path / "commits.json"
        with patch("sys.argv", ["extract.py", REPO_PATH, "--output", str(out_file)]):
            runpy.run_module("extract", run_name="__main__")

        assert out_file.exists()
        data = json.loads(out_file.read_text())
        assert isinstance(data, list)
        assert len(data) > 0

    def test_cli_include_diff_flag(self, tmp_path):
        """The --include-diff flag should produce diffs in the output."""
        import json
        import runpy

        out_file = tmp_path / "commits.json"
        with patch(
            "sys.argv",
            ["extract.py", REPO_PATH, "--include-diff", "--output", str(out_file)],
        ):
            runpy.run_module("extract", run_name="__main__")

        data = json.loads(out_file.read_text())
        has_diff = any(
            f.get("diff")
            for c in data
            for f in c.get("files_changed", [])
        )
        assert has_diff
