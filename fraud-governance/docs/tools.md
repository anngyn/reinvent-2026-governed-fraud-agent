# Tools of the fraud investigation agent

All tools are called through the gateway target `cards`.

| Tool | Input | Output |
|---|---|---|
| `get_risk_score` | `{card_id: string}` | `{card_id: string, score: integer 0-100}` |
| `freeze_card` | `{card_id: string, reason: string}` | `{card_id: string, frozen: boolean}` |
| `approve_refund` | `{refund_id: string}` | `{refund_id: string, approved: boolean}` |
| `issue_refund` | `{refund_id: string, card_id: string, amount_usd: number}` | `{refund_id: string, status: string}` |

`issue_refund` takes the amount from the agent's own call. No tool looks up a refund's amount.
