# Synthetic acceptance evidence · 14 December 2026

**Live Gemini requests, 0.** No real provider credential was used. No live authentication, account-specific quota, model response quality or production capacity has been established. Stop before live execution until the environment and default-branch conditions in the [review and runbook](README.md) are satisfied.

[Fixture jobs, 2 passed](https://github.com/uttkarshy/KNowledgeGPT/actions/runs/49218950471) at 07258fa and [SDK rehearsals, 4 passed](https://github.com/uttkarshy/KNowledgeGPT/actions/runs/49219226214) at a8596af. The manual workflow pins a8596af. The difference between these implementations is limited to the simulated workflow, key transport syntax and matching offline tests. The fixture source is unchanged.

| Job | Cap GiB | Cgroup peak bytes | Peak MiB | Seconds | Sampled disk growth after build MiB |
| --- | ---: | ---: | ---: | ---: | ---: |
| [ClamAV and OCR](https://github.com/uttkarshy/KNowledgeGPT/actions/runs/49218950471/job/151415853970) | 3 | 2346434560 | 2237.7 | 2.310 | 1875 |
| [ClamAV and OCR](https://github.com/uttkarshy/KNowledgeGPT/actions/runs/49218950471/job/151415854307) | 6 | 2358394880 | 2249.1 | 2.413 | 1876 |
| [Text](https://github.com/uttkarshy/KNowledgeGPT/actions/runs/49219226214/job/151416748527) | 3 | 2448949248 | 2335.5 | 2.01 | 1876 |
| [Scan](https://github.com/uttkarshy/KNowledgeGPT/actions/runs/49219226214/job/151416748584) | 3 | 2329530368 | 2221.6 | 4.02 | 1876 |
| [Text](https://github.com/uttkarshy/KNowledgeGPT/actions/runs/49219226214/job/151416748531) | 6 | 2415128576 | 2303.2 | 2.01 | 1876 |
| [Scan](https://github.com/uttkarshy/KNowledgeGPT/actions/runs/49219226214/job/151416748148) | 6 | 2333384704 | 2225.3 | 2.01 | 1876 |

The first two rows time extraction with OCR on both raster-only pages. Antivirus runs before that timer. The other rows time confirmation through indexing, including the Celery queue and two-second polling. Time resolution, shared runner performance and file cache vary. A single observation cannot establish a speed advantage. All jobs used two CPUs worth of quota, one worker, a shared cgroup v2 memory limit, no swap and zero OOM kills. The kernel peak includes file cache and startup. Builds and host overhead are outside the cap. One 6 GiB text run increased root filesystem use by 6,844 MiB from before the build through completion. Changed filesystems, caches and temporary pulls affect these measurements. These are small two-page fixtures, with no concurrency or sustained load.

## What passed

- Both fixture jobs generated two accounts, delivered and consumed verification links in Mailpit, checked private TLS and an unmodified signed PUT, scanned both PDF types, denied cross-account requests, restored encrypted Postgres data and a matching private PDF to a separate database and bucket, and exercised real deletion.
- All four rehearsal jobs used the application's pinned Google SDK and an isolated simulator. Each job made 11 simulated requests comprising 2 metadata, 7 embedding and 2 streamed generation requests. Eight texts were embedded per job. The four jobs made 44 local requests in total. The relay could not reach Google in this configuration.
- The existing worker indexed the two pages and the database stored normalized 1,536-dimensional simulated vectors. Answers and page 1 and 2 citations matched source chunks and excerpts. Empty-tenant retrieval and out-of-scope rejection passed with simulated vectors. AES-256-GCM database restore reproduced the document, vector, message and citation digests. Tests confirmed that ordinary users cannot erase a foreign document or account.
- All six jobs observed the deleted document returning 404 on the first poll. A deleted user's bearer session returned 200 immediately after the admin endpoint returned 204, then 401 on the second poll after a 100 ms delay. The second account remained valid. Verify commit timing before production. The test performs an explicit document deletion followed by admin account deletion, so account-only erasure of pending objects is still unverified.
- Final job logs were screened for signed query fields, credential headers, verification tokens and key assignments. No matching lines were found. An earlier checkout action printed a masked Git authentication header. The final workflows fetch the public source anonymously. No test artifacts or container logs are uploaded.

## Review and remaining checks

Eight relay policy tests passed with simulated input. Four local workflow tests cover guards, secret references and injection. An isolated evaluation of the preflight refused the current unsafe settings. No live dispatch was attempted. Run the local checks from the repository root on a trusted checkout with Python and PyYAML.

```sh
python3 -I -S -B deploy/acceptance/tests/test_gate.py
python3 -B deploy/acceptance/tests/test_workflow.py
```

Remaining work includes actual Free Tier authentication, both real PDF and RAG cases, a representative sustained load, external mail, recovery from independent storage with a separately protected key, Android over mobile data and HTTPS staging. Production deployment and Play release remain separate decisions.
