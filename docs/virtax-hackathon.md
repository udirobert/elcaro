# virtax Holiday Hackathon: Elcaro assessment

**Assessment complete, integration deferred (28 December 2026).**
Tributary was submitted on 26 December with its own virtax evidence.
Elcaro was not part of that submission and was not entered separately.

## What was verified

A disposable host ran a single-node virtax installation. A test machine
started, executed a command and passed a file round trip. That established
host compatibility, not containment of an Elcaro workflow. The Elcaro
adapter and end-to-end comparison were not built by the decision deadline.

## What carries forward

Network policy can restrict which destinations an agent can contact. It
cannot tell whether a request to an allowed mail service names the right
recipient. [Guard](guard.md) scans retrieved content before an agent sees
it on supported paths. Sending a message still requires separate approval.

Revisit the integration only for a concrete deployment need. Report network
enforcement, content handling and action authorization separately. There
are no Elcaro-on-virtax results to report for this event.

## Post-event direction — concrete workload selected

On 29 December 2026 a concrete post-hackathon use was selected: an
Elcaro-led guarded-agent bench for autonomous scholarly-review workloads,
with autonomous scholarly-review work as the proving ground. This is not
a hackathon entry and does not change the result above. The first synthetic
virtax slice now exists: separate agent and broker machines ran on a private
network with egress deny-all, the mock broker accepted exactly one exact-hash
invocation, direct TCP 80/443 probes stayed closed/filtered, before/after
capture points were made, a post-run fork reproduced the artifact hash, and
all machines, disks, points and the network were cleaned up. This remains a
mock/fixture result, not live model containment or credential custody.
See [guarded-agent-bench.md](guarded-agent-bench.md).
