# Admidio 5.0.2 fixture

Use the upstream 5.0.2 release (tag `v5.0.2`, commit `4484b50`) in a disposable local installation. The scenario URL assumes the application root is served at `http://127.0.0.1:3002`. Use English and one organization, named Trail Works. Set the application and test browser to the same time zone. Run the tests before May 6, 2030 so the seeded events are upcoming. Dates and times in the cases refer to the organization's local time.

## Settings and accounts

1. Install the official package using its web installer. Create the installation administrator as `fixture-admin` and use a password managed locally.
2. Enable Contacts, Groups & Roles, and Events for signed-in users. Set the default Events view to detailed and configure at least 15 events per page. Enable room assignment, saving event cancellations, and tentative participation. Keep the standard role lists and allow administrators to export CSV.
3. Keep First name and Surname as required profile fields, and leave Email, City, and Postal code available to administrators. Let ordinary members edit their own City. Add an optional visible text field named `Club reference` next to the standard profile fields. Configure it to be editable only by users with the global permission to edit all contacts. Save `SG-042` for Sofia Reed.
4. Create the contacts below. To provision the four member logins, either register them with the specified login names and approve them through Registrations, or use the administrator's activation workflow for existing contacts. If confirmation mail is required, use a local test mail sink and open the activation links there. Keep the selected passwords and browser states outside the dataset. Assign all five login accounts to Community Members and retain the installer administrator's administrative role.

| Contact | Login | Email | City | Postal code |
| --- | --- | --- | --- | --- |
| Fixture Admin | `fixture-admin` | admin@example.test | | |
| Sofia Reed | `sofia.reed` | sofia.reed@example.test | Cedar Bay | |
| Caleb Moss | `caleb.moss` | caleb.moss@example.test | Oakridge | 10018 |
| Maya Lin | `maya.lin` | maya.lin@example.test | Pine Junction | |
| Naomi Clark | `naomi.clark` | naomi.clark@example.test | | |
| Dana Cole | | dana.cole@example.test | | |
| Alex Rowan | | alex.east@example.test | Eastbank | |
| Alex Rowan | | alex.west@example.test | Westfield | |

## Groups and roles

Create the Teams and Outreach role categories. Configure their default access for signed-in users. Set up the roles below through Groups & Roles and assign the listed ordinary members. Keep the installer administrator's built-in permissions. For the seeded custom roles, enable only the additional permissions specified here. Set Caleb Moss's Trail Guides membership start date to May 1, 2020 in his profile and keep its default open-ended end date.

| Role | Category | Ordinary members | Settings |
| --- | --- | --- | --- |
| Community Members | Teams | Fixture Admin, Sofia Reed, Caleb Moss, Maya Lin, Naomi Clark, Dana Cole | Edit own profile enabled. Set View profiles of role members to Nobody. |
| Trail Guides | Teams | Sofia Reed, Caleb Moss | View role memberships for Role members. View profiles of role members for Nobody. Use the default leader setting with no additional rights. |
| Workshop Crew | Teams | Maya Lin | Description `Set up the teaching room`. Allow all logged-in users to view its role memberships and to email the role. |
| Event Editors | Outreach | Naomi Clark | No global event-management or contact-edit permissions. Assign its event editing permission on Community Calendar only. |
| Saturday Group | Teams | Dana Cole | Active. |
| Weekend Access | Outreach | | Active with no dependencies. |
| Retired Helpers | Outreach | Dana Cole | Active. |
| Unused Test Role | Teams | | Active, with no memberships, dependencies, calendar rights, or other references. |

## Calendar and event seeds

In Events calendar management, create Community Calendar and Committee Calendar. Make both visible to all signed-in users by leaving their role visibility restrictions empty in the shared snapshot. Grant the Event Editors role calendar-level editing access only on Community Calendar. In room management create Quiet Room with seating capacity 20 and overhang 4.

Create the following dated events as Fixture Admin. Other than the stated exceptions, leave location, room and description empty, and leave registration disabled.

| Event | Calendar | Date (2030) | Time | Additional details |
| --- | --- | --- | --- | --- |
| River Path Briefing | Community Calendar | May 6 | 10:00–11:00 | Location `Riverside Shelter`. Description `Review route signs and meet the trail leads`. |
| Temporary Sign Test | Community Calendar | May 6 | 11:30–12:00 | No registration. |
| Planning Huddle | Committee Calendar | May 6 | 12:00–13:00 | No registration. |
| Safety Debrief | Community Calendar | May 6 | 14:00–15:00 | Assign Quiet Room. |
| Tool Inventory | Community Calendar | May 7 | 09:00–09:30 | No registration. |
| Tool Repair Clinic | Community Calendar | May 7 | 10:00–11:30 | Fixture Admin is the organizer. Registration is open to Community Members with no guest or comment fields. Seed Maya Lin as confirmed. Leave Caleb Moss and Sofia Reed without a response. |
| Picnic Setup | Community Calendar | May 7 | 15:00–16:30 | Fixture Admin is the organizer. Registration is open to Community Members with anonymous guests allowed and a participant limit of 5. Leave Sofia Reed without a response. |
| River Sign Practice | Community Calendar | May 8 | 10:00–11:00 | Fixture Admin is the organizer. Registration is open to Trail Guides. Leave Caleb Moss without a response. |
| Kit Assembly | Community Calendar | May 8 | 11:00–12:00 | Fixture Admin is the organizer. Registration is open to Workshop Crew. Leave Caleb Moss without a response. |

For each event that supports registration, leave the deadline at the event start or explicitly set a deadline later than the test run. To seed Maya's confirmed registration, use the organizer's participant management action or register in a temporary Maya session. Event test runs begin with the default upcoming view. If date filters are needed to find the seed records, select May 6–8, 2030 unless the scenario specifies a different range.

## Per-case setup and isolation

1. Save a database and application-data snapshot of the completed fixture. Keep the snapshot and credentials in a local test environment. Restore both before each case, or use a separate clone for each simultaneous run.
2. For `admidio-042`, mark Sofia Reed as a Trail Guides leader and set the Trail Guides leader rights to **Assign members** before opening Sofia's test session. For `admidio-050`, restrict Committee Calendar visibility to Trail Guides before opening Maya's test session. Use the shared snapshot without these overrides for all other cases.
3. Open a fresh browser context and sign in on the scenario origin as the user named in that case's first precondition. Land on the home page. Automated runs may supply the matching Playwright storage state. Obtain it from that freshly authenticated context after restoring the fixture, since restoration can invalidate sessions. Use a separate download directory for each run. The scenario actions start after authentication.
4. Verify the applicable preconditions in `metadata.jsonl`. In each case, collect visible evidence before or immediately after an intermediate change when requested, and reopen the relevant page for persistence checks. For `admidio-041`, capture the browser download and use the actual CSV as evidence for its contents. A download click on its own does not establish what the file contains.

The JSONL structure was validated offline. The fixture and scenarios were authored using the official release and feature documentation. Browser execution on a seeded 5.0.2 instance remains to be verified.

## Official references

- Tagged release and distribution. [Admidio 5.0.2 on GitHub](https://github.com/Admidio/admidio/releases/tag/v5.0.2), [Admidio 5.0.2 release package](https://sourceforge.net/projects/admidio/files/Admidio/5.0.x/admidio-5.0.2.zip/download).
- Contacts, profile settings and initial member activation. [Getting started](https://www.admidio.org/dokuwiki/doku.php?id=en:2.0:getting_started), [Member profile](https://www.admidio.org/dokuwiki/doku.php?id=en:2.0:profile), [Registration](https://www.admidio.org/dokuwiki/doku.php?id=en:2.0:registration).
- Roles, permissions, leader assignment, membership history and roster exports. [Roles and groups](https://www.admidio.org/dokuwiki/doku.php?id=en:2.0:rollen-_und_benutzerrechteverwaltung), [Role membership](https://www.admidio.org/dokuwiki/doku.php?id=en:2.0:rollenmitgliedschaft).
- Calendar access, event creation, registration and room assignment. [Events](https://www.admidio.org/dokuwiki/doku.php?id=en:2.0:events), [Module views and filtering](https://www.admidio.org/dokuwiki/doku.php?id=en:2.0:individueller_aufruf_der_module).
