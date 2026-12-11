#!/usr/bin/env python3
"""
Generate randomized Git commit history in a local repository.

Given a date range and min/max contribution counts, this script creates a local
Git repository (if needed) and programmatically writes commits with randomized
timestamps per day.
"""

from __future__ import annotations

import argparse
import os
import random
import subprocess
import sys
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from pathlib import Path


@dataclass(frozen=True)
class Config:
    repo_path: Path
    start_date: date
    end_date: date
    min_commits: int
    max_commits: int
    branch: str
    file_name: str
    author_name: str
    author_email: str
    seed: int | None
    include_weekends: bool


def parse_args() -> Config:
    parser = argparse.ArgumentParser(
        description=(
            "Create a local git repo and generate randomized commits between two dates."
        )
    )
    parser.add_argument("--repo-path", required=True, help="Path to local repo folder to create/use")
    parser.add_argument("--start-date", required=True, help="Start date (YYYY-MM-DD)")
    parser.add_argument("--end-date", required=True, help="End date (YYYY-MM-DD)")
    parser.add_argument("--min-commits", required=True, type=int, help="Minimum commits per day")
    parser.add_argument("--max-commits", required=True, type=int, help="Maximum commits per day")
    parser.add_argument("--branch", default="main", help="Branch name to use (default: main)")
    parser.add_argument("--file-name", default="activity.txt", help="File to update for commits")
    parser.add_argument("--author-name", default="History Generator", help="Commit author name")
    parser.add_argument("--author-email", default="history-generator@example.com", help="Commit author email")
    parser.add_argument("--seed", type=int, default=None, help="Optional random seed for reproducibility")
    parser.add_argument(
        "--include-weekends",
        action="store_true",
        help="Include Saturday/Sunday commits (default: weekends excluded)",
    )

    args = parser.parse_args()

    try:
        start = datetime.strptime(args.start_date, "%Y-%m-%d").date()
        end = datetime.strptime(args.end_date, "%Y-%m-%d").date()
    except ValueError as exc:
        raise SystemExit(f"Invalid date format: {exc}. Use YYYY-MM-DD.") from exc

    if end < start:
        raise SystemExit("end-date must be the same as or after start-date.")

    if args.min_commits < 0 or args.max_commits < 0:
        raise SystemExit("min-commits and max-commits must be >= 0.")

    if args.min_commits > args.max_commits:
        raise SystemExit("min-commits cannot be greater than max-commits.")

    return Config(
        repo_path=Path(args.repo_path).expanduser().resolve(),
        start_date=start,
        end_date=end,
        min_commits=args.min_commits,
        max_commits=args.max_commits,
        branch=args.branch,
        file_name=args.file_name,
        author_name=args.author_name,
        author_email=args.author_email,
        seed=args.seed,
        include_weekends=args.include_weekends,
    )


def run_git(repo_path: Path, git_args: list[str], env: dict[str, str] | None = None) -> str:
    cmd = ["git", *git_args]
    result = subprocess.run(
        cmd,
        cwd=repo_path,
        env=env,
        text=True,
        capture_output=True,
        check=False,
    )
    if result.returncode != 0:
        details = result.stderr.strip() or result.stdout.strip()
        raise RuntimeError(f"Git command failed: {' '.join(cmd)}\n{details}")
    return result.stdout.strip()


def ensure_repo(config: Config) -> None:
    config.repo_path.mkdir(parents=True, exist_ok=True)

    git_dir = config.repo_path / ".git"
    if not git_dir.exists():
        try:
            run_git(config.repo_path, ["init", "-b", config.branch])
        except RuntimeError:
            # Fallback for older Git versions without `init -b` support.
            run_git(config.repo_path, ["init"])
            run_git(config.repo_path, ["checkout", "-b", config.branch])
    else:
        current_branch = run_git(config.repo_path, ["branch", "--show-current"]) or config.branch
        if current_branch != config.branch:
            existing_branches = run_git(config.repo_path, ["branch", "--list", config.branch])
            if existing_branches:
                run_git(config.repo_path, ["checkout", config.branch])
            else:
                run_git(config.repo_path, ["checkout", "-b", config.branch])


def random_time_for_day(rng: random.Random) -> time:
    hour = rng.randint(8, 22)
    minute = rng.randint(0, 59)
    second = rng.randint(0, 59)
    return time(hour=hour, minute=minute, second=second)


def iso_git_timestamp(dt: datetime) -> str:
    return dt.strftime("%Y-%m-%dT%H:%M:%S")


def append_commit_content(repo_path: Path, file_name: str, commit_dt: datetime, commit_index: int) -> None:
    target = repo_path / file_name
    line = f"{iso_git_timestamp(commit_dt)} commit #{commit_index}\n"
    with target.open("a", encoding="utf-8") as handle:
        handle.write(line)


def make_commit(config: Config, commit_dt: datetime, commit_index: int) -> None:
    append_commit_content(config.repo_path, config.file_name, commit_dt, commit_index)
    run_git(config.repo_path, ["add", config.file_name])

    env = os.environ.copy()
    stamp = iso_git_timestamp(commit_dt)
    env["GIT_AUTHOR_DATE"] = stamp
    env["GIT_COMMITTER_DATE"] = stamp
    env["GIT_AUTHOR_NAME"] = config.author_name
    env["GIT_AUTHOR_EMAIL"] = config.author_email
    env["GIT_COMMITTER_NAME"] = config.author_name
    env["GIT_COMMITTER_EMAIL"] = config.author_email

    message = f"chore: generated commit {commit_index} ({commit_dt.date().isoformat()})"
    run_git(config.repo_path, ["commit", "-m", message], env=env)


def generate_commits(config: Config) -> int:
    rng = random.Random(config.seed)
    total_commits = 0

    day = config.start_date
    one_day = timedelta(days=1)

    while day <= config.end_date:
        if not config.include_weekends and day.weekday() >= 5:
            day += one_day
            continue

        count_for_day = rng.randint(config.min_commits, config.max_commits)

        timestamps: list[datetime] = []
        for _ in range(count_for_day):
            dt = datetime.combine(day, random_time_for_day(rng))
            timestamps.append(dt)

        timestamps.sort()

        for commit_dt in timestamps:
            total_commits += 1
            make_commit(config, commit_dt, total_commits)

        day += one_day

    return total_commits


def main() -> int:
    config = parse_args()

    try:
        ensure_repo(config)
        total = generate_commits(config)
    except RuntimeError as exc:
        print(str(exc), file=sys.stderr)
        return 1

    print(f"Repository: {config.repo_path}")
    print(
        f"Date range: {config.start_date.isoformat()} -> {config.end_date.isoformat()} | "
        f"min/day={config.min_commits}, max/day={config.max_commits}"
    )
    print(f"Created commits: {total}")
    print("Done.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
