# Mumbai trial decision, 11 December 2026

The monthly AWS ceiling is ₹1,500. No promotional credits are available. With the quoted plans, an always-on single-host launch exceeds that ceiling. An existing, authorized Docker host is the next candidate for real-provider acceptance and capacity measurements. A short AWS trial requires its own spending limit and separate approval.

## Estimated AWS infrastructure

Planning exchange rate ₹95/USD, 18% Indian GST, a 72-hour trial or 730-hour EC2 comparison month. Lightsail monthly estimates budget the published maximum. Each estimate includes 10 GB of billable snapshot data at $0.05/GB-month, held only for the indicated period. Snapshot sizes reflect used/changed blocks. All figures are rounded. An archive kept after the trial extends the bill.

| Linux x86-64, one public IPv4 | 72h host/disk/IP | 72h backup | 72h GST | 72h total | Monthly host/disk/IP | Monthly backup | Monthly GST | Monthly total |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Lightsail, 4 GB / 80 GB SSD | ₹221 | ₹5 | ₹41 | ₹266 | ₹2,280 | ₹48 | ₹419 | ₹2,746 |
| Lightsail, 8 GB / 160 GB SSD | ₹404 | ₹5 | ₹74 | ₹483 | ₹4,180 | ₹48 | ₹761 | ₹4,988 |
| EC2 t3.medium, 4 GiB / 80 GB gp3 | ₹409 | ₹5 | ₹74 | ₹488 | ₹4,147 | ₹48 | ₹755 | ₹4,949 |

AWS’s Mumbai public price list quotes $0.03225/h and $0.05913/h for the Lightsail plans, capped at $24 and $44/month. EC2 Linux shared on-demand is $0.0448/h, gp3 $0.0912/GB-month at baseline performance, and public IPv4 $0.005/h. The EC2 monthly components are $32.704 compute, $7.296 disk and $3.65 address. Choose T3 Standard for a cost-sensitive test and measure throttling. Unlimited surplus CPU adds $0.05/vCPU-hour (about ₹5.61 with GST). No paid managed database, cache, load balancer, NAT gateway or container control plane is in the estimate.

[Lightsail pricing](https://aws.amazon.com/lightsail/pricing/) · [Mumbai Lightsail price file](https://pricing.us-east-1.amazonaws.com/offers/v1.0/aws/AmazonLightsail/current/ap-south-1/index.json) · [Mumbai EC2 and EBS price file](https://pricing.us-east-1.amazonaws.com/offers/v1.0/aws/AmazonEC2/current/ap-south-1/index.csv) · [EC2 pricing](https://aws.amazon.com/ec2/pricing/on-demand/) · [IPv4 pricing](https://aws.amazon.com/vpc/pricing/) · [GST](https://aws.amazon.com/tax-help/india/)

## Variable bills and alerts

- Egress estimate ₹0 for the synthetic run inside allowances. The 4/8 GB Lightsail Mumbai plans include 2/2.5 TB monthly transfer respectively; inbound and outbound usage count, and excess chargeable outbound is $0.13/GB. EC2's 100 GB monthly Internet egress allowance is shared across eligible AWS usage; Mumbai's first paid tier is roughly $0.1093/GB. See [Lightsail transfer](https://docs.aws.amazon.com/lightsail/latest/userguide/amazon-lightsail-faq-data-transfer-allowance.html) and [EC2 transfer pricing](https://aws.amazon.com/ec2/pricing/on-demand/).
- MinIO uses the included instance disk. An additional encrypted copy to an approved existing off-instance destination adds ₹0 in AWS storage under that assumption; network fees may apply. Check space, access and retention before relying on that destination. Another restore instance, more snapshot bytes, or paid remote storage requires a revised allowance.
- Use an existing verified SMTP service if available. Its contracted tariff applies. For comparison, 20 SES outbound emails are about ₹0.22 including 18% GST; 1,000 are about ₹11.21, excluding attachments and optional features. This estimate does not authorize SES or assume sandbox removal. See [SES pricing](https://aws.amazon.com/ses/pricing/).
- Gemini and OpenAI are separate from AWS. Illustrative paid Gemini 3.1 Flash-Lite at $0.25/M input and $1.50/M output, and gemini-embedding-001 at $0.15/M embedding input: 50k input + 10k output + 25k embedding tokens is about ₹2.97 before provider tax. Ten such batches are about ₹29.69. Include billed thinking tokens and retries. Actual account access, generation model and quotas require verification. OpenAI is disabled, estimated ₹0. No college quota or free credits are assumed. See [Gemini pricing](https://ai.google.dev/gemini-api/docs/pricing/).
- Existing DNS management and automatic HTTPS are assumed. No new hosted zone or paid certificate. Set account-level actual AWS Budget alerts at 50%, 80% and 100% and forecast alerts at 80%/100% of the approved monthly ceiling where supported. Include taxes and exclude credits when comparing against the ceiling; convert thresholds to the billing currency. Track the 72-hour budget separately from month-to-date spending and inspect live resource hours. Forecasts need enough billing history (roughly five weeks); billing updates can lag. Alerts do not enforce a hard cap. See [AWS Budgets](https://aws.amazon.com/aws-cost-management/aws-budgets/pricing/).

## End of the trial

Obtain owner approval for each planned deletion after showing resource IDs, current cost, backup status and recovery implications. Closing a test window does not authorize destruction.

| Item | Decision and billing effect |
|---|---|
| Lightsail instance and OS disk | Stopped instances continue billing. Approved deletion ends the instance charge and loses internal Docker volumes, files and local logs. Automatic instance snapshots are removed with the instance. Preserve an approved manual copy or verified off-instance backup first. |
| EC2 alternative | Stop ends compute charges, while provisioned EBS and retained public IPv4 continue billing. On approved termination inspect DeleteOnTermination for each volume, release the dedicated address and review any residual volume. Deleting the last copy loses the associated data. |
| Static address and firewall | A Lightsail attached static IPv4 is included. An unattached one can bill $0.005/h after the grace period. Release only the dedicated trial address after checking DNS. Review temporary SSH rules, security groups and instance access; avoid shared networking changes. |
| Postgres, Redis and MinIO volumes | The database holds synthetic users, credits, chunks, vectors and chats; MinIO holds remaining originals or pending uploads. Redis contains queued work. Recovering a Git commit cannot restore these. ClamAV signatures and caches can be rebuilt. Caddy volumes contain certificate state. |
| Backups and restore copies | Manual snapshots, retained EBS volumes, paid archive destinations and any temporary restore host continue to incur their respective charges. Keep the tested encrypted backup and decryption path until the owner selects retention. Removing all copies makes data loss permanent. |
| DNS, credentials and alerts | Remove or repoint only the trial DNS record after approval. Preserve the apex, unrelated records and projects. Review host keys, temporary role assignments, SMTP/provider credentials and trial budgets; retain the monthly budget if the account continues. Check live resources immediately and delayed billing again after teardown. No other paid service is assumed. |

[Stopped Lightsail billing](https://docs.aws.amazon.com/lightsail/latest/userguide/amazon-lightsail-frequently-asked-questions-faq-billing-and-account-management.html) · [Lightsail deletion effects](https://docs.aws.amazon.com/lightsail/latest/userguide/delete-an-amazon-lightsail-instance.html)
