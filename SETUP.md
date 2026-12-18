# Install the GitHub profile

## What's included

- `README.md`: the new public profile content.
- `assets/header.svg`: original local header artwork.
- `assets/stats.svg` and `assets/languages.svg`: placeholders, replaced on the first successful workflow run.
- `.github/workflows/profile-stats.yml`: a daily GitHub Actions job that creates the two real cards and commits them.

## Installation (PowerShell, Windows)

Your public GitHub profile README repository must have **exactly the same name as your current username**. This package uses the username you supplied, `Akashkurbeti`. If you've renamed your account, update the GitHub links inside the README and use your actual username for the repository and clone command. The workflow automatically detects the repository owner.

1. Ensure the profile repository exists and is public: https://github.com/Akashkurbeti/Akashkurbeti
2. Extract the package. Clone your **profile** repo (not RoadSight, Vaani AI, or another project):

   ```powershell
   cd D:\Projects
   git clone https://github.com/Akashkurbeti/Akashkurbeti.git GitHubProfile
   cd GitHubProfile
   ```

   If you already have it locally, use your existing clone and start with `git pull`.
3. Copy `README.md`, the `assets` directory, and the `.github` directory into the repository root. Merge directories with your existing directories (do not delete other workflows or assets). Ensure the hidden `.github/workflows/profile-stats.yml` file was copied.
4. Review and publish only the new profile files:

   ```powershell
   git status
   git add README.md assets/header.svg assets/stats.svg assets/languages.svg .github/workflows/profile-stats.yml
   git diff --cached --stat
   git commit -m "feat: redesign developer profile and automate stats"
   git push
   ```

## Activate and verify the statistics

The first workflow run should start when the new workflow is pushed. If it does not:

1. Open the profile repository on GitHub and choose **Actions**.
2. If prompted, enable workflows.
3. Select **Refresh profile statistics** → **Run workflow** → choose the default branch → **Run workflow**.
4. Wait for all steps to pass. Allow GitHub's image cache a little time to update.
5. View the GitHub profile and confirm both images display. A daily scheduled run updates them; you can also run the workflow manually.

The job requests `contents: write` only to commit the generated files. No personal access token (PAT), API key, Vercel deployment or private repository access is needed. GitHub policies may restrict write access; if pushing fails, inspect the error and the repository's Settings → Actions → General. Do not give the workflow broader permissions than necessary.

If a card-generation step fails or an error card is detected, the job stops before committing, leaving the previous valid files available. The starting assets are intentionally marked as awaiting the first run; they do not contain invented statistics.

A scheduled workflow runs on the default branch. GitHub may automatically disable schedules in public repositories after inactivity; re-enable the workflow or run it manually if needed.

## Personalize before publishing

- If your username or LinkedIn URL has changed, update the links.
- Add your verified portfolio URL beside LinkedIn and Email in the header.
- The project links filter your public repositories by name. If a project is private, the filter won't reveal its contents. Consider using a public sanitized project showcase or demo link instead, if you choose to disclose it.
- Confirm descriptions match the current project versions. Remove any technology or feature you cannot explain confidently in an interview.
- On your profile, pin the most relevant public projects.

## Why this setup

The shared GitHub Readme Stats endpoint can encounter outages and rate limiting. The upstream project documents GitHub Actions as a way to generate static SVGs; this approach stores the most recent successful cards in your own repository instead of requesting stats from a shared Vercel endpoint whenever someone visits your profile.

These cards show public stats only. Private activity, code, repository details, and secrets are not exposed through a private token. GitHub's native contribution calendar is still available on the profile and is a better place for contribution history. Language statistics describe repository contents, not proficiency.

References:
- https://github.com/anuraghazra/github-readme-stats#deploy-on-your-own
- https://github.com/readme-tools/github-readme-stats-action
- https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax
- https://docs.github.com/en/account-and-profile/how-tos/profile-customization/managing-your-profile-readme
