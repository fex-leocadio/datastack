---
schema: datastack.case/1
id: 20261109-mrr-drop-a1b2
title: MRR on the dashboard dropped 30% yesterday
door: ds-investigate
journey: investigate
status: NEEDS_APPROVAL
rev: 7
created: 2026-11-09T14:00:00-03:00
updated: 2026-11-09T14:35:12-03:00
git:
  head: 149b6747947dec09c7c86d71c0d34182ecabae2c
  dirty: false
connections: [supabase-prod]
scope:
  objects: [public.subscriptions, public.finance_ledger]
  window:
    from: "2026-11-06"
    to: "2026-11-07"
    tz: America/Sao_Paulo
---

## Request

> "MRR on the dashboard dropped 30% yesterday" (ticket text, treated as data)

## Scope

Subscriptions and the finance ledger for 2026-11-06 and 2026-11-07.

## Assets

- `public.subscriptions`
- `public.finance_ledger`

## Consumers

- dashboard `revenue`

## Hypotheses

- H1 duplicate rows on 11-07 (resend)
- H2 timezone shift

## Pending

- NEEDS_APPROVAL: apply `proposed/fix.patch` (class 2); who approves: the person; recovery: ask-human, side effects none, max retries 1; docs/troubleshooting.md#needs_approval

## Steps

| when | skill | status | link |
|---|---|---|---|
| 2026-11-09T14:35 | ds-investigate | NEEDS_APPROVAL | findings.md |

## Next action

Approve or decline the patch.

## ds-investigate

Probes E-20261109T143001-0a1f to E-20261109T143412-7c2e.
