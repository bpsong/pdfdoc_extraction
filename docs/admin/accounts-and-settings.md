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

**If the connection drops while saving**, keep the tab open and choose
**Refresh** to compare your edits with the saved settings. For example,
if you entered 87 and then changed your mind, the server might already
hold 87. Enter 25 and choose **Refresh**. To restore 25, choose **Keep
my edit**, then **Save Settings**. Verify the update in **Admin Audit Log**.

![Default Page Size comparison showing your edit of 25 and the saved value of 87](assets/settings-recovery.png)

**Refresh** updates untouched fields and keeps your edits. Save Settings
checks again and sends only changed fields. If someone saved a different
value for the same field, compare the two values. **Use saved value** takes
theirs. **Keep my edit** keeps yours for a later save. **Cancel** or Escape
leaves the choice open for the next check. None of these choices saves
anything. Review the remaining edits and click **Save Settings** again.

![Default Page Size conflict showing the local 87, saved 89 and three choices](assets/settings-conflict.png)

The check and write are separate requests. A change made between them can
still be overwritten. Coordinate simultaneous edits and refresh to confirm
the result. When navigating away or signing out, choose **Stay** to keep
editing or **Discard and leave** to continue without saving. Your browser
may also warn before reload, Back or close. Session expiry still requires
sign-in.

Use **Pipelines**, **Review Forms** and **Watch Folders** for their own settings.
The former read-only Settings screen has been retired.

The currently listed settings have different purposes:

| Setting label | Guidance |
| --- | --- |
| **Application Name** | Use a clear organisation/process name. This does not rename pipeline keys or fields. |
| **Default Page Size** | A positive list-size preference. Avoid very large values without checking usability on the deployment. |
| **Default Review Queue** | Keep the agreed queue, normally `default_review`. Pipeline tasks can have their own queue; changing this default does not rewrite published task definitions. |
| **Review lock timeout (minutes)** | Minutes before an abandoned claim can expire, normally 60. Agree changes with the review team: too short can permit takeover during long checks; too long can delay recovery of abandoned work. |
| **Configuration Validation**, **Strict Mode Default**, **Allow UI Config Save** | Deployment-validation controls. Keep prepared values unless IT has agreed the effect; these do not publish pipeline/form drafts or test extraction quality. |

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
| Last verified | 2026-12-25 — repository/source review; no live deployment check. Local Chromium checks with two synthetic admin tabs. |
| Applies to | Current application screens |

</details>
