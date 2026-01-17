# Git Scanner Design

**Date:** 2026-01-17
**Status:** Draft
**Goal:** Reverse-engineer requirements (PRD) from git history and generate tests

## Overview

Git Scanner is a Claude Code plugin that analyzes a repository's git history to:
1. Extract commit data (messages, diffs, timestamps)
2. Infer requirements/intent from each change
3. Cluster requirements into coherent features
4. Generate tests that verify the inferred requirements

## Architecture

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│  1. EXTRACT     │───▶│  2. INFER       │───▶│  3. CLUSTER     │───▶│  4. GENERATE    │
│  Git History    │    │  Requirements   │    │  Into Features  │    │  Tests          │
└─────────────────┘    └─────────────────┘    └─────────────────┘    └─────────────────┘
     Python/               Agent                  Agent                   Agent
     Dulwich

Output:               Output:                Output:                 Output:
commits.json          requirements.json      features.json           tests/
```

## Plugin Structure

```
git-scanner/
├── plugin.json                     # Plugin manifest
├── scripts/
│   └── extract.py                  # Dulwich-based git extraction
├── agents/
│   ├── requirement-inferrer.md     # Commit → requirements
│   ├── feature-clusterer.md        # Requirements → features
│   └── test-generator.md           # Features → tests
├── commands/
│   └── scan-repo.md                # User-facing command: /scan-repo
└── data/                           # Runtime output (gitignored)
    ├── commits.json
    ├── requirements.json
    ├── features.json
    └── tests/
```

## Stage 1: Git Extraction

Python script using Dulwich (pure Python git implementation) for direct .git file access.

**Output per commit:**
```json
{
  "sha": "abc123",
  "message": "Add password validation to login form",
  "author": "jane@example.com",
  "timestamp": 1710499800,
  "files_changed": [
    {
      "path": "src/auth/login.py",
      "change_type": "modify",
      "diff": "..."
    }
  ]
}
```

**Filtering:** Skip merge commits, dependency updates, formatting-only changes.

**Chunking:** For large repos, output multiple JSON files to keep LLM context manageable.

## Stage 2: Requirement Inference

The `requirement-inferrer` agent analyzes commits and outputs requirements.

**Output format:**
```json
{
  "requirements": [
    {
      "id": "req_001",
      "requirement": "The system shall validate passwords meet minimum security criteria",
      "category": "authentication",
      "confidence": "high",
      "evidence": "Diff adds regex check for password length and special characters",
      "source_commits": ["abc123"]
    }
  ]
}
```

**Guidelines:**
- Be specific: "validate email format" not "handle input"
- One requirement per distinct behavior
- Skip noise commits (no requirement generated)
- Mark confidence when uncertain

## Stage 3: Feature Clustering

The `feature-clusterer` agent groups requirements into features.

**Output format:**
```json
{
  "features": [
    {
      "id": "feat_001",
      "name": "User Authentication",
      "description": "Handles user login, logout, and session management",
      "requirements": ["req_001", "req_003", "req_007"],
      "dependencies": ["feat_002"],
      "test_priority": "high"
    }
  ],
  "uncategorized": ["req_012"]
}
```

**Guidelines:**
- Features should be testable units
- 3-10 requirements per feature typical
- Name from user perspective

## Stage 4: Test Generation

The `test-generator` agent creates test files.

**Process:**
1. Read source files related to each feature
2. Generate test cases verifying each requirement
3. Include happy path and error cases
4. Match project's language and test conventions

**Output locations:**
- Python: `tests/test_<feature>.py`
- JavaScript/TypeScript: `__tests__/<feature>.test.ts`
- Go: `<package>/<feature>_test.go`

## User Interface

User runs `/scan-repo [repo_path]` which orchestrates all stages and reports:
- Commits analyzed
- Requirements discovered
- Features identified
- Test files generated

## Design Decisions

| Decision | Rationale |
|----------|-----------|
| Dulwich over git CLI | Direct file access, no external dependency, pure Python |
| Separate agents per stage | Independent, composable, focused context per stage |
| JSON between stages | Inspectable, resumable, debuggable |
| Plugin architecture | Clean organization, reusable components |

## Future Enhancements

- Branch/PR-centric analysis for repos with good branching hygiene
- Incremental updates (only process new commits)
- Coverage analysis to identify untested requirements
- Export PRD to markdown/PDF
