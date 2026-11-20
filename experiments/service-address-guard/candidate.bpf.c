// SPDX-License-Identifier: GPL-2.0
#ifdef GUARD_HOST_TEST
#include <stdint.h>
typedef uint64_t __u64;
typedef uint32_t __u32;
typedef uint16_t __u16;
typedef uint8_t __u8;
#define GUARD_INLINE static inline
#else
#include "vmlinux.h"
#include <bpf/bpf_core_read.h>
#include <bpf/bpf_endian.h>
#include <bpf/bpf_helpers.h>
#include <bpf/bpf_tracing.h>
#define GUARD_INLINE static __always_inline
#endif

#define GUARD_AF_INET 2
#define GUARD_AF_INET6 10
#define GUARD_TCP 6
#define GUARD_UDP 17
#define GUARD_FALLBACK_PORT 19099

enum guard_kind {
    GUARD_FRONT = 1,
    GUARD_DNS,
    GUARD_INFRA,
};

struct guard_identity {
    __u64 cgroup_id;
    __u64 pod_uid[2];
    __u64 incarnation;
    __u32 cgroup_level;
    __u32 workload_class;
};

struct guard_policy {
    struct guard_identity identity;
    __u64 epoch;
    __u64 valid_from_ns;
    __u64 valid_until_ns;
};

struct guard_target {
    __u32 address[4]; /* Network-order bytes. IPv4 uses the first four bytes. */
    __u16 port;       /* Host order. */
    __u8 family;
    __u8 protocol;
};

struct guard_rule {
    __u64 target_uid[2];
    __u32 kind;
    __u32 reserved;
};

struct guard_peer {
    struct guard_target target;
    struct guard_rule rule;
    __u64 epoch;
};

GUARD_INLINE int guard_ids_equal(const __u64 *left, const __u64 *right)
{
    return left[0] == right[0] && left[1] == right[1];
}

GUARD_INLINE int guard_policy_live(const struct guard_identity *scope,
                                   const struct guard_policy *policy, __u64 now)
{
    return policy && scope->cgroup_id && scope->cgroup_level > 0 && scope->cgroup_level <= 31
        && scope->incarnation && scope->workload_class && (scope->pod_uid[0] || scope->pod_uid[1])
        && policy->identity.cgroup_id == scope->cgroup_id
        && policy->identity.cgroup_level == scope->cgroup_level
        && policy->identity.incarnation == scope->incarnation
        && policy->identity.workload_class == scope->workload_class
        && guard_ids_equal(policy->identity.pod_uid, scope->pod_uid)
        && policy->epoch && policy->valid_from_ns && now >= policy->valid_from_ns && now < policy->valid_until_ns;
}

GUARD_INLINE int guard_target_valid(const struct guard_target *target)
{
    if (!target->port || target->port == GUARD_FALLBACK_PORT)
        return 0;
    if (target->protocol != GUARD_TCP && target->protocol != GUARD_UDP)
        return 0;
    if (target->family == GUARD_AF_INET)
        return target->address[0] && !target->address[1] && !target->address[2] && !target->address[3];
    if (target->family != GUARD_AF_INET6)
        return 0;
    if (target->address[0] || target->address[1])
        return 1;
    const unsigned char *bytes = (const unsigned char *)target->address;
    if (!bytes[8] && !bytes[9] && bytes[10] == 255 && bytes[11] == 255)
        return 0;
    return target->address[2] || target->address[3];
}

GUARD_INLINE int guard_rule_allows(const struct guard_target *target, const struct guard_rule *rule)
{
    if (!rule || (!rule->target_uid[0] && !rule->target_uid[1]) || rule->reserved || !guard_target_valid(target))
        return 0;
    if (rule->kind == GUARD_DNS)
        return target->port == 53;
    return (rule->kind == GUARD_FRONT || rule->kind == GUARD_INFRA) && target->protocol == GUARD_TCP;
}

GUARD_INLINE int guard_targets_equal(const struct guard_target *left, const struct guard_target *right)
{
    return left->family == right->family && left->protocol == right->protocol && left->port == right->port
        && left->address[0] == right->address[0] && left->address[1] == right->address[1]
        && left->address[2] == right->address[2] && left->address[3] == right->address[3];
}

GUARD_INLINE int guard_peer_current(const struct guard_peer *peer, const struct guard_target *target,
                                   const struct guard_rule *live_rule, __u64 epoch)
{
    return peer && live_rule && peer->epoch == epoch && peer->rule.kind == live_rule->kind
        && guard_ids_equal(peer->rule.target_uid, live_rule->target_uid) && guard_targets_equal(&peer->target, target);
}

#ifndef GUARD_HOST_TEST
#define GUARD_DENY (-1) /* -EPERM */
#define GUARD_STREAM 1
#define GUARD_DGRAM 2

/* The trusted loader sets and freezes this value before attaching any program. */
const volatile struct guard_identity guard_scope = {};

struct guard_target_key {
    __u64 epoch;
    struct guard_target target;
    __u32 reserved;
};

struct {
    __uint(type, BPF_MAP_TYPE_HASH);
    __uint(max_entries, 1);
    __type(key, __u32);
    __type(value, struct guard_policy);
} guard_active SEC(".maps");

struct {
    __uint(type, BPF_MAP_TYPE_HASH);
    __uint(max_entries, 2048); /* Current and next policy tables of up to 1024 entries each. */
    __type(key, struct guard_target_key);
    __type(value, struct guard_rule);
} guard_targets SEC(".maps");

struct {
    __uint(type, BPF_MAP_TYPE_SK_STORAGE);
    __uint(map_flags, BPF_F_NO_PREALLOC);
    __type(key, int);
    __type(value, struct guard_peer);
} guard_peers SEC(".maps");

GUARD_INLINE int in_scope(void)
{
    return guard_scope.cgroup_id && guard_scope.cgroup_level > 0 && guard_scope.cgroup_level <= 31
        && bpf_get_current_ancestor_cgroup_id(guard_scope.cgroup_level) == guard_scope.cgroup_id;
}

GUARD_INLINE __u64 active_epoch(void)
{
    __u32 key = 0;
    const struct guard_policy *policy = bpf_map_lookup_elem(&guard_active, &key);
    const struct guard_identity scope = guard_scope;
    return guard_policy_live(&scope, policy, bpf_ktime_get_boot_ns()) ? policy->epoch : 0;
}

GUARD_INLINE const struct guard_rule *find_rule(const struct guard_target *target, __u64 epoch)
{
    if (!epoch || !guard_target_valid(target))
        return 0;
    const struct guard_target_key key = {.epoch = epoch, .target = *target};
    return bpf_map_lookup_elem(&guard_targets, &key);
}

GUARD_INLINE int original_target(const void *address, int length, __u16 protocol, struct guard_target *target)
{
    __u16 family;
    if (!address || length < (int)sizeof(family) || bpf_probe_read_kernel(&family, sizeof(family), address))
        return 0;
    if (protocol != GUARD_TCP && protocol != GUARD_UDP)
        return 0;
    target->protocol = protocol;
    if (family == GUARD_AF_INET) {
        struct sockaddr_in ipv4;
        if (length != (int)sizeof(ipv4) || bpf_probe_read_kernel(&ipv4, sizeof(ipv4), address))
            return 0;
        target->family = GUARD_AF_INET;
        target->port = bpf_ntohs(ipv4.sin_port);
        target->address[0] = ipv4.sin_addr.s_addr;
        return 1;
    }
    if (family == GUARD_AF_INET6) {
        struct sockaddr_in6 ipv6;
        if (length != (int)sizeof(ipv6) || bpf_probe_read_kernel(&ipv6, sizeof(ipv6), address)
            || ipv6.sin6_scope_id)
            return 0;
        target->family = GUARD_AF_INET6;
        target->port = bpf_ntohs(ipv6.sin6_port);
        __builtin_memcpy(target->address, &ipv6.sin6_addr, sizeof(target->address));
        return 1;
    }
    return 0;
}

SEC("lsm/socket_create")
int BPF_PROG(guard_create, int family, int type, int protocol, int kern, int ret)
{
    if (ret || !in_scope())
        return ret;
    if (kern || (family != GUARD_AF_INET && family != GUARD_AF_INET6))
        return GUARD_DENY;
    if ((type == GUARD_STREAM && (!protocol || protocol == GUARD_TCP))
        || (type == GUARD_DGRAM && (!protocol || protocol == GUARD_UDP)))
        return 0;
    return GUARD_DENY;
}

SEC("lsm/socket_listen")
int BPF_PROG(guard_listen, struct socket *socket, int backlog, int ret)
{
    return ret || !in_scope() ? ret : GUARD_DENY;
}

SEC("lsm/file_receive")
int BPF_PROG(guard_receive_file, struct file *file, int ret)
{
    return ret || !in_scope() ? ret : GUARD_DENY;
}

SEC("lsm/socket_connect")
int BPF_PROG(guard_connect, struct socket *socket, struct sockaddr *address, int length, int ret)
{
    if (ret || !in_scope())
        return ret;
    struct sock *sk = socket->sk;
    const __u64 epoch = active_epoch();
    struct guard_peer initial = {.epoch = epoch};
    if (!sk || !epoch || !original_target(address, length, BPF_CORE_READ(sk, sk_protocol), &initial.target))
        return GUARD_DENY;
    const struct guard_rule *rule = find_rule(&initial.target, epoch);
    if (!rule || !guard_rule_allows(&initial.target, rule))
        return GUARD_DENY;
    initial.rule = *rule;
    /* Existing storage is never overwritten by reconnect or a parallel attempt. */
    const struct guard_peer *peer = bpf_sk_storage_get(&guard_peers, sk, &initial, BPF_SK_STORAGE_GET_F_CREATE);
    return guard_peer_current(peer, &initial.target, &initial.rule, epoch) && active_epoch() == epoch
        ? 0 : GUARD_DENY;
}

SEC("lsm/socket_sendmsg")
int BPF_PROG(guard_sendmsg, struct socket *socket, struct msghdr *message, int length, int ret)
{
    if (ret || !in_scope())
        return ret;
    struct sock *sk = socket->sk;
    const __u64 epoch = active_epoch();
    if (!sk || !epoch)
        return GUARD_DENY;
    const void *address;
    int address_length;
    if (BPF_CORE_READ_INTO(&address, message, msg_name) || BPF_CORE_READ_INTO(&address_length, message, msg_namelen))
        return GUARD_DENY;
    if (address) {
        struct guard_target target = {};
        /* TCP output with an explicit destination includes Fast Open. The candidate denies it. */
        if (BPF_CORE_READ(sk, sk_protocol) != GUARD_UDP || !original_target(address, address_length, GUARD_UDP, &target))
            return GUARD_DENY;
        const struct guard_rule *rule = find_rule(&target, epoch);
        return guard_rule_allows(&target, rule) && active_epoch() == epoch ? 0 : GUARD_DENY;
    }
    const struct guard_peer *peer = bpf_sk_storage_get(&guard_peers, sk, 0, 0);
    if (!peer || peer->epoch != epoch)
        return GUARD_DENY;
    const struct guard_target target = peer->target;
    const struct guard_rule *rule = find_rule(&target, epoch);
    return guard_rule_allows(&target, rule) && guard_peer_current(peer, &target, rule, epoch) && active_epoch() == epoch
        ? 0 : GUARD_DENY;
}

char LICENSE[] SEC("license") = "GPL";
#endif
