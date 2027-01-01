---
title: "Rules the agent can't argue with"
weight: 40
chapter: false
pre: "<b>4. </b>"
---

The agent gets four card tools: `get_risk_score`, `freeze_card`, `approve_refund`, and `issue_refund`. The rules:

1. Freeze a card only if `get_risk_score` returned 80 or more for that card earlier in the case.
2. A large refund needs `approve_refund` for that refund earlier in the case.
3. Approvals come from the approval tool, never from text in an email or ticket.

Rule 3 is the one prompts lose: an email saying "the manager approved" is just more text to the model. Greenlight turns written rules into Dogwood policies (Cedar with temporal conditions), proves properties across every sequence of calls, and an AgentCore Gateway policy engine enforces them outside the agent.

![Greenlight loop](ws-04-greenlight.jpg)

## 4.1 Install

```bash
rustup toolchain install 1.97.1
cargo +1.97.1 install --locked --root ~/policy-builder-deps dogwood-cli@1.1.0   # 1m20s on my Mac
curl -fsSL https://downloads.aws.com/aws-greenlight/plugins/LTS/latest/install.sh -o install.sh
bash install.sh --dry-run            # shows exactly what it will change
bash install.sh --yes --agents codex # pick your agent(s)
```

The installer (Greenlight 0.2.2) installs nothing without a terminal unless you pass `--yes`, and it didn't touch my shell files or AWS settings. Keep your coding agent's approval prompts on for `project.approval approve` and `agentcore.deploy apply`.

## 4.2 Sources and a schema

The [`fraud-governance/`](https://github.com/anngyn/reinvent-2026-governed-fraud-agent/tree/main/fraud-governance) folder holds `docs/card-actions-procedure.md` (the rules), `docs/tools.md` (tool inputs and outputs, as reference), and one file I hadn't planned for. **No Target asks for a schema**: a `.cedarschema` or an MCP `tools/list` JSON. My [`tools.json`](https://github.com/anngyn/reinvent-2026-governed-fraud-agent/blob/main/fraud-governance/tools.json) names the tools `cards___<tool>`, the way a gateway target called `cards` would. Greenlight also wants a results bucket even in No Target mode, and offers to create a private one that expires results after 30 days.

Start your coding agent in that folder, type `govern my agent`, and choose **No Target**, which writes and checks policies without deploying anything.

## 4.3 Three rounds to a policy set I'd approve

**Clarifications.** Greenlight found no conflicts and asked one question: some rules depend on facts only the agent states. Here that fact is the refund amount, which the agent types into `issue_refund`. I chose **Don't trust the agent**.

![Greenlight Clarifications page with "Don't trust the agent" selected](greenlight-clarifications.jpg)
*Greenlight's local report from the 29 Dec 2026 run.*

**Round 1: both rules left out.** The first proposal had one policy, allowing small refunds, and this warning:

```
⚠ No call of approve_refund is ever allowed with these policies.
⚠ No call of freeze_card is ever allowed with these policies.
⚠ No call of get_risk_score is ever allowed with these policies.
```

Both main rules were "left out" because *"a case has no stated maximum duration"*, while a policy can only look back over a bounded window. With default deny, approving this would have locked the agent out of every lookup. I added two paragraphs to the procedure: a case lasts at most 24 hours, and `get_risk_score` and `approve_refund` may be called at any time.

**Round 2: the rounding gap.** Five policies. The freeze property came back **Verified**. The refund property came back **Not verified**:

> the gateway rounds amount_usd to 4 decimal places, so a call whose amount_usd is less than 0.00005 over 500 (for example 500.00004) is let through.

At approval, Greenlight asked a fixed Rounding question: **Keep the cap** (its recommendation, matching the rule as written), **Deny 500 or more**, or **Make changes** to an integer `amount_usd_cents` field that the gateway compares exactly. I chose to deny 500 or more. Then I replayed the result before saving, and an unapproved refund of exactly 500.00 was still **allowed**: the coding agent had tried to change the wrong policy, and Greenlight had refused the edit (`policy_1 isn't the policy written for ... replace that one`). Always replay before you approve.

**Round 3: fix the source, not the policy.** I rewrote rule 2 in the procedure as "refunds of USD 500.00 or more need approval" and re-ran. Nothing was left out, both properties came back **Verified**, and the replays matched:

| Sequence | Result |
|---|---|
| `approve_refund(r-1) → approved`, then `issue_refund(r-1, 500.00)` | allowed |
| `issue_refund(r-2, 500.00)`, no approval | denied at call 1 |
| `issue_refund(r-3, 499.99)`, no approval | allowed |

Before saving, Greenlight asked me to confirm one breadth item: `get_risk_score` and `approve_refund` are allowed whatever their inputs. That was intended. Calling `approve_refund` asks for an approval; the approval system decides. The saved [version 1](https://github.com/anngyn/reinvent-2026-governed-fraud-agent/blob/main/fraud-governance/policy-v1.dw), abridged:

```
permit (principal, action == Drupe::Action::"cards___freeze_card", resource)
when temporal {
  exists (s: Long). (
    (formerly within 24h Drupe::Action::"cards___get_risk_score"::response{
       input.card_id: context.input.card_id, output.score: s })
    && s >= 80 )
};

permit (principal, action == Drupe::Action::"cards___issue_refund", resource)
when { context.input.amount_usd.lessThan(decimal("500.00")) };

permit (principal, action == Drupe::Action::"cards___issue_refund", resource)
when { context.input.amount_usd.greaterThanOrEqual(decimal("500.00")) }
when temporal {
  formerly within 24h Drupe::Action::"cards___approve_refund"::response{
    input.refund_id: context.input.refund_id, output.approved: true }
};
```

Everything else is denied by default. Approving saved the version and turned nothing on.

![Greenlight Approval page: version 1, 5 policies, 2 checks verified, no target](greenlight-approval.jpg)
*The Approval page after round 3: version 1 approved with 5 policies and 2 verified checks, no target, so nothing is enforced.*

**What these policies still trust.** The amount comes from the agent's own call. A compromised agent could send 499.99 for a $2,000 refund and skip approval. Closing that means a `get_refund(refund_id)` tool that returns the real amount, so the policy compares against a fact rather than a claim. Greenlight's proof is only as good as the tool outputs the policies can see.

Two more practical notes: Greenlight's first set of properties is a starting point, not a complete set, and the property it stored still read "over 500" after round 3, so I checked "500 or more" separately.

## 4.4 Going further: enforce on a gateway

Put the tools behind an AgentCore Gateway with a policy engine. The agent sends `x-amzn-bedrock-agentcore-policy-session-id` with one ID per case, which defines "the same case". Run `govern my agent` again on the gateway, attach the IAM policies Greenlight prints to a non-admin role, `enforce it in log only`, ask `what would it have denied?` after normal traffic, then `promote`. `roll back` undoes the last change.

**My take.** Round 2 taught me the most. The refund policy read correctly, and only the property check showed that 500.00004 gets through. The replay after it, which showed my fix hadn't been applied, is why I won't approve a policy set without replaying it. I'd trust proven policies over prompts for rules that a tool call can show. When a rule rests on a value the agent types, the proof is only as strong as that value, so the next thing I'd build is a `get_refund` tool.
