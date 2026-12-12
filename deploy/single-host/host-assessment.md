# Single-server capacity and release review

12 December 2026 • Source baseline [4403d4a](https://github.com/uttkarshy/KNowledgeGPT/commit/4403d4a78c9a325c185640f01afef2570be40249) • Staging and production remain blocked

## Recommendation

For a small launch, evaluate one x86-64 Linux KVM VPS with 2 vCPUs, 8 GB RAM, 40 GB persistent NVMe and one IPv4. Use the existing Compose code with an independent encrypted backup. This is a single failure domain. A host or region failure means downtime until a tested replacement can be restored. Do not host live and staging stacks simultaneously on this size. Do not deploy to an existing machine without permission, measurements of spare capacity and confirmation of its public routing, power, storage and backup arrangements. A temporary CI runner cannot serve customers.

| Option | Regular cost basis | Decision |
|---|---|---|
| Existing authorized always-on host | Incremental electricity, connection, storage and backup unknown | Recheck before renting. No such host was available during testing. |
| [Oracle Always Free A1](https://docs.oracle.com/en-us/iaas/Content/FreeTier/freetier_topic-Always_Free_Resources.htm) | ₹0 within remaining home-region entitlements, subject to capacity. A 31-day month at 2 OCPU and 12 GB consumes 1,488 of 1,500 OCPU-hours and 8,928 of 9,000 GB-hours. Use an 80 GB disk within 200 GB combined boot and block, up to five included volume backups. | Account, available allocation, public network and live A1 capacity unverified. Low use over seven days can trigger reclamation when all three metrics fall below 20% (p95 CPU, network and A1 memory). The [free tier has no SLA](https://www.oracle.com/cloud/free/faq/). Suitable for experiments if eligible. Avoid relying on this as the only production host. |
| [SkyRainCloud Intel VPS 1](https://store.skyraincloud.in/products/intel-xeon-platinum-8269cy) | ₹649 + ₹116.82 estimated GST = ₹765.82 per month. [Ubuntu and Docker details](https://www.skyraincloud.in/services/ubuntu-vps-hosting). | First paid candidate. Store listed stock. Verify Mumbai or Noida allocation, renewal total, SMTP 587, public IPv4, hardware capacity and support before ordering. [Shared CPU fair use and renewal terms](https://www.skyraincloud.in/legal/terms-of-service) apply. Network/power SLA does not guarantee application uptime. |
| [OVHcloud VPS-2](https://www.ovhcloud.com/en-in/vps/) | [Indian catalog](https://ca.api.ovh.com/1.0/order/catalog/public/vps?ovhSubsidiary=IN), vps-2027-model2, default monthly ₹953 + ₹171.54 GST = ₹1,124.54 with standard daily backup included. Allow ₹1,191.80 if its ₹57 backup fee applies without discount. ₹810 is the prepaid 12-month base rate. | Alternative 4 vCores, 8 GB, 75 GB. Check Singapore capacity and data-location permission. 1 TB/month APAC traffic then 10 Mbps. |
| [SpeedNext Business](https://speednext.in/vps-server) | Listed renewal ₹999 + ₹179.82 assumed GST = ₹1,178.82, daily snapshots advertised. | Secondary Mumbai option. Verify renewal cart, stock and service terms independently. |

No AWS resources or credits are required. A 2 GB server fails even the measured small-load memory test. Do not extrapolate a safe 4 GB configuration from an idle footprint. Allow room for signature updates, OCR, retrieval, backup and host services. ClamAV itself [recommends 3 GiB or more](https://docs.clamav.net/Introduction.html).

## Cost model

All prices are planning figures. Verify the final invoice and applicable [GST](https://gstcouncil.gov.in/sites/default/files/2024-02/sectoral-faq-it-ite.pdf) before any order. No introductory offers, account credits, reserved terms, cloud load balancer, paid control panel or managed database assumed.

| Component | Quantity and assumption | Monthly INR |
|---|---|---:|
| Ubuntu Intel VPS 1 | One recurring month, including system disk, IP and advertised unmetered 1 Gbps port under provider fair use | 649.00 |
| Hosting GST | 18% allowance if billed separately | 116.82 |
| OS, Caddy, certificates, existing DNS service | No incremental paid features | 0.00 |
| Provider snapshots | Zero optional snapshot slots. No reliance on local snapshots. | 0.00 |
| [Backblaze B2](https://www.backblaze.com/cloud-storage/pricing) | Dedicated private encrypted backup repository. First 10 GB free if allowance is unused, downloads within 3× average monthly storage, class A/B/C operations. No account or availability assumed. | 0.00 |
| [Transactional email](https://resend.com/pricing) | Existing authorized SMTP or verified free sender within 100/day and 3,000/month. No DNS changes assumed or authorized. | 0.00 |
| Infrastructure subtotal | Conditional on these usage levels | **765.82** |
| [Gemini embedding](https://ai.google.dev/gemini-api/docs/pricing) | 1M input tokens on gemini-embedding-001 at USD 0.15, 1,536 dimensions | 17.70 |
| Generation example only | 2M text input at USD 0.25/M and 0.2M output including thinking at USD 1.50/M on Gemini 3.1 Flash-Lite | 94.40 |
| OpenAI | No fallback selected | 0.00 |
| Example total | USD conversions use ₹100/USD and an 18% tax allowance. No usage has been purchased. | **877.92** |

For 20 GB of backups charged in full at USD 6.95/TB/30 days, budget an additional ₹16.40 per 30 days including estimated tax (₹16.95 over 31 days). Egress beyond the included quota is USD 0.01/GB. Include bank fees and foreign-exchange variation before accepting any checkout. A monthly VPS can cost the whole month even for 72 hours. Confirm cancellation terms before starting. SkyRainCloud specifies at least 24 hours before renewal. Never cancel, resize, rotate away data or remove any resource without approval.

Plan limits are not a spending cap. Meter all inference attempts, including embeddings, OCR retries that reach the model, and thinking tokens. Reserve a worst-case token allowance before enqueue and before each provider call, reject over-budget calls and reconcile with provider usage. Do not infer zero embedding cost from the adapter's empty usage fields. Keep paid inference off until a verified budget guard or strictly capped provider project is available. Configure independent storage, compute and AI notifications. Use B2 usage caps, disable paid upgrades and monitor backup age. No new account, key, region or terms have been authorized.

## Native images and dependencies

Native checks on [ARM64 and x86-64 runners](https://github.com/uttkarshy/KNowledgeGPT/actions/runs/48927634712) used the production Compose topology with an isolated hostname, locally trusted Caddy certificate and Mailpit. No emulation or remote model secrets. Digests below are shortened registry index identifiers. Full pins are in the Compose and build files.

| Component | Evidence |
|---|---|
| Web | Node 24 slim 115c0283a426, both platforms. ARM64 lock entries for Next SWC 15.5.29, Sharp 0.34.5 and libvips 1.2.4. Built Next standalone and served login, privacy and deletion pages. No separate image transformation benchmark. |
| API and workers | Python 3.12 slim 5b5fe805d367. Linux aarch64 binary-only resolution against all 99 constraints matched the lock. Both native API builds, health checks, real auth, Celery worker ping and Beat schedule health passed. One worker process. |
| Native Python | asyncpg 0.32.0, bcrypt 4.0.1, greenlet 3.5.6, NumPy 2.5.5, pandas 3.1.2, Pillow 13.0.0, PyMuPDF 2.2, pgvector 0.5.1. OpenCV 4.14.0 and ONNX Runtime 1.32.0 imported on both runners. No general inference or every-format claim. |
| Database and broker | pgvector/pgvector pg16 e6d8e5e37ceb and Redis 7 Alpine 7f7d30b7fdd0. Migrated real PostgreSQL, checked vector(1536), restored a custom dump and exercised Redis through the live stack. |
| Antivirus | Pinned official cc5dfc094ba3, stable_base and latest had AMD64 manifests only. On ARM, Debian trixie-slim 8aa5a7bf5a19 runs native ClamAV 1.4.6 and FreshClam. Copy signature data only from the AMD64 image. AMD64 ran 1.5.5. Both loaded database 28196 dated 29 November. Require updated definitions before exposing uploads. |
| Documents | ClamAV INSTREAM scanned synthetic text and raster PDFs. Tesseract English and Hindi data installed. Two English image-only pages had no text layer and yielded the expected archive fact via OCR. Hindi quality and real scans remain untested. |
| Proxy and storage | Caddy 2.10 Alpine 4c6e91c6ed0e verified TLS with a private CA and passed the signed PUT URL unchanged. Original MinIO and mc were built natively from pinned sources using Go 1.26 and Alpine 3.23. [MinIO](https://github.com/minio/minio) and [mc](https://github.com/minio/mc) are archived. Keep that path for comparison. |

## What the hardware tests established

[Constrained run](https://github.com/uttkarshy/KNowledgeGPT/actions/runs/48928599644) on [6c6bf40](https://github.com/uttkarshy/KNowledgeGPT/commit/6c6bf409690c2faf7829c7c1c51d35056cdcadfc). The workflow used standard native Linux runners and a shared cgroup for the running stack, including Mailpit. The limit was two CPU equivalents (200000/100000), 6 GiB (6442450944 bytes) and no swap. The host OS and image builds were outside this limit. This is a short compatibility test on shared CI hardware.

| Metric | [AMD64 job](https://github.com/uttkarshy/KNowledgeGPT/actions/runs/48928599644/job/150485046305) | [ARM64 job](https://github.com/uttkarshy/KNowledgeGPT/actions/runs/48928599644/job/150485046556) |
|---|---:|---:|
| Peak cgroup memory from memory.peak | 2,245 MiB | 2,238 MiB |
| Sampled peak less inactive file cache | 2,108 MiB | 2,071 MiB |
| Whole runner sampled peak in use | 3,405 MiB | 3,611 MiB |
| OOM / OOM kills | 0 / 0 | 0 / 0 |
| Two-page text extraction | 1.087 s | 0.436 s |
| Two-page scan-only OCR | 2.637 s | 2.240 s |
| Root disk change, before build to end | +6,845 MiB | +6,736 MiB |
| Peak sampled disk increase from end of build | +1,876 MiB | +1,608 MiB |
| Sum of nine distinct stack image sizes | 4.00 GB | 3.89 GB |
| Six local volumes at end | 251.4 MB | 234.3 MB |

The disk delta includes build cache and runner activity. Docker image sizes can share layers. Do not add these figures together. The first MinIO reference run sampled 2,441 MiB (AMD64) and 2,460 MiB (ARM64) in running containers, using a different measurement method. The follow-up run corrected an ARM overlay ordering mistake and volume ownership before taking measurements.

Verified on each constrained runner:

- Two signups and logins. Mailpit captured two local SMTP messages and both verification links worked. HTTPS login, health, privacy and account deletion pages returned 200. The admin route returned 404.
- A two-page raster PDF without embedded text went through the unchanged signed HTTPS URL using Caddy's private CA. Private object readback was byte-identical and the app returned an estimate. Anonymous GET, listing the bucket and reading outside the allowed prefix returned 403. A second user was denied the first user's KB, document status, chat messages and confirmation.
- Real ClamAV and native extraction ran directly against both PDFs. No worker indexing request was sent. A document row was deleted inside an uncommitted transaction with its object reference detached, then restored by rollback. No original object was deleted.
- A 41,341-byte custom database dump and an 89,470-byte PDF were encrypted with AES-256-GCM, saved on the same ephemeral runner, decrypted, and restored into a fresh database and a second bucket. The reference and SHA-256 matched. The CI in-memory key is suitable only for synthetic testing.

Still open: an authorized persistent host, live provider credentials and quotas, actual inbox delivery, production certificates, live embeddings, citations, isolation of indexed vectors, permanent deletion with consent, encrypted off-host recovery, recovery time, sustained load, mobile data, production hostname and Play gates. No production certification follows from a short runner pass.

## Security and storage

For a new project only, select [SeaweedFS 4.57](https://github.com/seaweedfs/seaweedfs/releases/tag/4.57) using the private S3 overlay. Its pinned image ac75168c58bd has both platform manifests. Source documents are private. The application has read/write permission under its own bucket's uploads prefix. No shared root credentials in the API, anonymous reads or bucket listing. The internal S3 proxy retains the original service name. SeaweedFS runs as UID 10001 with other listeners on loopback, the admin UI disabled, and credentials written into tmpfs. The persistent volume is separate from MinIO. Never mount a previous provider's data, point at an old endpoint or reuse another project's volumes.

- Use a dedicated VPS, MFA on control panels, temporary operator access and keys restricted to approved source IPs. Restrict IPv4 and IPv6. During setup allow only the test operator. Only Caddy may expose public 80/443 for an approved hostname. Do not publish database, broker, scanner, object control plane, docs, deep health or admin routes. Verify the firewall from outside, including IPv6.
- Keep environment files outside Git, mode 0600. Separate database, signing, scoped storage, backup, SMTP and model credentials. Do not log resolved configuration, command-line credentials, raw request URLs or signed queries. Use low-privilege app credentials and encrypted persistent storage. Test TLS renewal and host reboots.
- Use one Gunicorn worker, one Celery execution slot, one Beat scheduler and 1,536-dimensional Gemini vectors. Keep 5 MB, 20 pages, 5 documents/user, 4 uploads/user/day and 8 globally, 4 chat requests/user/minute, 10/user/day and 25 globally. No open registration until the controlled signup test. Exercise busy and failure cases before raising limits.
- Update scanner definitions with FreshClam. A short CI test can verify scanning using older bundled definitions. For a real release, require the running daemon's database age to pass the proposed 72-hour check. Run the check regularly and suspend uploads if it fails. The startup check runs once after boot. Schedule recurring checks independently. Keep external access restricted throughout. Test signature reload under load.
- Set bounded Docker logs and monitor available memory, memory pressure, worker restarts, oldest queue item, CPU steal, disk and inode headroom, scanner freshness, HTTPS expiry, SMTP failures and backup age. Initial targets are ≥20% working memory margin under sustained load, no OOM events or sustained swap, ≥12 GB free after loading a rollback release, and no unexplained job failures. Prefer prebuilt audited images to compiling on the serving host.

## Backups and migration

1. Confirm project, account, region, spending limit, encrypted storage, invoice, off-site jurisdiction, maintenance terms and staging hostname. Use a separate staging name only after its own authorization. No changes to the apex, other projects, legacy AWS or production DNS.
2. Use a fresh project, database and bucket with synthetic documents only. On a new host use the audited image tags and digests. Build for the correct architecture and frontend hostname. The staging API base is embedded at Next.js build time. Keep the original integration branch intact. Example for approved staging with all images preloaded and a private host-only environment file:

```sh
KG_STORE=seaweedfs KG_IMAGES=preloaded deploy/single-host/start.sh fresh kg-stage /secure/kg-stage.env
```

3. Check the daemon signature age and, only with an approved account, both model IDs via the in-container command below. Confirm price, paid-data terms, quota and project billing independently before inference. Run the existing smoke script twice against the staging stack, first normally and then with the raster switch after registration throttling resets. These are backend container commands. Do not use the internal transport override. The worker normally disposes of successful temporary uploads, so agree on synthetic-data disposal and retention before full processing.

```sh
python /opt/knowledgegpt-scripts/verify_release.py --models
python /opt/knowledgegpt-scripts/smoke_test.py --verify-database
python /opt/knowledgegpt-scripts/smoke_test.py --verify-database --scan-only
```

4. Prove real mail delivery and verification, cited answers with page/chunk IDs, out-of-scope refusal, cross-tenant vector isolation and persistence. With approval, test complete synthetic document and account erasure including objects, derived data, sessions and restored backups. No one-day object expiry rule. The existing worker discards temporary originals after successful indexing. Confirm the retention and deletion policy, including failed uploads and backup handling, before accepting real documents.
5. For an initial daily backup window, pause writes briefly and drain workers. Capture a consistent custom PostgreSQL dump, schema version and manifest of still-required encrypted objects and checksums. Include approved release manifests and configuration recovery instructions. Preserve durable job state or reconcile from the database without replaying stale tasks. Encrypt before transmission to an independent private repository with a restricted writer. Hold recovery keys separately and protect copies from host-side deletion. Verify uploads and restore to a separate empty environment, compare counts, references, hashes and retrieval results, and rehearse monthly. Proposed RPO 24 hours and RTO 4 hours are targets until measured. Start with seven daily and four weekly restore points only after retention approval. Monitor used bytes and version growth, alert at 7 GB, escalate before 9 GB and never silently expire a copy or omit a backup.
6. Run at least 72 hours on the actual host across a reboot, signature refresh, 20-page scans, concurrent questions, a backup and a restore. Measure peak memory, disk growth, queue latency, OCR times and costs. Test over mobile data with the original signed public HTTPS URL, full processing and citations. CI does not prove this. If headroom or reliability fails, report evidence before any resize or alternative purchase.
7. Obtain a go/no-go after an isolated restore and a proven rollback. Freeze writes for promotion. Keep a known-good release from the new environment, compatible schema, encrypted pre-cutover backup and tested rollback instructions. If a separate host is required for rollback, request authorization and cost it first. On failure halt writes, reconcile new records, switch to the known-good release or recovered new-account host, then retest. Never redirect traffic back to the old AWS host. If no good target exists, keep cutover blocked.
8. Only after explicit approval change the KnowledgeGPT DNS record. Verify public web, API, uploads, privacy and deletion links. Build a downloadable preview for the existing package com.utkarshlabs.knowledgegpt, check Android on a phone, then verify the highest existing version code across tracks and the upload certificate against the existing EAS project before any signed AAB. Capture new screenshots from the submission build. No signing reset, duplicate listing, upload or publication.
9. At trial end inventory the VPS and its IP, disks, volumes, optional snapshots, backup repository and versions, keys, SMTP and provider accounts, logs, staging records and billing alerts. Stopping a recurring VPS may leave the full renewal payable. Backups, storage and API usage can bill independently. Removing the VPS can destroy its DB, objects, queue and local certificates. Removing backups or their keys can eliminate recovery. Decide retention and get explicit approval before cancellation or deletion.
