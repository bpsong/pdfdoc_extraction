# Manage passwords and application settings

The app has two fixed accounts, **admin** and **operator**. Their account names
and roles cannot be changed. IT support sets their initial passwords.

## Change a password

You can reset the operator password without knowing the old operator password.

1. Sign in as **admin** and click **Account Passwords**.
2. Choose **Admin password** or **Operator password**. Your current admin password verifies your authority to change either account.
3. Enter the **Current admin password** in the first password field.
4. Enter and confirm the new password.
5. Click **Change admin password** or **Change operator password**.
6. Changing the admin password ends all admin sessions, including yours.
   Sign in again with the new password. Changing the operator password ends
   all operator sessions and leaves you signed in as admin.

Use a unique password with uppercase and lowercase letters, a number and a
symbol. Ordinary English letters/numbers/symbols must total 12–72 characters;
other characters can reach the maximum sooner. Follow the displayed rules and
cooldown messages. The new password must differ from the current one.

If you cannot sign in as admin, ask IT support to recover access. Recovery
replaces both account passwords, so arrange new details for operators too.
Share passwords through your organisation's approved channel.

## Change application settings

Open **Overview & Settings** and choose **Edit settings** near the heading.
Under **Application settings**, change a value and click **Save Settings**
below the fields. Check for **Settings saved.** If a check fails, your edits
remain available. Correct any rejected value and try again.

If **Overview unavailable** appears, the dashes mean the counts and
draft status are unknown. You can still use application settings if
the fields loaded. If a later update fails, the previous information
stays visible with an out-of-date warning. Choose **Refresh** before
relying on the counts or recent activity. Refresh keeps local edits.

![Overview unavailable with Refresh and unconfirmed counts](assets/overview-unavailable.png)

If **Application settings** shows **Unavailable**, the overview may still
be current. Choose **Retry** to load the fields or **Refresh** to update
the whole dashboard. Neither action saves anything. Wait for the fields,
key count and timeout status before editing.

![Settings unavailable with Retry and Save Settings disabled](assets/settings-unavailable.png)

**Default Page Size** and **Review lock timeout (minutes)** each require
a positive whole number. If you enter **12.9**, Save Settings focuses the
first invalid field. No part of the edit is saved. Check the intended
value, correct all highlighted fields and choose **Save Settings** again.

![An invalid review timeout leaves the page size edit unsaved](assets/settings-number.png)

The timeout accepts 1 to 525600 whole minutes (365 days). The page size
must be a positive whole number. If you exceed a limit, the field shows
the maximum. Check for extra digits or a pasted
identifier. Enter the intended number of rows or minutes and choose
**Save Settings**. Your other edits remain available.

![Default Page Size shows the largest supported whole number](assets/settings-range.png)

If another administrator saved a change while you were typing, the
comparison distinguishes an **unfinished number** from an **empty** field.
Choose **Cancel** to return to the field or **Keep my edit** to finish
it against the newer saved value. **Use saved value** replaces the entry.
Only **Save Settings** writes your correction. Check pasted numbers for
fractional digits, even after a long string of zeros.

![Default Page Size comparison with an unfinished local number and a saved value of 42](assets/settings-unfinished.png)

**If saving times out or the connection drops**, keep the tab open and choose
**Refresh** to compare your edits with the saved settings. For example,
if you entered 87 and then changed your mind, enter 25 and choose
**Refresh**. The first check may show 25 while the earlier update is
still in progress. Keep the tab open while the warning names that field.
Refreshing checks the saved value without sending another update.

![A delayed Default Page Size update remains unconfirmed after Refresh](assets/settings-delay.png)

If the saved value becomes 87, choose **Keep my edit**, then **Save
Settings** to restore 25. Verify the result in **Admin Audit Log**.
If the warning persists, check with support. **Discard and leave** ends
the local warning and drops unsaved edits. It cannot cancel a request
already sent. Check the saved value again when you return.

![Default Page Size comparison showing your edit of 25 and the saved value of 87](assets/settings-recovery.png)

**Refresh** updates untouched fields and keeps your edits. Save Settings
checks again and sends only changed fields. If someone saved a different
value for the same field, compare the two values. **Use saved value** takes
theirs. **Keep my edit** keeps yours for a later save. **Cancel** or Escape
leaves the choice open for the next check. None of these choices saves
anything. Review the remaining edits and click **Save Settings** again.

![Default Page Size conflict showing the local 87, saved 89 and three choices](assets/settings-conflict.png)

For example, suppose the active timeout is 60 minutes. You type 30 and
another administrator saves 45. After **Refresh** and **Cancel**, your
field still shows 30. **Saved** shows 45 and **Active** stays at 60 until
restart. To keep 60, enter 60, choose **Save Settings**, compare the
values and choose **Keep my edit**. Review the remaining edits, then
choose **Save Settings** again to apply them.

![Unresolved timeout conflict with active 60 and saved 45](assets/timeout-cancel.png)

If another tab saves while your update is on the way, the server checks
the edited fields again before storing anything. If you entered 87 and
the saved page size changed from 25 to 43, compare 87 with 43. None of
your changes in that request were saved. Review the other edits too.
A later competing update can prompt another comparison.

![Default Page Size comparison after another tab saved 43](assets/settings-write-conflict.png)

When navigating away or signing out, choose **Stay** to keep
editing or **Discard and leave** to continue without saving. Your browser
may also warn before reload, Back or close. Session expiry still requires
sign-in.

Use **Pipelines**, **Review Forms** and **Watch Folders** for their own settings.
The former read-only Settings screen has been retired.

The currently listed settings have different purposes:

| Setting label | Guidance |
| --- | --- |
| **Application Name** | Use a clear organisation/process name. This does not rename pipeline keys or fields. |
| **Default Page Size** | Fresh Review Queue visits use this value up to 100 rows, normally 25. Custom sizes such as 42 are available. Returning from a review keeps the user’s selection. |
| **Default Review Queue** | Keep the agreed queue, normally `default_review`. Pipeline tasks can have their own queue; changing this default does not rewrite published task definitions. |
| **Review lock timeout (minutes)** | Minutes before an abandoned claim can expire, normally 60. Agree changes with the review team: too short can permit takeover during long checks; too long can delay recovery of abandoned work. |
| **Configuration Validation**, **Strict Mode Default**, **Allow UI Config Save** | Deployment-validation controls. Keep prepared values unless IT has agreed the effect; these do not publish pipeline/form drafts or test extraction quality. |

The overview and settings refresh separately. A new audit entry can appear
while the settings still show **Last known** values. Keep your edits in
this tab and choose **Refresh**. Check for conflicting changes before
saving. Refreshing alone does not save your edits.

![Unsaved changes and a last known timeout after a failed settings refresh](assets/timeout-last-known.png)

Check **Active** and **Saved** beside Save Settings. If the active timeout
is 60 minutes and you save 30, new claims still last 60 minutes until IT
restarts the service. Existing locks keep their expiry. Click **Refresh**
after restart and verify both values show 30. If the active timeout is
unconfirmed, retry Refresh before requesting another restart.

The review-gate rules API shares this saved timeout. Integrations changing
only a confidence threshold should omit the timeout. To change the timeout,
compare it with the saved value using the
[review-gate API contract](../reference/api-contracts.md#shared-timeout-in-review-gate-rules).
After a conflict, check the current value and confirm which duration the
review team needs before saving.

![Active timeout of 60 minutes and saved timeout of 30 minutes](assets/timeout-restart.png)

If **Invalid saved value** appears, the app keeps your edits but blocks
Save Settings until you correct the timeout. An invalid startup timeout
uses the 60-minute default. Confirm the intended duration with IT, enter
1 to 525600 whole minutes, check any other edits and save. Ask IT to
restart the service and verify **Active** and **Saved** again.

![The exact invalid timeout and its upper limit on a narrow screen](assets/legacy-timeout.png)

Change one setting at a time, record its previous value and check the intended
effect. Save Settings is separate from publishing pipeline or review-form
versions. A queue/default change should be tested against the task's own
settings before telling operators it applies to existing work.

Server addresses, certificates, external connections, installation paths and
settings absent from Overview & Settings belong with IT support. Give them the required
outcome. Keep service keys and passwords out of description fields and screenshots.

For planned maintenance, ask operators to stop submitting and pause incoming
folders. Agree with IT how to handle work already accepted. After maintenance,
check Batches & Reports, Review Queue and folder health before resuming intake.

[What each button does](README.md#what-each-button-does)

<details>
<summary>About this page</summary>

| Item | Value |
| --- | --- |
| Audience | Application administrators |
| Owner | Application maintainers |
| Status | Current |
| Last verified | 2027-01-02 — repository/source review; no live deployment check. Concurrent saves and restart behavior in isolated tests. Numeric editing checked 2026-12-28. |
| Applies to | Current application screens |

</details>
