---
title: "A production-shaped database per pull request"
weight: 30
chapter: false
pre: "<b>3. </b>"
---

A coding agent opens a PR that adds a `risk_score` column and an index, and a teammate's PR changes the same table. On a shared staging database, one breaks the other. Aurora database branching gives each PR a copy-on-write branch with its own Serverless compute, endpoint, and required TTL.

![Database branch per pull request](ws-03-branching.jpg)

## 3.1 The parent cluster

Branching needs Aurora PostgreSQL 17 or later; Ohio offered 17.4 through 17.12. Create a Serverless v2 cluster (`MinCapacity=0,MaxCapacity=4`) with `--enable-iam-database-authentication` and `--manage-master-user-password`. Mine took about 8 minutes. Branches inherit users, roles, encryption, masking policies, VPC, and security groups, so set those up on the parent.

You need a host in the VPC for `psql`. I used a `t4g.small` with Session Manager; a `t4g.nano` ran out of memory installing the PostgreSQL client.

Create the table and an IAM-auth migration user with [`schema.sql`](https://github.com/anngyn/reinvent-2026-governed-fraud-agent/blob/main/03-aurora-branching/schema.sql). **`GRANT ALL ON fraud_cases` is not enough.** On a branch, the migration failed with `must be owner of table fraud_cases`, then `CREATE INDEX` failed with `permission denied for schema public` (PostgreSQL 15 and later). The migration user needs:

```sql
ALTER TABLE fraud_cases OWNER TO migrator;
GRANT CREATE ON SCHEMA public TO migrator;
```

Fixing the parent didn't fix the existing branch, because a branch is a copy of the parent at the moment it's created. I deleted it and created it again.

## 3.2 Each principal owns its branches

The [documented IAM policy](https://docs.aws.amazon.com/AmazonRDS/latest/AuroraUserGuide/aurora-branching-iam.html) tags each branch `branch-owner = ${aws:userid}` and only lets that identity delete, re-tag, or connect to it. I attached it unchanged to two roles, `fraud-lab-ci` and `fraud-lab-coder`, and tried to break it as the coder:

| Coder tries to | Result |
|---|---|
| delete CI's branch | `AccessDenied` (no policy allows it) |
| re-tag CI's branch as its own | `AccessDenied` (explicit deny) |
| create a branch tagged as CI | `AccessDenied` |
| connect with its own IAM token | `PAM authentication failed for user "migrator"` |

**The gotcha the docs don't spell out:** for a role, `${aws:userid}` is `<role-id>:<session-name>`. When I assumed the CI role again with a different session name, that session could no longer delete the branch the first session had created. In GitHub Actions, keep `role-session-name` constant across runs, or cleanup breaks.

Also, the parent's master user and secret work on every branch, so whoever holds that secret can get into all of them.

## 3.3 Create, migrate, throw away

```bash
OWNER=$(aws sts get-caller-identity --query UserId --output text)
aws rds create-branch --branch-name pr-128 --source-db-cluster-identifier fraud-cases \
  --ttl-seconds 172800 --scaling-configuration MaxCapacity=4,SecondsUntilAutoPause=300 \
  --tags Key=branch-owner,Value=$OWNER Key=pr,Value=128

BRANCH_HOST=$(aws rds describe-branches --db-cluster-identifier fraud-cases \
  --branch-name pr-128 --query 'Branches[0].Endpoint' --output text)
export PGPASSWORD=$(aws rds generate-db-auth-token --hostname $BRANCH_HOST --port 5432 --username migrator)
psql "host=$BRANCH_HOST dbname=cases user=migrator sslmode=require" -f pr-128-migration.sql

aws rds delete-branch --db-cluster-identifier fraud-cases --branch-name pr-128
```

The output fields are `BranchArn`, `BranchResourceId` (`br-…`), `Status`, and, once available, `Endpoint` (`<id>.branch.us-east-2.rds.amazonaws.com`). **`delete-branch` takes the cluster and branch name; there is no `--branch-arn`.**

The branch was available in about 90 seconds and deleted in about 50. I ran two PRs side by side against a 50,000-row table:

- **pr-128:** `ADD COLUMN` took 179 ms and the index 144 ms, and `EXPLAIN` used `idx_cases_card_score`. Tests passed.
- **pr-131:** tightened the verdict `CHECK` to two values and failed: `check constraint "fraud_cases_verdict_check" … is violated by some row`. That's the existing production data catching a bad migration. I deleted the branch.
- The **parent** still had five columns and the original constraint.

CloudTrail keeps the trail of who did what. The branch deletes were made by the CI session `fraud-lab-ci-session`, and the cluster delete at cleanup by my user:

![CloudTrail Event history filtered on RDS: DeleteBranch by the CI session, then DeleteDBCluster](console-cloudtrail-rds.jpg)
*CloudTrail Event history, us-east-2, 28–29 Dec 2026. IAM user name, account name and ID redacted.*

Limits: TTL from 1 hour to 90 days, 50 branches per cluster, one level of nesting. Each branch is a single Serverless instance with no Multi-AZ, backups, or SLA, so use branches for testing, not load tests. For CI, create the branch on `opened` and run `delete-branch` on `closed`; the TTL cleans up abandoned PRs.

**My take.** pr-131 is the case for branching. Its constraint looked fine on an empty test database and failed against 50,000 existing rows. I'd create a branch when a PR opens, delete it when the PR closes, and keep the CI session name fixed, because a new session name left me unable to delete a branch. I'd also guard the parent's master secret closely, since it opens every branch.
