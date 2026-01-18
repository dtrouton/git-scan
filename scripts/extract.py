"""Extract commit data from git repository using Dulwich."""

from dulwich.repo import Repo
from dulwich.diff_tree import tree_changes
from dulwich.patch import write_object_diff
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
        # Build old_file tuple: (path, mode, sha) - handle None for added files
        if change.old is not None:
            old_path = change.old.path
            old_mode = change.old.mode
            old_sha = change.old.sha
        else:
            old_path = None
            old_mode = None
            old_sha = None

        # Build new_file tuple: (path, mode, sha) - handle None for deleted files
        if change.new is not None:
            new_path = change.new.path
            new_mode = change.new.mode
            new_sha = change.new.sha
        else:
            new_path = None
            new_mode = None
            new_sha = None

        output = BytesIO()
        write_object_diff(
            output,
            repo.object_store,
            (old_path, old_mode, old_sha),
            (new_path, new_mode, new_sha),
        )
        return output.getvalue().decode("utf-8", errors="replace")
    except Exception:
        return ""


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

        # Get files changed
        files_changed = []
        if commit.parents:
            parent = repo[commit.parents[0]]
            changes = tree_changes(repo.object_store, parent.tree, commit.tree)
            for change in changes:
                # Handle None for added/deleted files
                if change.new is not None:
                    path = change.new.path
                elif change.old is not None:
                    path = change.old.path
                else:
                    continue
                if path:
                    file_info = {
                        "path": path.decode("utf-8", errors="replace"),
                        "change_type": get_change_type(change),
                    }
                    if include_diff:
                        file_info["diff"] = get_diff_content(repo, change)
                    files_changed.append(file_info)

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
