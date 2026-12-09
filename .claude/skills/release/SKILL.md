---
name: release
description: Cut a release of the plugin and publish it to GitHub and OrcaCloud. Bumps the version, rolls the changelog, checks, commits, creates the GitHub Release and watches the Release workflow.
argument-hint: <version, e.g. 0.2.0>
disable-model-invocation: true
---

# Release the plugin

Release version `$ARGUMENTS`. CONTRIBUTING.md › Releasing is the human version of these steps, and
`.github/workflows/release.yml` does the publishing once the GitHub Release exists.

Stop and tell the user what is wrong if any step fails. Never skip a check, and never force-push,
delete tags or edit published releases without asking.

## 1. Preconditions

- `$ARGUMENTS` is `MAJOR.MINOR.PATCH` and higher than the current `version` in the header of
  `bambu_connect.py`. Ask for one if it's missing.
- The working tree is clean, the branch is `main`, and it is up to date with `origin/main` (run
  `git fetch` first).
- `gh auth status` succeeds.
- Check `gh variable list` for `ORCACLOUD_PUBLISH_URL`. If it's missing, warn that the release will go
  to GitHub only. Point to CONTRIBUTING.md › One-time OrcaCloud setup, then ask whether to continue.
- `CHANGELOG.md` has notes under `## [Unreleased]`. If it's empty, ask what changed. Don't invent
  notes from the commit log without showing them to the user.

## 2. Prepare the release commit

1. Set `# version = "$ARGUMENTS"` in the header of `bambu_connect.py`.
2. In `CHANGELOG.md`, insert `## [$ARGUMENTS] - <today, YYYY-MM-DD>` below `## [Unreleased]`, so the
   notes move under it and Unreleased stays empty. Update the link references at the bottom:
   - `[Unreleased]` compares `v$ARGUMENTS...HEAD`;
   - add `[$ARGUMENTS]: https://github.com/Beiri/bambu-connect-plugin/releases/tag/v$ARGUMENTS`.
3. If the minimum OrcaSlicer version or the permissions changed, check that README.md and
   `docs/orca-cloud.md` say so.
4. Run:

   ```bash
   .venv/bin/python -m pytest
   .venv/bin/ruff check . && .venv/bin/ruff format --check .
   .venv/bin/python scripts/release_check.py --tag v$ARGUMENTS
   .venv/bin/python scripts/release_check.py --notes
   ```

5. Show the user the diff and the release notes. **Ask before committing and pushing.**
6. `main` takes changes only through a pull request whose checks pass, so a direct push is rejected.
   Commit `Release v$ARGUMENTS`, ending with the attribution line, on a branch
   `release/v$ARGUMENTS`, push it and open a PR titled `Release v$ARGUMENTS`. Watch its checks with
   `gh pr checks <number> --watch`. When they pass, squash-merge it with
   `gh pr merge <number> --squash --delete-branch`, then switch to `main` and pull. If a check fails,
   stop and report it.

## 3. Publish

Create the release yourself, not from a workflow. A release created with a workflow's `GITHUB_TOKEN`
doesn't start the Release workflow. Create it only after the release PR is merged, so the tag lands
on the release commit.

```bash
gh release create "v$ARGUMENTS" --target main --title "Handoff for Bambu Connect v$ARGUMENTS" \
  --notes-file <(.venv/bin/python scripts/release_check.py --notes)
```

Run it in bash. If you write the notes to a file in Windows PowerShell instead, `Out-File` and
`Set-Content -Encoding utf8` add a byte-order mark, which breaks the first heading on GitHub.
Afterwards, check that the body starts with `###`:
`gh release view "v$ARGUMENTS" --json body --jq '.body[0:3]'`.

Then follow the Release workflow:

```bash
gh run list --workflow release.yml --limit 1
gh run watch <run id> --exit-status
```

## 4. Report

Report each job of the workflow:

- `ci` and `verify`: the tests and the tag check.
- `attach`: `bambu_connect.py` is on the release page.
- `publish-orcacloud`: its last line is `{status, version, level}`. Report the version and risk
  level. Never print or fetch OrcaCloud's full response: it holds private review results.

If `publish-orcacloud` failed:

| Error | Meaning |
| --- | --- |
| `401` | The repository isn't connected to the plugin. |
| Version error | The version isn't higher than OrcaCloud's current one. |
| `503` | A check didn't finish. Offer `gh run rerun <id> --failed`. |

The OrcaCloud listing itself (icon, tags, public toggle, Min. OrcaSlicer version) is edited by the
user on cloud.orcaslicer.com. Remind them if this release changes what those should be.
