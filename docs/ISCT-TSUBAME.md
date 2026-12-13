# Using Job Manager on ISCT TSUBAME 4.0

[日本語版 (Japanese)](ISCT-TSUBAME-JP.md)

[TSUBAME 4.0](https://www.t4.cii.isct.ac.jp/) at the Institute of Science Tokyo (ISCT) uses **Altair Grid Engine (UGE / AGE 2023.1.1, version 8.8.1)** (`qsub`, `qstat`, `qdel`). Job Manager supports it with the built-in **SGE / UGE** scheduler and no code changes, as long as the host profile and presets are configured for TSUBAME's resource flags and login-node policies.

> **Verification note (as of 2026-12-13):** Verified end-to-end on TSUBAME 4.0 (`AGE 2023.1.1 (8.8.1)`) with a free trial job (`-g` omitted, `#$ -l cpu_4=1`, `h_rt=0:02:00`, `echo hello`): `submit_job` (`qsub` + job ID parsing), `poll_host` (`qstat -u "$USER"` + `.moleditpy_rc` → `DONE`, `rc=0`), and `tail_log` all succeeded on a compute node. Paid group runs (`-g <group>`) and large multi-file/GPU workflows have not been exhaustively tested yet, so check **Script preview** before your first production run.

## 1. SSH configuration

Set up SSH key authentication for TSUBAME 4.0 in `~/.ssh/config` (following the official TSUBAME 4.0 User's Guide) so that `ssh tsubame` connects without a password prompt.

## 2. Host profile

You can import the ready-made template [docs/examples/isct-tsubame.pmejhst](examples/isct-tsubame.pmejhst) via **Extensions → Job Manager → Job Monitor → Hosts... → Import...** (it asks for your `TSUBAME group` once and adds both the host and starter presets), or configure the host manually:

| Field | Recommended value | Notes |
|---|---|---|
| Backend | **OpenSSH** | Uses your `~/.ssh/config` and SSH agent directly |
| Hostname | `tsubame` | Or whichever `Host` alias you defined in `~/.ssh/config` |
| Username | *(leave empty)* | Inherited from `~/.ssh/config` |
| Scheduler | **SGE / UGE** | Uses `qsub`, `qstat -u "$USER"`, `qdel`, and `#$ -hold_jid` |
| Remote root | `~/work` or `/gs/bs/<group>/<user>/moleditpy_jobs` | Home directory quota is small; use `~/work` (symlinked to `/work/...`) or group storage for larger runs |
| Load login profile | **On** | Ensures `module` and environment initialization work on compute nodes |
| Submit options | `-g <tsubame-group>` | Required for paid runs (`qsub -g <group> <script>`); leave empty only for a free trial run (`h_rt <= 0:03:00`) |
| Sample load and memory in the Host Monitor | **Off** | **Important:** avoids periodic CPU/memory probes against shared login nodes (especially if your global Host Monitor interval is a few seconds); the Host Monitor card still lists your jobs |
| Poll jobs every | `180`–`300 s` | **Important:** set this per-host rather than leaving it on `global setting` (`0`) if your global poll interval is shorter than `120 s`, to avoid high-frequency `qstat` queries |

Click **Test Connection** to verify SSH connectivity.

## 3. Submission preset & resources

In **New Job...** (and saved presets for this host):

| Field | Recommended value | Why |
|---|---|---|
| Extra directives | `#$ -l cpu_4=1` (or `cpu_8=1`, `node_q=1`, `node_f=1`, etc.) | **Required** (unless passed in **Submit options**): TSUBAME 4.0 allocates CPU/GPU resources via resource types rather than generic SGE parallel environments |
| Walltime | e.g. `00:01:00` (trial) / `1:00:00` (paid) | **Required** (unless `-l h_rt=...` is passed in **Submit options**): emits `#$ -l h_rt=...`. Omitting it fails with `Job is rejected. h_rt must be specified.` (trial limit: 3 minutes; normal queue limit: 24 hours) |
| Memory | *(leave empty)* | **Important:** filling Memory emits `#$ -l h_vmem=...`, which conflicts with TSUBAME's fixed resource-type allocations. Also keep **Read CPUs and memory from the input file** unchecked so Memory is not filled automatically |
| Account | *(leave empty)* | **Important:** filling Account emits `#$ -A ...`; TSUBAME expects `-g <group>` in **Submit options** instead |
| Queue | *(leave empty unless needed)* | Standard TSUBAME jobs select resources via `-l <resource_type>=<count>` |
| Modules / Pre-commands | e.g. `module load ...` | Loaded inside the compute-node job script before your calculation command |

### Two ways to specify resources and walltime

TSUBAME 4.0 requires **both** a resource type (`-l cpu_4=1`, etc.) and `h_rt`. Either form works:

- **Option A — Separate fields (script directives):** set **Walltime** (e.g. `1:00:00`), **Extra directives** (`#$ -l cpu_4=1`), and **Submit options** (`-g tga-example`, or empty for a free trial run).
- **Option B — All in Submit options (`qsub` flags):** leave **Walltime** and **Extra directives** empty and put `-g tga-example -l cpu_4=1 -l h_rt=01:00:00` (or `-l cpu_4=1 -l h_rt=00:01:00` for a free trial run) directly in **Submit options**.

### Example generated submission (Option A)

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

Only a minimal free trial job has been verified end-to-end on TSUBAME 4.0 so far. If you run into a bug or unexpected behavior (such as paid-group submission, `qstat` state detection, or submission script issues), please open an issue at [HiroYokoyama/moleditpy_job_manager/issues](https://github.com/HiroYokoyama/moleditpy_job_manager/issues) with the sanitized **Script preview** and any error output.

## See also

- [Scheduling and monitoring](SCHEDULING.md)
- [Standard workflow](WORKFLOW.md)
- [Local API](API.md)
