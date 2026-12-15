# Manual KnowledgeGPT acceptance

This branch starts at `4403d4a78c9a325c185640f01afef2570be40249`. The manual workflow pins the reviewed implementation by full commit ID. Keep that commit reachable. These test fixtures use disposable GitHub-hosted Linux runners and synthetic data exclusively. Never point any fixture at an existing deployment, volume or bucket.
See [the measured results](results.md) for the completed zero-provider runs.

## Review candidate

This development branch is for review only. The registration PR stays unchanged until separately reviewed. Only the anonymous simulated workflow runs on a push here. Its two 6 GiB jobs contain a fixed fixture, use an internal relay network and have no environment or provider secret.

The candidate manual workflow pins the implementation including immediate account revocation. It checks the public repository and the exact owner reviewer before requesting the environment and again before each transfer. Only the main branch may deploy, with no tag rules and no administrator bypass. Do not approve if the SHA, workflow, reviewer or project has changed. Verify empty repository secrets independently to exclude a fallback. Public policy reads cannot inspect that inventory or determine the provider billing tier.

The relay checks a read-only cgroup memory event file before accepting input and before every upstream attempt. The host checks the memory limit, disabled swap and OOM counters at startup and during the test. Missing telemetry, an OOM or a nonzero test exit fails the job. CPU usage covers the indexing, question, restore and deletion check, excluding image builds. An in-flight request may have reached Google when a failure was detected. Treat unavailable counts as unknown and stop.

## Registration and approval

1. Before changing the default branch, obtain explicit permission. Check [the AWS workflow](https://github.com/uttkarshy/KNowledgeGPT/actions/workflows/deploy.yml) on the actual default branch, independently of this branch. Its push trigger can start a deployment. With owner approval, use the workflow menu to disable it and verify its state is disabled_manually. Leave it disabled.
2. In [Settings → Environments](https://github.com/uttkarshy/KNowledgeGPT/settings/environments) configure `gemini-acceptance`. Under Selected branches and tags allow exactly one Branch rule for `main`, with no tags or wildcard. Add a required reviewer and turn off administrator bypass. Prefer an independent trusted reviewer with Prevent self-review. For a solo project, an owner approval is a second manual check only. Self-review must remain available if the dispatcher is the only reviewer. Never approve an unfamiliar run.
3. Review branch protections for main and the full workflow diff. After separate approval, use a clean branch from the current main to propose just [gemini-acceptance.yml](../../.github/workflows/gemini-acceptance.yml) at the identical path. Keep all other files on the development branch. Verify the diff and AWS workflow state again before any authorized merge. Do not merge the application branch to register the test.
4. [Manual dispatch](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/manually-run-a-workflow) requires a workflow on the default branch. The ref selector and CLI --ref cannot register a development-only workflow. This workflow further restricts execution to the repository owner on main, first attempt only. A public, unauthenticated GitHub API check must pass before the live job can request the environment. Missing rules or an API read failure stop the run.
5. In [AI Studio](https://aistudio.google.com/api-keys) use a dedicated Free Tier project with no billing account attached. Check [active quotas](https://aistudio.google.com/rate-limit) and [pricing](https://ai.google.dev/gemini-api/docs/pricing) for both pinned models, including the embedding quota. If verification is required, quotas are zero, or a billing upgrade is offered as a prerequisite, stop. A project key cannot prove its own billing tier.
6. Only after the protections and workflow are verified, create a dedicated Gemini-only authorization key. Enter it directly in the protected environment's **Environment secrets** under `GOOGLE_GEMINI_API_KEY`. Keep the name unique to this environment. Do not use a repository or organization secret, workflow input, CLI argument, screenshot, chat, repository file or shared project.
7. Under Actions → KnowledgeGPT manual Gemini acceptance → Run workflow choose main and 6G first. Confirm the free project only after verification. Review each pending deployment against the approved main commit and the implementation pin. Two sequential jobs use fresh runners for text and image-only PDFs. If either fails, inspect only the status, counts and bounded diagnostic lines. Do not enable debug logs. A new dispatch after review is required. A second 3G dispatch is optional for the constrained comparison and has its own request budget. Recheck remaining quota first.
8. Review COUNTS, METRIC, post-delete status and restore results. After the experiment, revoke the test key in AI Studio and remove the environment secret with the owner's approval. Keep production credentials separate.

## What receives the credential

The workflow grants no GitHub token permissions and uses an anonymous fetch pinned by SHA. It imports no external action, uploads no artifacts and saves no cache. Builds, health checks, tests and the Compose configuration receive random fixture credentials only. The CI overlay disables container logging and removes published ports. A pinned Python image runs without capabilities as a nonroot user with a read-only filesystem.

| Boundary | Review |
| --- | --- |
| [Manual workflow](../../.github/workflows/gemini-acceptance.yml) | One secret expression on one isolated Python step. No shell expansion. Checks hashes of both handlers, relay logging, user and read-only mode. Debug and reruns are blocked. |
| [inject.py](inject.py) | Standard library. Rejects wrong context and invalid length. Sends stdin to a fixed docker exec command with a minimal child environment. Suppresses both child streams. |
| [gate.py](gate.py) | Standard library. A private Unix socket transfers the key once into relay memory. Only a fixed Google TLS destination receives the upstream key header. No redirects, inbound header forwarding, query credentials, provider error bodies, tracebacks or request logs. Only numeric counters are saved in volatile memory. |
| [relay.yml](relay.yml) | Backend and worker use a private alias with a random credential. The relay has no host ports, Docker socket or application mount. The simulated override is excluded from the manual path. |
| [check.sh](check.sh), [runner](../host-check/offline.py), [acceptance](../../scripts/gemini_acceptance.py), [smoke test](../../scripts/smoke_test.py), [deletion](../../scripts/fixture_erase.py), [restore](../host-check/restore.py) | No real key. The consumer exercises the existing SDK and application. Output is limited to test outcomes and counters. An ephemeral second synthetic user is promoted only after ordinary access is denied. The admin endpoint stays off the public proxy. |
| [finish.sh](finish.sh), [metrics](../host-check/metrics.sh) | Read aggregate counters, stop the relay and report cgroup and disk usage even after an ordinary failure. If interrupted, treat missing counters as unknown. |

Trust remains in the GitHub-hosted runner, Docker engine, reviewed commit, pinned images and TLS. This is a short test environment. The relay buffers the Google SSE response before relaying events, so it cannot measure time to first token.

## Request budget

Each PDF has at most 2 model reads, 8 synchronous embedding requests with at most 12 total texts and 2 streamed answers. This is 12 HTTP attempts per job, 24 per dispatch and at most 48 for two complete dispatches. Each turn has a 768-token output cap. The relay counts attempts before network I/O, closes on failure and expires after ten minutes. The SDK, worker and relay have zero provider retries. No other model, provider, tool, paid batch task or optional grounding is enabled.

The only generation model is `gemini-3.1-flash-lite`. The existing `gemini-embedding-001` contract remains at 1,536 dimensions. Check model metadata, an actual query vector, normalized stored vectors and document ownership. Both exact PDF facts require corresponding page numbers, stored chunk identities and matching excerpts. The smoke test also checks a no-answer case and an empty second account.

## Evidence boundaries

The two push workflows have no environment or secret expression. The fixture job uses real ClamAV, Tesseract, PostgreSQL, pgvector, Redis, FastAPI, Next.js, Celery worker and Beat, Caddy, private SeaweedFS S3 storage, and local Mailpit. It verifies AES-256-GCM restoration of a pending PDF and database into a separate local bucket and database. The SDK rehearsal adds the real worker indexing path with an isolated deterministic double for both model calls. The manual job replaces that double with Google. Indexed database restoration compares ordered documents, chunks, messages and citations before deletion.

The fixture and indexed restore use in-memory random encryption keys that expire with the disposable runner. No bundle is exported. These checks do not prove off-machine disaster recovery, external email delivery, a physical phone upload, Play readiness or sustained production capacity. Stop on a failed check or OOM. Benchmark values cover an aggregate two-CPU cgroup without swap, excluding builds, the Linux host and the Docker daemon. The runner itself has more memory.
