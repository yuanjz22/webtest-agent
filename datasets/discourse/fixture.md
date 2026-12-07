# Discourse fixture

These 50 original English functional GUI scenarios target the course's Discourse 2025.12.0-latest build. Start with a dedicated local instance at `http://127.0.0.1:3003` and record the actual core commit and image digest if applicable. The released v2025.12.0 notes and source give a reference for the feature set. Verify the initial views and labels against the actual course build before measuring agent performance. [v2025.12.0 release notes](https://meta.discourse.org/t/release-v2025-12-0-discourse-rewind-new-review-queue-and-ui-to-create-tags-chat-channel-customisation-and-live-pr-statuses/392314) · [v2025.12.0 site settings](https://raw.githubusercontent.com/discourse/discourse/v2025.12.0/config/site_settings.yml)

## Site and accounts

1. Use the English desktop UI, a stock theme, same-origin assets, and the standard sidebar. Enable Latest and Categories in the discovery menu, with Latest as the site default. Create public sibling categories **Field Notes** (`field-notes`) and **Map Room** (`map-room`), with Everyone able to see, reply, and create. Keep both categories enabled in global Latest. Keep enough free space on the first page of Latest for the two check topics in case 049.
2. Allow anonymous access and local password login. Leave the approval requirement off so staff can set invite arrival topics. Enable tags and allow Trust Level 2 to apply existing tags and edit wiki posts. Allow members to hide their own public profiles, and keep global anonymous profile hiding off. Keep the activity-summary preference available. Set the minimum topic title length to 15 and the editing grace period to 0 seconds. Let Trust Level 2 edit and delete the seeded recent posts. Disable the `remove_full_quote` site setting. Keep test site navigation, login, and assets on the same origin.
3. Create and activate `qa_staff` as a local administrator, `qa_mira` and `qa_rowan` as ordinary Trust Level 2 members, and `survey_team` as a custom group managed by `qa_staff`. Leave `qa_mira` out of groups that can edit other members' regular posts or moderate topics. Create `qa_guest` through the local fixture invitation in the table below. Use unique synthetic local passwords and `@example.test` addresses. Configure the deployment to block external deliveries and route any setup email to an SMTP sink on the same isolated network without relay. The measured invitation scenarios use local link creation and administration.
4. Give `qa_mira` the public biography `I maintain the weekday sign-in sheet for the north dock.` Start with Normal text size, Latest as the home page, activity summary enabled, no muted or ignored users, and no category or tag subscription overrides. Start Field Notes and Map Room at Normal. Set Trail Map Reference to Normal for `qa_mira`. Set automatic tracking on reading to Never, and the notification level after posting to Tracking. Keep `qa_mira` from previously posting in Weatherboard Notes or Map Room Digest Index. Keep Map Room Digest Index without a topic-level notification override for `qa_mira`.

## Topics and replies

Create the following topics with their exact opening text. All topics start listed, open, and unpinned. Each topic without a named tag starts untagged. Allow the supplied tags in both categories. In the last column **wiki** refers to the first post.

| Topic | Category | Author | Opening text | Tags and wiki status |
| --- | --- | --- | --- | --- |
| River Gauge Checklist | Field Notes | qa_rowan | The morning river gauge check starts at the north dock. | equipment |
| Trail Map Reference | Map Room | qa_rowan | The switchbackatlas code identifies the current trail map. | |
| Workshop Handbook | Field Notes | qa_rowan | Approved gloves are required at the west workbench. | handbook, wiki |
| Calibration Wiki | Field Notes | qa_rowan | The toolvault calibration procedure uses the bench master gauge. | field-guide, wiki |
| Calibration Reference | Field Notes | qa_rowan | The toolvault serial number is printed on the cabinet label. | |
| Spare Gear Ledger | Field Notes | qa_rowan | The spare life jackets are inventoried each Monday morning. | equipment |
| Tide Roster Notice | Field Notes | qa_rowan | The tideroster sheet is delivered to the morning duty lead. | |
| Map Room Quick Reference | Map Room | qa_rowan | The tideroster copy in Map Room is kept beside the charts. | |
| Dock Staffing Note | Field Notes | qa_mira | The tideroster staffing notes are checked before midday. | |
| Weatherboard Notes | Field Notes | qa_rowan | The weatherboard records wind speed at the start of each shift. | |
| Jetty Gate Discussion | Field Notes | qa_rowan | The jetty gate inspection notes are collected here. | |
| Temporary Bridge Bulletin | Map Room | qa_rowan | Use the temporary bridge only during daylight inspections. | |
| Community Route Review | Map Room | qa_staff | Record route access and sign condition in this discussion. | |
| Dock Permit Tracker | Field Notes | qa_rowan | The north dock permit requires signatures from two team leads. | permit-draft |
| Landing Permit Notes | Field Notes | qa_rowan | The east landing permit still needs a second signature. | permit-draft |
| Dock Notice Board | Field Notes | qa_mira | The dock notice board records equipment handovers. | |
| Dock Notice Board Archive | Field Notes | qa_rowan | The archive contains last season's handover sheets. | |
| Ferry Shift Notes | Field Notes | qa_staff | The ferry shift notes are reviewed before the lunch changeover. | |
| Lantern Shift Notes | Field Notes | qa_staff | The lantern shift notes record which dock lights are switched on. | |
| Cable Routing Wiki | Field Notes | qa_rowan | Route the inspection cable through Cabinet A. | wiki |
| Welcome Survey Crew | Field Notes | qa_staff | The survey crew should meet at the east gate before the briefing. | |
| Survey Permit Index | Map Room | qa_staff | Ready survey permits are collected in the permit index. | permit-ready |
| Map Room Digest Index | Map Room | qa_rowan | The Map Room digest records the updated map sheet numbers. | |

Post these replies in the given order from their own accounts. Use the topic-level Reply so the seeds have no post-level parent. Make only the Workshop Handbook reply a wiki.

| Topic | Post number | Author | Reply |
| --- | --- | --- | --- |
| River Gauge Checklist | 2 | qa_rowan | The spare batteries are in the green locker by the ramp. |
| River Gauge Checklist | 3 | qa_mira | The west ladder was inspected on Tuesday. |
| River Gauge Checklist | 4 | qa_rowan | The storage shelf has a new label beside the access hatch. |
| Workshop Handbook | 2 | qa_rowan | Spare blades are listed on the tool board. |
| Weatherboard Notes | 2 | qa_rowan | The anemometer batteries are on the blue shelf. |
| Community Route Review | 2 | qa_rowan | The east loop now uses the gravel detour. |
| Community Route Review | 3 | qa_mira | The west loop remains open past the footbridge. |
| Community Route Review | 4 | qa_rowan | The sign at the parking area is still legible. |
| Ferry Shift Notes | 2 | qa_rowan | @qa_mira Please check the ferry tally against the paper register. |
| Lantern Shift Notes | 2 | qa_rowan | @qa_mira Please check the lantern count after the changeover. |

Edit the opener of Cable Routing Wiki once, replacing the initial sentence with `Route the inspection cable through Cabinet B.` Use the normal saved edit so the comparison is present. Check that the global administrator can access the Revert action. Verify River Gauge Checklist and Map Room Digest Index are both visible on the first global Latest page for `qa_mira`. Let search indexing finish and confirm results for `switchbackatlas`, `toolvault`, and `tideroster`.

## Personal data and invitations

- As `qa_mira`, save two unpublished new-topic drafts in Field Notes. Use title **Canoe Roster Draft** and body `The draft roster pairs paddlers with the safety lead for the morning launch.` Use title **Dock Light Draft** and body `The draft inspection notes list the dock lights for the night shift.` Close the composer and verify both are listed in Activity > Drafts.
- As `qa_mira`, add topic-level bookmarks using the footer of Weatherboard Notes and Dock Notice Board. Leave both unnamed and without reminders. Keep all other bookmarks empty. Leave the River Gauge Checklist opener unliked by `qa_mira`.
- Seed the two mention replies after completing `qa_mira` setup. Confirm the mentions are delivered as separate unread notifications without opening their target posts. Use the full Notifications page if more than one notification type is visible in the avatar menu.
- As `qa_staff`, create the following link invitations with no recipient restriction and the given maximum uses. Start the active ones with expiry at least 30 days from the test date. For the Old launch pass seed use a local fixture whose expiry has elapsed. One way is to create the link with the earliest expiry the UI allows and take the reusable baseline after it expires. For the cohort, redeem exactly one use in a separate signed-out browser context with the synthetic `qa_guest` account. Check the Pending, Redeemed, and Expired views to verify the seed state.

| Invite description | Maximum uses | Initial state |
| --- | --- | --- |
| Training window | 2 | Pending with zero uses |
| Orientation handout | 5 | Pending with zero uses and no group or arrival topic |
| Reserve staff link | 2 | Pending with zero uses |
| Reserve guest link | 3 | Pending with zero uses |
| Dock orientation cohort | 3 | Pending with one use by qa_guest |
| Old launch pass | 2 | Expired with zero uses |

## Run and reset

1. Capture a clean baseline of application data and persistent storage after the seed checks. Before each independent case restore that baseline or start from a fresh clone of it. When using clones, point the app's canonical origin and the runner's `--base-url` at the same local address. Clear browser-local state on each run and keep the server clock correct so account sessions, invite expiry, and post editing are consistent. If necessary, refresh the dated invite seeds before freezing a new baseline.
2. Use the initial account named in the scenario. For signed-in scenarios, save a Playwright storage-state file from a local login outside the timed evaluation. Close the browser after authenticating to write the file. Keep this state private. Cases 037 and 050 deliberately sign out through the GUI during the run. Generate fresh signed-in state if logging out invalidates a reusable token. [Playwright code generation and authentication](https://playwright.dev/python/docs/codegen#preserve-authenticated-state)

   ```powershell
   python -m playwright codegen --save-storage=storage-state-qa-mira.json http://127.0.0.1:3003
   webtest run datasets/discourse/cases.jsonl --case discourse-002 --storage-state storage-state-qa-mira.json
   webtest run datasets/discourse/cases.jsonl --case discourse-001
   ```

3. Give the runner only a scenario from `cases.jsonl` and its initial browser state. Use the matching row of `metadata.jsonl` during review to verify preconditions and checks against the UI evidence. Allow the required GUI reloads and preserve the intermediate observations for round trips. Record the numeric topic ID and post number where the case asks for identity. Use the profile Activity > Bookmarks page for post-level and topic-level bookmark comparisons.
4. Retain the run's evidence before restoring the baseline. Check the relevant baseline row, post, or preference again before retrying a failed run. Keep changes to application data, invitations, drafts, UI settings, and test sessions isolated per case. Fixture preparation and restoration are outside the 35-action budget.

## Feature references

- Post controls, navigation, replies, and notifications. [Understanding Discourse for new users](https://meta.discourse.org/t/understanding-discourse-for-new-users/96331) · [Post timestamp and share modal](https://meta.discourse.org/t/direct-copying-of-post-url/272096)
- Composer draft persistence and quote controls. [Multiple drafts](https://meta.discourse.org/t/discourse-now-supports-multiple-drafts/349738) · [Close and discard draft behavior](https://meta.discourse.org/t/how-do-i-ensure-my-draft-will-be-saved-when-i-can-no-longer-see-the-save-draft-for-later-button/385291/10) · [Quote whole post in the composer](https://meta.discourse.org/t/when-quoting-someone-how-do-i-make-their-text-appear-in-my-reply/383402/3)
- Search, tags, moderation, bookmarks, and wiki revisions. [Search filters](https://meta.discourse.org/t/searching-for-content-effectively/273328) · [Tag operations](https://meta.discourse.org/t/admin-guide-to-tags-in-discourse/121041) · [Moving selected posts](https://meta.discourse.org/t/is-it-possible-to-join-merge-topics/132445/2) · [Closed and unlisted topics](https://meta.discourse.org/t/understanding-closed-unlisted-and-archived-topics/51238) · [Named bookmarks](https://meta.discourse.org/t/improved-bookmarks-with-reminders/144542) · [Wiki editing](https://meta.discourse.org/t/editing-and-creating-wiki-posts/30801) · [Trust and moderation permissions](https://meta.discourse.org/t/trust-level-permissions-reference/224824)
- Invite links, options, and status views. [Creating and using invites](https://meta.discourse.org/t/creating-and-using-invites/263314) · [Configuring invitations](https://meta.discourse.org/t/configuring-how-users-can-create-and-send-invites-for-others-to-join-your-community/124096)
- Profile and interface controls, activity summaries, and notification levels. [User Preferences](https://meta.discourse.org/t/managing-understanding-user-preferences/327479) · [Activity Summary](https://meta.discourse.org/t/configuring-activity-summary-emails/36627) · [Tracking and notification settings](https://meta.discourse.org/t/configuring-default-notification-settings-for-users/285619)
