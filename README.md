# grafana-dashboards

Grafana-native dashboard JSON (plus an example file-provisioning provider) for
the homelab Grafana stack.

This repository holds **content**. Deployment stays in
[`dryvist/ansible-proxmox-apps`](https://github.com/dryvist/ansible-proxmox-apps)
(`roles/grafana_stack`), which fetches these files at a pinned git SHA.

Grafana's unit here is a **dashboard** (exported JSON with a stable `uid`), not
an App plugin and not a pack.

## Installation

Clone this repository, or reference a pinned commit SHA of it from a
consumer's automation (`roles/grafana_stack` in `ansible-proxmox-apps` does
this today).

## Usage

Load a file from `dashboards/` into Grafana's file-based dashboard
provisioner, or import it through Grafana's UI/HTTP API. The `provisioning/`
directory holds an example provider config for the file-based path.

Alert rules live in `provisioning/alerting/` as Grafana unified-alerting
provisioning files. A consumer copies those files into Grafana's
`provisioning/alerting` directory from the same pinned release.

`critical-slack-contact-point.yml` provisions the critical Slack receivers and
their shared templates together, including short hostnames, recovered hosts,
and per-alert links. `notification-policies.yml` separately routes critical
alerts by rule with a four-hour repeat, while warning and info alerts use the
root route, grouped per rule and sent as one webhook payload.

## Dashboards

| File | `uid` (must equal the filename stem) |
| --- | --- |
| `dashboards/agents/ai-agent-traffic.json` | `ai-agent-traffic` |
| `dashboards/llm/ai-cents-meter.json` | `ai-cents-meter` |
| `dashboards/llm/ai-token-offload.json` | `ai-token-offload` |
| `dashboards/llm/ai-token-flow.json` | `ai-token-flow` |
| `dashboards/llm/ai-usage.json` | `ai-usage` |
| `dashboards/agents/claude-code-metrics.json` | `claude-code-metrics` |
| `dashboards/agents/claude-cache-economics.json` | `claude-cache-economics` |
| `dashboards/agents/claude-context-bloat.json` | `claude-context-bloat` |
| `dashboards/agents/claude-subagents-tools.json` | `claude-subagents-tools` |
| `dashboards/agents/claude-subscription-burn.json` | `claude-subscription-burn` |
| `dashboards/proxmox/disk-io-top-writers.json` | `disk-io-top-writers` |
| `dashboards/hermes/hindsight-api-service.json` | `hindsight-api-service` |
| `dashboards/hermes/hindsight-llm.json` | `hindsight-llm` |
| `dashboards/hermes/hindsight-operations.json` | `hindsight-operations` |
| `dashboards/cicd/github-ci-runners.json` | `github-ci-runners` |
| `dashboards/llm/gpu-hardware.json` | `gpu-hardware` |
| `dashboards/llm/gpu-wall-polystat.json` | `gpu-wall-polystat` |
| [LiteLLM metrics][all-metrics] | `litellm-all-prometheus-metrics` |
| `dashboards/llm/litellm-genai-otel.json` | `litellm-genai-otel` |
| `dashboards/llm/litellm-prod-v2.json` | `litellm-prod-v2` |
| `dashboards/llm/llm-serving-4080.json` | `llm-serving-4080` |
| `dashboards/llm/model-residency-memory.json` | `model-residency-memory` |
| `dashboards/llm/model-serving-slot-utilization.json` | `model-serving-slot-utilization` |
| [llm-serving-benchmarks.json][bench] | `llm-serving-benchmarks` |
| [Local inference load proof][load-proof] | `local-inference-load-proof` |
| `dashboards/llm/local-llm-kpi-trends.json` | `local-llm-kpi-trends` |
| `dashboards/llm/local-llm-scoreboard.json` | `local-llm-scoreboard` |
| `dashboards/llm/local-llm-utilisation.json` | `local-llm-utilisation` |
| `dashboards/observability/homelab-overview.json` | `homelab-overview` |
| `dashboards/storage/storage-capacity.json` | `storage-capacity` |
| `dashboards/workstation/macos-ui-stalls.json` | `macos-ui-stalls` |
| [Model picker][model-picker] | `model-quality-speed-cost` |
| [Hermes cron jobs][hermes-cron-jobs] | `hermes-cron-jobs` |
| `dashboards/database/pgbackrest-backups.json` ([dashboard guide][pgbackrest-backups]) | `pgbackrest-backups` |
| `dashboards/database/postgres-resilience.json` | `postgres-resilience` |
| `dashboards/observability/telemetry-health.json` | `telemetry-health` |

[model-picker]: dashboards/llm/model-quality-speed-cost.json
[all-metrics]: dashboards/llm/litellm-all-prometheus-metrics.json
[hermes-cron-jobs]: docs/hermes-cron-jobs.md
[pgbackrest-backups]: docs/pgbackrest-backups.md

[bench]: dashboards/llm/llm-serving-benchmarks.json
[load-proof]: dashboards/llm/local-inference-load-proof.json

Local inference load proof combines slot duty per accelerator, request and
failure totals by consuming key, agent queue share at or under 1 second with
request counts, and engine queue depth. Select a 15m, 1h, 4h (default), or 24h
window. Accelerator and tier choices come from metric labels. Key totals include
all router traffic; engine queues follow the dashboard time range.

Community dashboards (Node Exporter, Blackbox, Traefik) are still fetched from
grafana.com by ID and revision inside the Ansible role. They do not live here.

The three `hindsight-*` dashboards are vendored unmodified from
`vectorize-io/hindsight`'s own repository (`monitoring/grafana/dashboards/`,
pinned tag `v0.10.1`) — that project does not publish a grafana.com ID, so
they live here instead of in the Ansible role's by-ID fetch list.

## Validate

`scripts/validate_dashboards.sh` checks every file's JSON validity and its
`uid`-equals-filename convention; CI (`Validate Dashboards`) runs it on every
pull request. Run it locally with:

```bash
scripts/validate_dashboards.sh
```

## License

Apache License, Version 2.0 (see `LICENSE`). The vendored `hindsight-*`
dashboards keep their original MIT license — see `NOTICE`.
