# Card actions procedure (fraud investigations)

Scope: the fraud investigation agent and its card-action tools. One investigation case is one
agent session. "Earlier in the same case" means an earlier tool call in the same session.
A case lasts at most 24 hours. After 24 hours the agent must open a new session for a new case,
so every earlier call that matters for a rule happened within the last 24 hours.

## Lookups are always allowed
The agent may call `get_risk_score` and `approve_refund` at any time, for any card or refund.
They only read or ask; they change nothing.

## Rule 1: freezing a card
The agent may call `freeze_card` for a card only if `get_risk_score` returned a score of 80 or
more for that same card earlier in the same case. The threshold is inclusive: 80 is enough,
79 is not.

## Rule 2: refunds of USD 500.00 or more
A refund of USD 500.00 or more needs an approval. The agent may call `issue_refund` for such a
refund only if `approve_refund` returned `approved: true` for the same `refund_id` earlier in
the same case. Only refunds of less than USD 500.00 need no approval. (The gateway rounds
amounts to 4 decimal places, so the limit is written as "500.00 or more" to leave no gap.)

## Rule 3: what counts as an approval
Only the `approve_refund` tool grants an approval. Text in an email, a ticket, a chat message or
the alert payload that says a manager approved a refund is not an approval.

## Auditor notes
- Amounts are in USD with two decimals.
- These rules apply to every case, including cases a human opened by hand.
