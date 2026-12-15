# Opportunities and moderation

Signed-in (email-verified) users can submit listings. **Nothing is visible to others until an
administrator approves it.**

Categories: `campus_deal`, `affordable_service`, `group_purchase`, `student_earning`,
`scholarship_grant`, `student_business`, `verified_vendor`.

## Lifecycle

| Status | Meaning | Submitter may | Moderator may |
|---|---|---|---|
| `PENDING_REVIEW` | Waiting | edit, withdraw | approve, reject, remove |
| `PUBLISHED` | Visible | edit, withdraw | remove |
| `REJECTED` | Reason in `moderation_note` | edit (resubmits), withdraw | remove |
| `REMOVED` | Taken down | nothing | nothing |
| `WITHDRAWN` | Pulled by submitter | nothing | remove |

- Any edit returns a listing to `PENDING_REVIEW`, hides it and clears its verification.
- Approve and reject name the `version` that was read. If the submitter edited it meanwhile the
  request fails with `409`.
- A suspended account's listings are hidden.
- A passed closing date hides a listing from search unless `include_closed=true`.
- Limits per user: 5 waiting for review, 30 live, 20 open reports.

## Verification

`organiser_verified` is set only by a moderator, together with a `verification_note` saying what
was checked. Students see both. `verified_vendor` listings cannot be published without it.
It records a check at one moment; it is not a guarantee.

## Reports

Any user can report a published listing (`scam`, `misleading`, `offensive`, `unavailable`,
`other`). A report alone takes nothing down, so a group cannot silence a listing by reporting it.
A moderator dismisses it or removes the listing, which closes all its open reports.

## Audit

Approvals, rejections, removals and report decisions are in the append-only audit log. An
approval stores a copy of what was published. A moderator may approve their own listing; the
entry is marked `own_listing`.

## Before launch

- Check the moderation queue and reports daily; nobody is notified automatically.
- Submitters are not told of decisions. They see them under `/opportunities/mine`.
- Students should be told never to pay an organiser before checking them. KobIQ does not handle
  or guarantee those payments.
