# Git Scanner

A Claude Code plugin that reverse-engineers requirements from git history and generates tests for codebases with no documentation.

## What It Does

Git Scanner analyzes your repository's commit history to:

1. **Extract** - Reads commits, diffs, and messages using Dulwich (pure Python git)
2. **Infer** - Uses AI to derive requirements from each change ("The system shall...")
3. **Cluster** - Groups related requirements into testable features
4. **Generate** - Creates test files based on the inferred requirements

The output is essentially a reverse-engineered PRD (Product Requirements Document) plus generated tests.

## Installation

### Prerequisites

- [Claude Code CLI](https://docs.anthropic.com/claude-code) installed
- Python 3.10+

### Setup

1. Clone this repository:
   ```bash
   git clone https://github.com/youruser/git-scanner.git
   cd git-scanner
   ```

2. Install Python dependencies:
   ```bash
   cd scripts
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -e ".[dev]"
   cd ..
   ```

3. Register the plugin with Claude Code:
   ```bash
   claude plugins add /path/to/git-scanner
   ```

   Or add to your Claude Code settings manually:
   ```json
   {
     "plugins": ["/path/to/git-scanner"]
   }
   ```

## Usage

### Quick Start

```bash
# In Claude Code, run:
/scan-repo /path/to/target/repo
```

This runs the full pipeline and outputs:
- `data/commits.json` - Extracted commit data
- `data/requirements.json` - Inferred requirements (the PRD)
- `data/features.json` - Clustered features
- Test files in the target repository

### Manual Pipeline

You can also run stages individually:

**1. Extract commits:**
```bash
cd scripts
source .venv/bin/activate
python extract.py /path/to/repo --include-diff --output ../data/commits.json
```

**2. Infer requirements:**
Ask Claude Code to analyze commits.json and write requirements.json

**3. Cluster features:**
Ask Claude Code to group requirements into features.json

**4. Generate tests:**
Ask Claude Code to generate tests based on features.json

### Python Script Options

```bash
python extract.py [repo_path] [options]

Options:
  --include-diff    Include diff content for each file change
  --output, -o      Output file path (default: stdout)
  --skip-merges     Skip merge commits
```

## Output Format

### requirements.json (Reverse-Engineered PRD)

```json
{
  "metadata": {
    "source_file": "data/commits.json",
    "total_commits": 50,
    "requirements_found": 35
  },
  "requirements": [
    {
      "id": "req_001",
      "requirement": "The system shall validate passwords contain 8+ characters",
      "category": "authentication",
      "confidence": "high",
      "evidence": "Commit adds regex validation in login handler",
      "source_commits": ["abc123"]
    }
  ]
}
```

### features.json

```json
{
  "features": [
    {
      "id": "feat_001",
      "name": "User Authentication",
      "description": "Handles login, logout, and session management",
      "requirements": ["req_001", "req_003", "req_007"],
      "test_priority": "high"
    }
  ]
}
```

## Sharing This Plugin

### Option 1: Git Repository

Push to GitHub/GitLab and share the URL:

```bash
git remote add origin https://github.com/youruser/git-scanner.git
git push -u origin master
```

Others can install with:
```bash
git clone https://github.com/youruser/git-scanner.git
claude plugins add /path/to/git-scanner
```

### Option 2: NPM Package (Coming Soon)

Claude Code plugins can be distributed via npm. Package structure would need:
- `package.json` with plugin metadata
- Published to npm registry

### Option 3: Direct Copy

Copy the entire `git-scanner/` directory. Required files:
```
git-scanner/
├── plugin.json           # Required - plugin manifest
├── agents/               # Required - agent definitions
├── commands/             # Required - user commands
└── scripts/              # Required - Python extraction
```

## Project Structure

```
git-scanner/
├── plugin.json                 # Plugin manifest
├── README.md                   # This file
├── scripts/
│   ├── extract.py              # Dulwich-based git extraction
│   ├── test_extract.py         # Tests for extraction
│   ├── pyproject.toml          # Python dependencies
│   └── .venv/                  # Virtual environment (gitignored)
├── agents/
│   ├── requirement-inferrer.md # Commits → requirements
│   ├── feature-clusterer.md    # Requirements → features
│   └── test-generator.md       # Features → tests
├── commands/
│   └── scan-repo.md            # /scan-repo command
├── data/                       # Output directory (gitignored)
└── docs/
    └── plans/                  # Design documentation
```

## How It Works

### Extraction (Dulwich)

Uses [Dulwich](https://www.dulwich.io/), a pure Python git implementation, to read the `.git` directory directly. No git CLI required.

```python
from dulwich.repo import Repo
from dulwich.diff_tree import tree_changes

repo = Repo(path)
for entry in repo.get_walker():
    commit = entry.commit
    # Extract sha, message, author, timestamp, files_changed, diffs
```

### Requirement Inference

The `requirement-inferrer` agent analyzes each commit:
- Examines commit message for intent (feat:, fix:, etc.)
- Analyzes diff to understand what changed
- Infers the requirement in "The system shall..." format
- Rates confidence (high/medium/low)

Skips non-functional commits (merges, dependency updates, formatting).

### Feature Clustering

The `feature-clusterer` agent groups requirements:
- Identifies themes and capability areas
- Creates testable feature units (3-10 requirements each)
- Assigns test priority (high/medium/low)

### Test Generation

The `test-generator` agent creates tests:
- Detects project language and test framework
- Reads source files to understand implementation
- Generates tests that verify each requirement
- Follows existing test conventions

## Limitations

- Works best on repos with meaningful commit messages
- Large repos may need chunking (WIP)
- Generated tests may need manual adjustment
- Requires Claude Code for inference stages

## Development

### Running Tests

```bash
cd scripts
source .venv/bin/activate
pytest test_extract.py -v
```

### Adding Features

1. Modify extraction: `scripts/extract.py`
2. Modify inference: `agents/requirement-inferrer.md`
3. Modify clustering: `agents/feature-clusterer.md`
4. Modify test generation: `agents/test-generator.md`

## License

MIT
