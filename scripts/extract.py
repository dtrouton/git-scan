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
            "sha": commit.id.decode("ascii"),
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
