# Phase20 — integration audit and software hygiene

Base: b8540e85e7d3880669efd60c4bac00dc56b567be. Scope: seven A–G integration
tracks, source/history/handoff audit, bounded read-only discovery and software checks.
No flashing, motor power, service installation, unchanged failing SDK retries, or
participant activity. Preserve historical failures and adverse research findings.

Acceptance criteria, before changes:
1. Hash and inventory all handoffs; reconcile implementation, automated/physical
   evidence, dependencies, bugs, reproducibility and remaining work per subsystem.
2. Run locked full pytest, Ruff, historical and affected replay verification; report
   skips, failures and unavailable checks explicitly, with exact commands/logs.
3. Run bounded host ASan/UBSan checks for portable firmware, including a deliberate
   sanitizer negative control; distinguish host checks from MCU/SDK/hardware evidence.
4. Modernize CI with verified immutable action references, explicit Python selection,
   least privilege, bounded jobs, and service/native checks. Do not upgrade algorithms.
5. Perform a real wall-clock software resource endurance run (at least 300 seconds);
   record duration/current RSS/FDs and scope. No sensor/power/thermal endurance claim.
6. Validate the deployment template/config without installing it. Missing Linux or
   device validation remains explicitly blocked; emit structured check/fault reports.
7. Deliver master status, traceability, complete test summary, physical checklist,
   research plan, ordered blockers, exact next hardware commands and readiness verdict.
8. Commit meaningful changes using configured human identity, no AI trailers, push
   to the existing remote; report any remote check still pending or unsuccessful.
