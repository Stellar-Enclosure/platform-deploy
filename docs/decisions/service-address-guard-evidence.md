# Original-destination guard qualification

| Gate | Current evidence | State |
| --- | --- | --- |
| Source decision contract | The native C test exercises the same identity, lease, destination and peer comparisons used by the candidate. The binding schema and required cases are checked locally. | Source verified |
| Off-target BPF compile | Homebrew Clang 22.1.8 compiled little-endian BPF ELF with five LSM sections and BTF metadata against the upstream AArch64 development header `c32912840154a82205530cd6d498b346ac73a6d1` and libbpf v1.5.0 headers. Inputs lived in a disposable build directory. | Object format verified |
| Target kernel and BPF | Each approved node must supply kernel, boot ID, BTF hash, tool versions and the program/map/link inventory. The candidate must pass the verifier and attach to all required hooks in the selected isolated scope. | Unexecuted |
| Cilium ordering and placement | Confirm exact Cilium version, socket-LB configuration, listener redirection and the original address at the LSM hook. Compare stable Service, version Service, Pod IP and alias requests from the same authorized identity on same and different nodes. | Unexecuted |
| Unsupported paths and isolation | Prove address normalization, supported syscall behavior and test scope. Deny or disable any unsupported API. Test node isolation and termination of existing traffic when the guard or peer fails. | Unexecuted |
| Release prerequisites | Use the exact staging target, approved release and undisputed outcome for every required case. Ownership of a production loader, scope lifecycle, quarantine release and health fencing remains an independent implementation and qualification obligation. | Ineligible |

The source starts with an empty supported-profile list. Follow the [candidate runbook](../../experiments/service-address-guard/README.md) for private build and evidence requirements. The byte hash of a candidate object identifies the object and cannot supply deployment evidence. Retain the existing quarantine decision while a source, binding, kernel, scope or runtime prerequisite is unresolved.

Staging evidence must identify the tested Cilium and kernel mode and bind every observed result to the node UID, boot ID, candidate object hash, Pod UID, Service UID, policy epoch and lease. Require positive and negative application outcomes, the host and Cilium decisions, and enforced isolation after failure. The runtime binding and policy are operator-owned, and neither workload identity strings nor a workload-owned label authorizes activation.
