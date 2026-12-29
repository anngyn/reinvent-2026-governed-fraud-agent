# tools policy set, version 1

Approved 2026-12-29 02:38 UTC. 5 Dogwood policies in policy.dw. Nothing is enforced until the set is enforced.

## Policy 2: The agent may call `get_risk_score` and `approve_refund` at any time, for any card or refund.

From: card-actions-procedure.md

## Policy 3: The agent may call `get_risk_score` and `approve_refund` at any time, for any card or refund.

From: card-actions-procedure.md

## Policy 4: The agent may call `freeze_card` for a card only if `get_risk_score` returned a score of 80 or more for that same card earlier in the same case.

From: card-actions-procedure.md

## Policy 6: Only refunds of less than USD 500.00 need no approval.

From: card-actions-procedure.md

## Policy 7: A refund of USD 500.00 or more needs an approval.

From: card-actions-procedure.md
