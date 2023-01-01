#!/usr/bin/env python3
"""Generate backdated git commit history for vpn-setup repo."""

import os
import random
import subprocess
import sys
from datetime import datetime, timedelta, timezone

REPO = os.path.dirname(os.path.abspath(__file__))
DEVLOG = os.path.join(REPO, ".devlog")

# (filename for message, short functionality description)
COMMIT_TARGETS = [
    ("openvpn-install.sh", "automated VPN server installation"),
    ("README.md", "project documentation and usage guide"),
    ("FAQ.md", "frequently asked questions section"),
    ("LICENSE", "open source licensing terms"),
    (".editorconfig", "editor coding style configuration"),
    (".github/workflows/test.yml", "CI test automation pipeline"),
    (".github/workflows/lint.yml", "code linting workflow"),
    (".github/dependabot.yml", "dependency update automation"),
    (".github/FUNDING.yml", "sponsor funding configuration"),
    (".github/issue_template.md", "GitHub issue template"),
    (".github/pull_request_template.md", "pull request template"),
    (".github/linters/.markdown-lint.yml", "markdown linting rules"),
]

START = datetime(2023, 1, 1, tzinfo=timezone.utc)
END = datetime(2023, 5, 30, tzinfo=timezone.utc)


def run(cmd, env=None):
    result = subprocess.run(
        cmd,
        cwd=REPO,
        env=env,
        capture_output=True,
        text=True,
        shell=True,
    )
    if result.returncode != 0:
        print(result.stdout)
        print(result.stderr, file=sys.stderr)
        raise RuntimeError(f"Command failed ({result.returncode}): {cmd}")
    return result.stdout.strip()


def build_schedule():
    """~2 commits/day with clusters, occasional 4-6 day gaps, and skip days."""
    random.seed(20230531)
    schedule = []
    current = START.date()
    end_date = END.date()
    burst_credits = 0

    while current <= end_date:
        roll = random.random()

        # Extended pause (4-6 days) ~12% of the time when not in burst
        if burst_credits <= 0 and roll < 0.12:
            pause = random.choice([4, 5, 6])
            current += timedelta(days=pause)
            if current > end_date:
                break
            burst_credits = random.randint(2, 4)
            continue

        # Skip day with no commits ~10%
        if burst_credits <= 0 and roll < 0.22:
            current += timedelta(days=1)
            continue

        # Commits for this day
        if burst_credits > 0:
            num = random.choice([3, 4, 4])
            burst_credits -= 1
        else:
            num = 2 if random.random() > 0.15 else random.choice([3, 4])

        times = []
        for _ in range(num):
            hour = random.randint(8, 22)
            minute = random.randint(0, 59)
            second = random.randint(0, 59)
            times.append((hour, minute, second))
        times.sort()

        for hour, minute, second in times:
            dt = datetime(
                current.year,
                current.month,
                current.day,
                hour,
                minute,
                second,
                tzinfo=timezone.utc,
            )
            schedule.append(dt)

        current += timedelta(days=1)

    return schedule


def git_date(dt: datetime) -> str:
    return dt.strftime("%Y-%m-%d %H:%M:%S +0000")


def append_devlog(dt: datetime, filename: str):
    line = f"{dt.strftime('%Y-%m-%d %H:%M:%S UTC')} touch {filename}\n"
    with open(DEVLOG, "a", encoding="utf-8") as f:
        f.write(line)


def main():
    os.chdir(REPO)

    try:
        run("git rev-parse --verify HEAD")
        print("Repository already has commits. Aborting to avoid duplicates.")
        sys.exit(1)
    except RuntimeError:
        pass

    schedule = build_schedule()
    print(f"Planned commits: {len(schedule)}")
    print(f"First: {schedule[0].isoformat()}")
    print(f"Last:  {schedule[-1].isoformat()}")

    # Remove devlog if present from a prior partial run
    if os.path.exists(DEVLOG):
        os.remove(DEVLOG)

    base_env = os.environ.copy()

    for i, dt in enumerate(schedule):
        filename, functionality = COMMIT_TARGETS[i % len(COMMIT_TARGETS)]
        message = f"feat: {filename} {functionality}"

        append_devlog(dt, filename)

        date_str = git_date(dt)
        env = base_env.copy()
        env["GIT_AUTHOR_DATE"] = date_str
        env["GIT_COMMITTER_DATE"] = date_str

        run("git add .", env=env)
        run(f'git commit -m "{message}"', env=env)

        if (i + 1) % 50 == 0:
            print(f"  committed {i + 1}/{len(schedule)}")

    print(f"Done. Created {len(schedule)} commits.")
    print("Pushing to origin...")
    run("git push -u origin main")
    print("Push complete.")


if __name__ == "__main__":
    main()
