# Using Job Manager on ISCT TSUBAME 4.0

[日本語版 (Japanese)](ISCT-TSUBAME-JP.md)

[TSUBAME 4.0](https://www.t4.cii.isct.ac.jp/) at the Institute of Science Tokyo (ISCT) uses **Altair Grid Engine (UGE / AGE 2023.1.1, version 8.8.1)** (`qsub`, `qstat`, `qdel`). Job Manager supports it with the built-in **SGE / UGE** scheduler and no code changes, as long as the host profile and presets are configured for TSUBAME's resource flags and login-node policies.

> **Verification note (as of 2026-12-13):** Scheduler availability (`AGE 2023.1.1 (8.8.1)`), default `PATH` (`qsub` / `qstat` / `qdel`), `/bin/bash`, and read-only `qstat -u "$USER"` have been verified on a TSUBAME 4.0 login node. Before submitting your first production run, check the **Script preview** tab and verify a short test job.

## 1. SSH configuration

Set up SSH key authentication for TSUBAME 4.0 in `~/.ssh/config` (following the official TSUBAME 4.0 User's Guide) so that `ssh tsubame` connects without a password prompt.

## 2. Host profile

Open **Extensions → Job Manager → Job Monitor → Hosts...** and add a host:

| Field | Recommended value | Notes |
|---|---|---|
| Backend | **OpenSSH** | Uses your `~/.ssh/config` and SSH agent directly |
| Hostname | `tsubame` | Or whichever `Host` alias you defined in `~/.ssh/config` |
| Username | *(leave empty)* | Inherited from `~/.ssh/config` |
| Scheduler | **SGE / UGE** | Uses `qsub`, `qstat -u "$USER"`, `qdel`, and `#$ -hold_jid` |
| Remote root | `/gs/bs/<group>/<user>/moleditpy_jobs` | Home directory quota is small; use group storage for larger runs |
| Load login profile | **On** | Ensures `module` and environment initialization work on compute nodes |
| Submit options | `-g <tsubame-group>` | Required by TSUBAME 4.0 (`qsub -g <group> <script>`) |
| Sample load and memory in the Host Monitor | **Off** | **Important:** avoids periodic CPU/memory probes against shared login nodes; the Host Monitor card still lists your jobs |
| Poll jobs every | `0` (global default `120 s`) or `180`–`300 s` | Keep polling at `120 s` or slower to avoid high-frequency `qstat` queries |

Click **Test Connection** to verify SSH connectivity.

## 3. Submission preset & resources

In **New Job...** (and saved presets for this host):

| Field | Recommended value | Why |
|---|---|---|
| Extra directives | `#$ -l cpu_4=1` (or `cpu_8=1`, `node_q=1`, `node_f=1`, etc.) | TSUBAME 4.0 allocates CPU/GPU resources via resource types rather than generic SGE parallel environments |
| Walltime | e.g. `1:00:00` | Emits `#$ -l h_rt=1:00:00` (normal queue limit is 24 hours) |
| Memory | *(leave empty)* | **Important:** filling Memory emits `#$ -l h_vmem=...`, which conflicts with TSUBAME's fixed resource-type allocations |
| Account | *(leave empty)* | **Important:** filling Account emits `#$ -A ...`; TSUBAME expects `-g <group>` in **Submit options** instead |
| Queue | *(leave empty unless needed)* | Standard TSUBAME jobs select resources via `-l <resource_type>=<count>` |
| Modules / Pre-commands | e.g. `module load ...` | Loaded inside the compute-node job script before your calculation command |

### Example generated submission

With `Submit options` set to `-g tga-example`, `Walltime` set to `1:00:00`, and `Extra directives` set to `#$ -l cpu_4=1`, Job Manager submits:

```bash
qsub -g tga-example job.sh
```

with a script header like:

```bash
#!/bin/bash
#$ -N my_job
#$ -o my_job.log
#$ -j y
#$ -cwd
#$ -S /bin/bash
#$ -l h_rt=1:00:00
#$ -l cpu_4=1
```

Always check the **Script preview** tab before submitting to confirm the exact directives and command.

## 4. Shared login-node & AI agent policy

TSUBAME 4.0 publishes an explicit policy for automated and AI-agent usage:

- [TSUBAME 4.0 User's Guide — 8. Use of TSUBAME by AI Agents (EN)](https://www.t4.cii.isct.ac.jp/docs/handbook.en/)
- [TSUBAME 4.0 利用の手引き — 8. AIエージェントによるTSUBAMEの利用 (JP)](https://www.t4.cii.isct.ac.jp/docs/handbook.ja/ai_policy/)

When using Job Manager (especially together with the [Local API](API.md) and AI agents):

1. **Disable Host Monitor usage sampling** (`Sample load and memory in the Host Monitor` = **Off**) on the TSUBAME host profile.
2. **Do not lower the poll interval** to seconds or tens of seconds; keep **Poll jobs every** at **120 s or slower** (polling stops automatically when no jobs are active).
3. **Use job chaining (`After`)** instead of polling loops when running dependent steps — Job Manager emits `#$ -hold_jid <id>` automatically for `SGE / UGE`.
4. **Review resource types and group billing** before submitting, and avoid uncontrolled bulk submissions from automated agents.
5. **Follow the latest TSUBAME 4.0 policy** whenever you allow an AI agent to interact with TSUBAME through Job Manager.

## Troubleshooting & bug reports

Because live job submission has not yet been tested end-to-end on TSUBAME 4.0, if you run into a bug or unexpected behavior (such as job ID parsing, `qstat` state detection, or submission script issues), please open an issue at [HiroYokoyama/moleditpy_job_manager/issues](https://github.com/HiroYokoyama/moleditpy_job_manager/issues) with the sanitized **Script preview** and any error output.

## See also

- [Scheduling and monitoring](SCHEDULING.md)
- [Standard workflow](WORKFLOW.md)
- [Local API](API.md)
