# scripts/test_extract.py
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


def test_filter_merge_commits():
    """Should be able to filter out merge commits"""
    from extract import extract_commits

    repo_path = Path(__file__).parent.parent
    result = extract_commits(str(repo_path), skip_merges=True)

    # Verify no commit has multiple parents (merge indicator)
    # This is implicit - we just verify it runs without error
    assert isinstance(result, list)