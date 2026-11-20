# Original-destination guard candidate

This experiment evaluates whether a dedicated staging workload can be restricted to its approved Service front before Cilium rewrites the socket destination. The release prerequisites and Cilium quarantine remain active until independent target evidence proves enforcement and failure isolation.

## Candidate boundaries

The candidate is a Linux BPF LSM object. It is scoped to one dedicated synthetic client Pod's cgroup subtree. A trusted operator selects the immutable Pod UID, cgroup v2 ancestor ID and level, workload class and incarnation before loading. The candidate maps and hooks have no access from the workload. A newly created Pod or recreated cgroup requires a new scope. The supported-profile list starts empty. The candidate has no deployment, loader, watchdog, or automatic quarantine release.

The normal `connect` path in Linux v6.12 calls the security hook before the protocol connect operation. `socket_connect` evaluates the original socket address and exact TCP or UDP port. It admits a stable front, the approved DNS resolver, or a separately inventoried infrastructure dependency only when a matching rule exists in the active policy epoch. IPv4-mapped IPv6, scoped IPv6 addresses, and the fallback listener port are denied. The synthetic process may create only IPv4 or IPv6 TCP and UDP sockets. `file_receive` blocks delegated descriptors and `socket_listen` keeps the experiment on the outbound client path.

`socket_sendmsg` checks named UDP destinations independently. For connected output it checks the initially recorded address, target UID and epoch against the current lease and rule. A denied instruction leaves existing socket state untouched. The candidate disallows a named TCP send and denies output on a socket with no initial binding. The scope must start before opening network descriptors. Accepted-stream responses are outside this candidate client profile.

Kernel and compiler evidence is assessed separately. On the target, confirm how the chosen Cilium socket-LB mode, redirects, nonblocking connect, process identity and accelerated APIs interact with the hooks. Cover batch sends, zero-copy operations, credentials in async workers, and connected sockets. Until observed, dependent paths must be prohibited in the synthetic workload or the experiment stops. On guard loss, apply the independent quarantine and close or otherwise isolate existing connections before using the guard verdict to release the workload.

## Policy snapshot

The trusted node operator resolves and pins the Pod and node UIDs, cgroup inode identity, boot ID, current Service UID, actual ClusterIP, port, policy revision, source namespace and ServiceAccount, and Cilium dependencies. [bindings.schema.json](bindings.schema.json) describes the restricted input. Validate canonical address bytes and reject duplicate tuples at the point of artifact creation. Front and DNS target UIDs identify their approved Service objects. The infrastructure target UID identifies an independently approved endpoint record. Capture DNS and infrastructure allow rules from the approved dependency inventory.

Load the exact read-only scope from the verified binding. The `guard_active` hash has one entry at key `0`. A policy identity must match the loaded scope. Install immutable `guard_targets` rules for the new epoch before replacing the active policy element. Never reuse an epoch for a different target set. Keep existing sockets tied to their initial epoch and target UID. Retire the entire snapshot and attach a new verified scope for recreated Pod/cgroup identities. Kernel boot nanoseconds use an inclusive start and exclusive expiry. No wall-clock conversion is used at the decision point.

The trusted operator removes qualification on boot, target UID replacement, configuration drift, policy expiry, attachment loss, cgroup teardown or guard partition. Quarantine until proof of the current epoch, completed teardown and stable expected route returns. A change that only leaves existing sockets intact is insufficient.

## Local and staged validation

Run `make check` from this directory with the repository's Python schema environment. The command runs shared C decision tests and the JSON contracts. It has no kernel attachment. It can run on a development host with an ordinary C compiler.

On an authorized, dedicated Linux worker, run `make build BUILD_DIR=<private build directory>` with the worker's installed Clang, bpftool and system libbpf headers. The build requires cgroup v2, readable target BTF and active BPF LSM. It compiles the object with the target kernel's BTF and writes into the private build directory. Build success supplies only a candidate object. It does not register a supported profile or apply a Kubernetes workload.

Keep the same authorized ServiceAccount and application credentials across the stable front and direct destination cases. Verify actual sockets and application outcomes on the same node and across nodes. Include DNS, IPv4 and IPv6 behavior, a child process, policy changes on existing sockets, cgroup/Pod and Service replacement, worker reboot, a detached route, peer rekey, and loss or partition of the guard. Use synthetic payloads. Compare the pre-translation destination, independently observed Cilium verdict and runtime guard state. Record release digest, boot and node UIDs, kernel, clang/bpftool, BTF SHA-256, Cilium hooks and mode, policy epoch and all matrix case outcomes. TEST-013 through TEST-015 cover these platform claims in the staged release.

Reference implementation details for the candidate [Linux BPF LSM](https://docs.kernel.org/bpf/prog_lsm.html), [Linux v6.12 socket entry points](https://github.com/torvalds/linux/blob/v6.12/net/socket.c), and [Linux v6.12 async networking](https://github.com/torvalds/linux/blob/v6.12/io_uring/net.c).
