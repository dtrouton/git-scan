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
            "sha": commit.id.decode("ascii"),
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
