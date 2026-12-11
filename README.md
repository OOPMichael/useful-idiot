# Useful Idiot
## Git History Generator

A simple Python app that creates or uses a local Git repository and generates
randomized commits between two dates, 

Useful for HR/management Idiots that think more green dots on github = more better dev 😆

## What it does

- Creates a repo at `--repo-path` if one does not already exist.
- Iterates every day from `--start-date` to `--end-date` (inclusive).
- Picks a random commit count for each day between `--min-commits` and `--max-commits`.
- Creates commits with randomized times in that day.
- Excludes weekends by default; use `--include-weekends` to include Saturday/Sunday.

## Requirements

- Python 3.10+
- Git installed and available on your `PATH`

## Usage

```bash
python git_history_generator.py \
  --repo-path "C:/temp/my-fake-history-repo" \
  --start-date 2026-01-01 \
  --end-date 2026-01-31 \
  --min-commits 1 \
  --max-commits 4 \
  --include-weekends \
  --author-name "Your Name" \
  --author-email "you@example.com"
```

Optional reproducible randomness:

```bash
python git_history_generator.py \
  --repo-path "C:/temp/my-fake-history-repo" \
  --start-date 2026-01-01 \
  --end-date 2026-01-31 \
  --min-commits 0 \
  --max-commits 3 \
  --seed 42
```

## Notes

- This app writes to `activity.txt` in the target repo by default. Change with `--file-name`.
- If the target repo already exists, commits are added to it.
- Dates are local time and written to Git using `GIT_AUTHOR_DATE` and `GIT_COMMITTER_DATE`.
- Weekends are skipped unless `--include-weekends` is provided.
