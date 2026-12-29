# Rules

How it decides whose turn it is. The numbers and wording patterns are all in `digest/rules.py`.

## Rules I set

| Rule | Why |
| --- | --- |
| A request is listed at the first run after it arrives | A one-day delay is a day the partner waits unseen |
| Each run looks back 30 days | Long enough to catch what was missed, short enough to run every morning |
| A reply on the support desk overrides the mailbox | Support often answers without copying the mailbox, so answered requests looked unanswered |
| Meeting invites do not count | They ask nothing of us |
| Our own support addresses are never partners | Otherwise our replies look like new requests |
| Bounces, webinar sign-ups and automatic replies are dropped | They bury the real requests |
| "New" is measured from a fixed 9 AM, not from the last run | A second run on the same day adds to the first instead of starting again |
| A moved due date is not listed as a change | It is not news |
| Emails we sent stay listed until answered, however old | Open threads were disappearing |

## Other rules in the tool

These came from building it and using it.

| Rule | Why |
| --- | --- |
| Only a message the partner receives counts as a reply | A note between colleagues once hid a request we still owed |
| The same request in two places counts once | One request showed as two |
| Ticket status is ignored | It goes stale after a handover |
| Overdue from 7 days, Critical from 14 | The oldest waits come first |
| Our emails move from "too soon" (3 days) to "chase or close" (14) to "close or revive" (60) | Each stage needs a different action |
| "Please wait" parks a thread for 14 days, then brings it back | It is their turn, but it should not be forgotten |
| A partner writing to their own colleagues is not waiting on us | We were only copied |
| Product support tickets are listed but never counted | The support team owns them |
| A source that could not be read is named on the page | A failure must not look like a quiet morning |

To run the tests: `python3 -m unittest discover tests`
