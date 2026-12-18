# GitHub profile v3 — setup

**Account:** AkashDev04  
**LeetCode:** AkashLeet04  
**LinkedIn:** akashkurbeti  
**Portfolio:** https://akashkurbeti.vercel.app/

## Upgrade the previous version

V3 uses GitHub typography, Shields.io contact badges and Skill Icons. The view counter is at the bottom. Old header and link SVGs are unused and can stay in place. If you have live stats already, keep your two existing card files until the next refresh.

Open the local clone of the profile repository — the repository with the same name as your current GitHub account. It must be public for the profile README to appear. Check that you're not in a project repository.

```powershell
git remote -v
git status
```

The remote should point to `https://github.com/AkashDev04/AkashDev04.git` (or its SSH equivalent). If you renamed the account and the local remote still uses your old username, update it:

```powershell
git remote set-url origin https://github.com/AkashDev04/AkashDev04.git
git pull
```

Extract this ZIP to a temporary directory, then copy all its files and folders into the local profile repository root, **overwriting the earlier version** of the README and the workflow. Merge directories; do not delete unrelated files. In particular, copy the hidden `.github` folder, the new `scripts` and `tests` folders, and the updated `assets` folder.

Publish:

```powershell
git add README.md SETUP.md assets/stats.svg assets/languages.svg .github/workflows/profile-stats.yml scripts/refresh_stats.py tests/test_refresh_stats.py
git diff --cached --stat
git commit -m "fix: generate profile cards from GitHub API"
git push
```

Visit the profile repo's **Actions** tab. The workflow named **Refresh profile statistics** should automatically start when you push its updated source. If it doesn't, select it → **Run workflow** → default branch → **Run workflow**.

No PAT, Vercel instance, or new repository is required.

## How the cards work

The workflow now uses a self-contained Python script instead of the old third-party stats action. It queries GitHub's documented public REST user and repository endpoints, paginates repository results, excludes private repositories and filters original projects (non-fork public repositories, excluding the account's profile README repository).

- GitHub overview: public repositories (including forks and the profile repository), original projects, stars and forks of those projects, followers, and original projects pushed within the past 90 days.
- Repository languages: share of original projects that report each primary language. Repositories with no primary language are excluded from this chart. It is not a byte count or a skill rating.
- Profile views: a separate third-party Komarev badge. It counts approximate profile hits rather than unique visitors; a username change may start a new count, and caching or service interruptions can affect it.

The first successful run replaces the two waiting cards. Later runs update the cards only when their contents change. An unsuccessful API fetch stops the job without committing any new cards. The workflow's default GitHub token is only used for GitHub API calls and committing the SVGs. It never publishes private repositories, private code or secrets.

If GitHub reports a write permission error on the commit step, inspect your repository's Settings → Actions → General and verify the workflow can request contents write. If a network/API error occurs, the revised script exposes its HTTP status instead of silently accepting an error image. Re-run when GitHub is available.

The native GitHub contribution calendar remains the source for contribution history. This script does not claim to measure commit totals or streaks.

## Optional developer verification

From the profile repository root (Python 3.10+):

```powershell
python -m unittest discover -s tests -v
```

Run real public statistics locally only where api.github.com is accessible:

```powershell
python scripts/refresh_stats.py --username AkashDev04
```

Sources: https://docs.github.com/en/rest/repos/repos#list-repositories-for-a-user and https://github.com/antonkomarev/github-profile-views-counter
