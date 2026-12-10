# Run one TEST_ONLY signer operation on Windows

Use PowerShell with a disposable Ubuntu 24.04 WSL2 distribution. The native signer uses Linux process identities, file locks and a fresh `swtpm` Unix socket. The recovery command also runs directly on Windows with Python 3.12+ and `cryptography==46.0.4`. No physical TPM, device passthrough, persistent signer key or Windows security configuration is needed.

## Prepare the existing simulator

From PowerShell open the disposable distribution with `wsl -d Ubuntu-24.04`. Use a full checkout of the PR in the Linux filesystem. Commands below assume it is at `~/Ario`. The bridge requires Go 1.23 or later on PATH. The distro packages provide Python, Ed25519, OpenSSL and the TPM simulator tools.

```bash
sudo apt-get update
sudo apt-get install -y python3-cryptography openssl swtpm swtpm-tools tpm2-tools
cd ~/Ario/implementation/research/r22_30_integrated_signer
go version
(cd bridge && GOWORK=off GOPROXY=off go build -o ../ario2230-bridge .)
```

## Run and release a review receipt

```bash
sudo /usr/bin/python3 -B candidate.py run "$HOME/ario-candidate-01" --bridge ./ario2230-bridge --synthetic
```

This command enrolls a fresh simulated signer using the existing disposable legacy migration receipt. It runs the actual bounded Planner and workflow over two synthetic source files. The explicit synthetic mode supplies fixture model responses. For a separately initiated local-model run in the same Linux environment, replace `--synthetic` with `--model MODEL --manifest /absolute/path/to/manifest`. The model must already be served on the Planner's default loopback endpoint. Keep model outputs local. A refusal or unresolved invocation ends the operation.

The terminal prints the review path and one approval challenge. Inspect `review.json` in a second WSL terminal with `sudo less "$HOME/ario-candidate-01/review.json"`. It contains the exact action, evidence, ballot and proposed statement. To release this one test receipt, type the displayed `APPROVE` followed by its statement digest. Any other input ends this run. To revoke while it is running, use the same checkout in the second terminal:

```bash
sudo /usr/bin/python3 -B candidate.py stop "$HOME/ario-candidate-01"
```

A successful stop is sticky. The stop and final native Sign share a lock. A late stop reports `SIGN_ALREADY_ENTERED` once an effect may have begun. If the approval prompt is still open, press Enter to close it. The run directory can be used once. Historical retries inside a committed run return the original receipt bytes. An interrupted or uncertain signer effect stays on HOLD. Preserve its directory and journal for inspection.

## Recover the evidence in a fresh process

Retain the printed `IMC_CHECKPOINT` and `EVIDENCE_SHA256` separately. The run publishes the exact receipt, authorization, floor, role pins, Planner report, ledger and ballot to five local IMC witness adapters. The final result follows a readback through a new verifier with a checkpoint-scoped grant. Use this command to recover the bytes again, including after the disposable signer process has exited:

```bash
sudo /usr/bin/python3 -B candidate.py recover "$HOME/ario-candidate-01/imc" CHECKPOINT EVIDENCE_SHA256 "$HOME/restored-evidence.json"
```

Supply the two retained values and a new destination. The command checks all six role proofs at the recorded reservation time, rebinds the three exact Planner artifacts, verifies the native receipt under the historical signer key and checks the evidence digest before writing. Success reports `AUTHENTIC_HISTORY`, `RECOVERABLE_HISTORY` and `FRESHNESS_UNKNOWN`. The raw signed signer journal is retained separately as `journal.jsonl`.

For Windows-native readback, copy the complete `imc` directory to a private local folder, keep the same two pins, and run from the signer directory in PowerShell:

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --only-binary=:all: cryptography==46.0.4
.\.venv\Scripts\python.exe -B candidate.py recover C:\ArioLab\imc CHECKPOINT EVIDENCE_SHA256 C:\ArioLab\restored-evidence.json
```

The archive's `reader.json` contains a disposable private reader capability scoped to this checkpoint. Keep the entire run private. Recovery requires the witness records and that capability. The original signer, writer, release authority and witness signing keys are unnecessary for historical readback. A failure before IMC publication and issuance of the reader capability can leave only the local signer evidence. A failed or partial checkpoint is never reported as recovered.

## Limits and provenance

All six roles, the four factor proofs, the witness services and the reader belong to one local test host. The enrollment includes a disposable legacy setup signature. An approved review adds one native receipt signature. Recovery restores evidence and grants no new signing authority. No operation changes Genesis, a real key or the production roster.

The IMC adapter comes from the existing Windows v0.3 recovery candidate labelled `a397bc6` in the project workspace. Its historical module filename is `independent_memory_recovery_v0_2.py`. The source copy used for integration had SHA-256 `bb7c8f4af5081ef0ae69ea5a8c59d206ef1db7767938274717ea3b06301e9733`. Scope is single-host recovery of a historical checkpoint. Independently retained latest-floor custody, credential activation, external AIK trust and independent decision-key custody remain open.

```text
AIK_TRUST=NOT_ESTABLISHED
ARIO_DECISION_KEY_INDEPENDENCE=NOT_ESTABLISHED
PRODUCTION_AUTHORITY=NONE
```
