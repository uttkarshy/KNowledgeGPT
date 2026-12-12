# KnowledgeGPT deployment on a single Linux server

Start with the [current host assessment, native ARM64 audit, cost and release gates](host-assessment.md). It covers the new private S3 option and the single-server candidate. The AWS-specific steps below remain historical reference only. Keep the AWS deployment workflow disabled. For a fresh approved staging host, select the reviewed storage driver before initialization. Never change the driver on an existing project.

Each fresh staging deployment needs an empty database, private bucket and separate staging name. The source branch supplies code only. Keep the legacy AWS workflow disabled. Do not point anything at the previous account.

See the historical [Mumbai estimate and end-of-trial decisions](cost-and-cleanup.md).

## Run the acceptance test before AWS

Use an authorized Docker host. Create a fresh checkout of this branch, copy the local .env.example to .env with mode 0600, and generate a fresh JWT secret locally. Set GOOGLE_GEMINI_API_KEY and LLM_CHAT_MODEL using a private host-side secret or restricted environment file. Use a project whose owner has checked the current model price, availability and quota. The smoke requires real Gemini generation and gemini-embedding-001 at 1,536 dimensions. A change of embedding model needs a separate migration and verification. Leave fallback disabled. Keep secrets out of GitHub and shell history.

Use a new unique Compose project with empty volumes, on a host where the development stack’s loopback ports are available. These commands assume the checkout is the current directory and the local .env is ready.

```sh
export COMPOSE_PROJECT_NAME=kg-acceptance-$(date +%s)
docker compose up -d --build --wait --wait-timeout 1200
docker compose exec -T backend python /opt/knowledgegpt-scripts/smoke_test.py \
  --verify-database --s3-transport-url http://minio:9000
docker compose exec -T backend python /opt/knowledgegpt-scripts/smoke_test.py \
  --verify-database --s3-transport-url http://minio:9000 --scan-only
```

Allow the registration rate window to reset between runs. Capture only results, processing times and synthetic record IDs. The internal transport override preserves the signed Host header and changes the network destination. Run the separate phone check below against public HTTPS. The CI services-only mode stops after real upload, stored byte-count verification and page estimate. The full script also requires the real worker, normalized vectors, tenant checks, persisted citations and a real model response.

## Prepare a staging host after spending approval

1. Confirm the new account via its agreed account ID or alias and STS caller identity, region ap-south-1 and the approved 72-hour and monthly totals. Use a short-lived scoped role. Limit SSH to the operator IP, require a key and allow public TCP 80/443 only. Use existing DNS hosting for a separately approved staging name. Allow no public database, Redis, ClamAV, MinIO console or application admin route. Restrict host access to operators. Apply equivalent IPv6 firewall rules if IPv6 is enabled.
2. Install Docker Engine and Compose v2. Use persistent encrypted disk and bounded Docker log rotation. The stack exposes only Caddy’s web ports. Keep the host environment file outside Git with mode 0600. Set RELEASE_ID to the checked-out commit. Record the built images and platform-specific image digests before promotion. A release archive must include those exact images. On a constrained host, build serially or load prebuilt x86-64 images from a trusted builder.
3. Set SITE_HOST to the bare public hostname of staging. Set S3_BUCKET_NAME to a new DNS-safe name. Generate separate URL-safe DB_PASSWORD, JWT_SECRET_KEY, STORAGE_PASSWORD and MINIO_ROOT_PASSWORD of at least 32 characters. Set distinct STORAGE_USER and MINIO_ROOT_USER. The application key is scoped to objects under the staging bucket’s uploads prefix. The initializer installs no expiry rule. Verify bucket lifecycle and anonymous access after launch. Before entering real-user production, verify and document retention of originals, derived data, failed uploads and backups.
4. Configure SMTP_HOST, SMTP_PORT (default 587 with STARTTLS), SMTP_USER, SMTP_PASSWORD, EMAIL_FROM and a monitored SUPPORT_INBOX. Set GOOGLE_GEMINI_API_KEY privately. Query the selected provider account for the exact generation and embedding IDs, verify prices, test output and dimensions, then set LLM_CHAT_MODEL to the verified generation model. The saved stack has no OpenAI fallback. Leave REGISTRATION_ENABLED=false until the supervised signup test. Avoid dumping the resolved config, container env or presigned URLs.
5. Start from a clean shell, without development variables exported. Use the fresh mode only for a new project. Resume checks for all project volumes. A partial launch requires inspection before retry. Neither command deletes volumes.

```sh
deploy/single-host/start.sh fresh kg-stage /secure/path/kg-stage.env
# For a previously initialized and inspected staging installation:
deploy/single-host/start.sh resume kg-stage /secure/path/kg-stage.env
```

## Measurement and release gates

- Capture machine size, filesystem free/used bytes and per-container memory before and during ClamAV initialization, signature reloads, upload, scan and query. Sample host MemAvailable/swap and docker stats at one-second intervals and take container cgroup memory.peak and OOM counters. Record host peak consumption, swap activity, disk high-water mark, OCR-only duration and confirm-to-ready elapsed time. Record processing and queue times separately. A healthy home page alone is insufficient. An OOM kill, a growing queue, repeated readiness failures, stalled scans or exhaustion of disk/swap is a no-go. Present evidence and revised cost for approval before changing instance size.
- Test a synthetic text PDF and image-only PDF with expected answers and page citations. Use actual registration, verification message and password reset to a controlled inbox. Verify replies and support/deletion receipts in the monitored mailbox. Use two synthetic users to check object, chat and document ownership. Rehearse document deletion, mailbox verification and full account erasure under the operator procedure. Record remaining audit and backup retention. See [deletion operations](../../docs/mobile/operator.md).
- Run the full smoke inside the staged backend using --verify-database, with the default internal API URL and without --s3-transport-url. Enable registration only for the supervised test. Separately build an internal APK with EXPO_PUBLIC_API_ORIGIN set to this exact HTTPS origin. On the physical phone turn off Wi-Fi, pick each synthetic PDF, PUT to the original signed HTTPS URL, check estimate, confirm, poll to completed, open citations, then cold-start and reopen history. Record build SHA, phone, network, status and elapsed time. Exclude signatures and private records from screenshots.
- Pause ingress and drain jobs for a consistent checkpoint. Create a PostgreSQL custom-format dump and a copy of private bucket objects including pending uploads. Record row counts, checksums, migration head, signing/model configuration and image digests. Encrypt the archive client-side to an operator-held recovery key before transferring to an approved off-instance destination. Store the private decryption key separately. Restore into an isolated fresh database and bucket, verify hashes, ownership, pending-file bytes and cited answers, and record recovery time. Check the ability to recover private configuration separately. Do not restore an unverified backup over a live project.
- Freeze the known-good new-account deployment with its encrypted checkpoint, exact runnable images and config. Rehearse restoring that revision on the approved capacity or in isolated temporary volumes within the approved budget. Keep synthetic staging data separate from the fresh public installation. Before cutover confirm disk/RAM headroom, approved retention and the rollback destination. Present the go/no-go, known-good IP or revision, intended KnowledgeGPT record, previous value and TTL. Only update that individual record after explicit approval. Check public TLS, signup, API, signed upload and privacy/deletion from external networks. On failure revert to the tested new-account revision or endpoint. Keep DNS off the inaccessible old host.
- Before the signed AAB, inspect the existing listing for com.utkarshlabs.knowledgegpt, its tracks and maximum version code across all uploads. Match the Play **upload** certificate SHA-256 to the existing EAS keystore, distinguish the app-signing certificate, and select a higher version code. If the existing EAS project is not linked in this checkout, link its verified ID explicitly. Never initiate a key reset or generate a replacement upload identity. After site verification build a phone-downloadable preview; capture store assets from the submitted build and perform a Play delivery check before claiming release. Submission, publication, DNS, resizing and deletion each require owner approval.
