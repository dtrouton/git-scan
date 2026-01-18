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
