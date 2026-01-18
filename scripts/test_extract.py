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
