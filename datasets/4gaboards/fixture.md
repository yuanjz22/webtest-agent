# 4ga Boards 3.2.16 fixture

## Local installation and account

1. Start a disposable deployment from the tagged Compose example. Change the image to `ghcr.io/rargames/4gaboards:3.2.16`, map `127.0.0.1:3001:1337`, and set `BASE_URL` to `http://127.0.0.1:3001`. Set a local database password and session secret and record the image digest for repeatable runs. [Release 3.2.16](https://github.com/RARgames/4gaBoards/releases/tag/v3.2.16) · [Tagged Compose file](https://raw.githubusercontent.com/RARgames/4gaBoards/v3.2.16/docker-compose.yml)
2. Before initializing the database, set `DEFAULT_ADMIN_USERNAME=release-owner`, `DEFAULT_ADMIN_EMAIL=release-owner@example.test`, and `DEFAULT_ADMIN_NAME=Release Owner`. Set `DEFAULT_ADMIN_PASSWORD` to a test-only password kept in local deployment configuration. Sign in as Release Owner and use this account to create all seeded projects and boards. [Docker environment variables](https://docs.4gaboards.com/docs/dev/install/docker-vars/)
3. Create two additional local accounts, `nora-chen` (display name `Nora Chen`) and `leo-park` (display name `Leo Park`), with distinct test-only email addresses and passwords. Add both as editors of Launch Queue. Each case uses the Release Owner session, including when a comment is described as yours.
4. Set the interface to English, select Board view as the default, and start each case with all lists expanded and all card filters cleared. Keep both the time zone and viewport the same across runs. For drag scenarios, position the board so both targets are visible before dragging. Collapse the sidebar or scroll horizontally if needed.

## Shared seed data

Create both projects from the dashboard and add the boards as blank boards. Create lists in the order shown and add cards in table order within each list. Open the labels picker on a Launch Queue card to create the `Editorial` and `QA` labels, then verify the final assignments below. Choose two visually distinct colors for those labels. [Project controls](https://docs.4gaboards.com/docs/project/) · [Board controls](https://docs.4gaboards.com/docs/board/) · [Card controls](https://docs.4gaboards.com/docs/card/)

### Atlas Release / Launch Queue

| List | Card in display order | Labels | Members | Due date |
| --- | --- | --- | --- | --- |
| Backlog | Audit newsletter | Editorial | Nora Chen | 2027-01-10 |
| Backlog | Audit schedule | Editorial, QA | Leo Park | |
| Backlog | Draft briefing | | | |
| Backlog | Handoff | QA | Nora Chen | |
| In Progress | Audit assets | Editorial, QA | Nora Chen, Leo Park | |
| In Progress | Verify packaging | QA | Leo Park | 2027-01-15 |
| Review | audit copy | Editorial | | |
| Done | Publish checklist | | | |

Preserve the lowercase initial letter of `audit copy`. Enter dates as calendar dates and verify them in the card details. Set the Launch Queue `Handoff` description to `Current release handoff.`. Set the `Audit assets` description to `Release assets are ready for proofing.` and post `Waiting for the final image set.` as Release Owner. Add `Check logo sizes` (incomplete) and `Confirm export formats` (complete) as tasks in that order to `Audit assets`. Leave fields and tasks omitted from the seed empty, including all card attachments.

### Atlas Release / Release Archive

Create one list named `Archived`. Add `Handoff` with the description `Archived client handoff.`, then `Archive receipt` with its description empty. Leave their labels, members, tasks, comments, and attachments empty.

### Studio Operations / Inventory Queue

Create `Intake` and `Processed` in that order. Add `Inventory count` to `Intake` and leave `Processed` empty.

## Local file fixtures

- `boards-035` and `boards-050` use a native archive named `migration-source.tgz`. Prepare it in a separate disposable 3.2.16 fixture instance. Create a blank `Migration Source` board. Create lists `To Verify` and `Accepted` in that order. Add `Validate carton count` and `Send route note` to `To Verify` in that order, and `Record signed receipt` to `Accepted`. Create an `Intake` label and apply it to both `To Verify` cards only. Leave other fields empty. Export from the `Migration Source` board menu, save the native `.tgz` under the indicated name, and make it available to the test browser from a local directory. Record the export hash alongside the baseline snapshot. [Native board import and export](https://docs.4gaboards.com/docs/import-export/)
- `boards-047` uses the supplied [`release-proof.txt`](files/release-proof.txt). Set the file chooser to this local file when adding the attachment.
- `boards-034` and `boards-049` need a fresh browser download directory. Keep a native export from this run and use that exact file for the round trip in `boards-049`.

## Per-case setup and verification

1. After building and checking the seed, save a consistent baseline snapshot of the database and associated media volumes while the app is stopped. Restore the snapshot before each case or use an independent clone per run. Reuse only a valid login state for the matching deployment and account. [Backup and restore](https://docs.4gaboards.com/docs/dev/backup-restore/)
2. Start from a fresh browser context. For agent runs, obtain a local Playwright `storage_state` file from a separate sign-in session and supply it through the runner's `--storage-state` option. You can create it by running `python -m playwright codegen --save-storage <private-path> http://127.0.0.1:3001`, signing in as Release Owner, and closing the browser. Keep the file local because it contains session credentials. Check from a new context that it opens the application dashboard authenticated at the same origin.
3. Take `cases.jsonl` as the scenario input and use the corresponding `metadata.jsonl` checks for evaluation. Start action accounting with the initial navigation. Capture intermediate evidence when a case includes a before-and-after, filter, cancel, or move check. Capture the card URL when two tiles have the same title.
4. Pass `--upload-file <path-to-file>` for `boards-035`, `boards-047`, and `boards-050`. Completed downloads are saved under the run's `downloads/` directory. For `boards-049`, verify that the exported file ID and SHA-256 match the subsequent upload selection in the same run. Pointer-sensitive cases need an actual continuous drag gesture.

## Source coverage and verification status

Scenario design used the tagged release, feature documentation, and the earlier 3.2.9 release notes for board moves, comments, activities, and native imports. The manuals track more recent versions, so cases use the documented core workflows and the native `.tgz` instructions on the dedicated import/export page. Runtime results on a seeded 3.2.16 deployment are pending. [3.2.16 release](https://github.com/RARgames/4gaBoards/releases/tag/v3.2.16) · [3.2.9 release notes](https://4gaboards.com/posts/2025_12_02-29_4gaBoardsRelease_3.2.9) · [List actions](https://docs.4gaboards.com/docs/list/) · [List view](https://docs.4gaboards.com/docs/list-view/) · [Native import and export](https://docs.4gaboards.com/docs/import-export/)
