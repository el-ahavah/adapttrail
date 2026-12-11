# Stage 5 — browser verification runbook

This runbook explains how to run the existing browser regression script and capture repeatable evidence. It does not claim that the checks have already been run.

## Prerequisites

- Python 3.10 or newer and the dependencies in `requirements.txt`.
- Node.js and npm.
- Playwright installed in the development environment, with Chromium installed for Playwright.
- A local AdaptTrail instance started with a dedicated test database and no real user records.

Install Playwright if it is not already available:

```bash
npm install --no-save playwright
npx playwright install chromium
```

Do not commit generated browser binaries, local database files, environment files, or screenshots containing private records.

## Start a local instance

Use the project's normal setup instructions in the README. Start the app on port 5055, or set `GUI_TEST_URL` to the address you use. Use only fictional test content.

## Run the browser regression checks

From the repository root:

```bash
GUI_TEST_URL=http://127.0.0.1:5055 node scripts/verify-stage5.cjs
```

On Windows PowerShell:

```powershell
$env:GUI_TEST_URL = "http://127.0.0.1:5055"
node scripts/verify-stage5.cjs
```

If Chromium is installed outside Playwright's managed browser directory, set `GUI_BROWSER_PATH` to its executable path. The script checks public-page reflow at five viewport widths, skip-link focus, mobile menu visibility and focus restoration, theme switching, and the no-JavaScript low-data preference flow.

A passing script is not evidence of authenticated form completion, screen-reader compatibility, physical-device behavior, real network transfer savings, or print quality. Those require the manual checklist.

## Capture evidence safely

- Record the commit SHA and exact command used.
- Record browser and Playwright versions.
- Use fictional project names and observations.
- Keep screenshots local unless they have been reviewed and contain no personal or secret data.
- For a failure, record the page, viewport, expected behavior, actual behavior and a redacted screenshot.
- Re-run after fixing an issue and keep the original failure and follow-up result in the verification notes.

## Current status

The repository contains a browser regression script, but its runtime execution remains unverified in the recorded Stage 5 release. Do not mark the browser suite as passed until it has actually run successfully against the current commit.
