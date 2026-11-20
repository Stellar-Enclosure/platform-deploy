PYTHON ?= python3
CLANG ?= clang
BPFTOOL ?= bpftool
LIBBPF_INCLUDE ?= /usr/include
BUILD_DIR ?=

.PHONY: check preflight build

check:
	cd ../.. && "$(PYTHON)" -m unittest discover -s tests -p test_path_guard_contract.py -v

preflight:
	@set -eu; \
	  test "$$(uname -s)" = Linux || { echo 'BLOCKED: Linux target is required' >&2; exit 1; }; \
	  case "$$(uname -m)" in x86_64|aarch64) ;; *) echo 'BLOCKED: target architecture has no build profile' >&2; exit 1;; esac; \
	  test "$$(stat -fc %T /sys/fs/cgroup)" = cgroup2fs || { echo 'BLOCKED: cgroup v2 is required' >&2; exit 1; }; \
	  test -r /sys/kernel/btf/vmlinux || { echo 'BLOCKED: target BTF is unavailable' >&2; exit 1; }; \
	  grep -qw bpf /sys/kernel/security/lsm || { echo 'BLOCKED: BPF LSM is not active' >&2; exit 1; }; \
	  command -v "$(BPFTOOL)" >/dev/null || { echo 'BLOCKED: installed bpftool is required' >&2; exit 1; }; \
	  command -v "$(CLANG)" >/dev/null && "$(CLANG)" --print-targets | grep -qw bpfel \
	    || { echo 'BLOCKED: installed Clang with little-endian BPF target is required' >&2; exit 1; }; \
	  for header in bpf_core_read.h bpf_endian.h bpf_helpers.h bpf_tracing.h; do \
	    test -r "$(LIBBPF_INCLUDE)/bpf/$$header" || { echo 'BLOCKED: installed libbpf headers are required' >&2; exit 1; }; \
	  done; \
	  uname -sr; \
	  "$(BPFTOOL)" version; \
	  "$(CLANG)" --version; \
	  sha256sum /sys/kernel/btf/vmlinux

build: preflight
	@set -eu; \
	  case "$(BUILD_DIR)" in /*) ;; *) echo 'BLOCKED: a new absolute BUILD_DIR is required' >&2; exit 1;; esac; \
	  umask 077; \
	  mkdir -- "$(BUILD_DIR)"; \
	  "$(BPFTOOL)" btf dump file /sys/kernel/btf/vmlinux format c > "$(BUILD_DIR)/vmlinux.h"; \
	  test -s "$(BUILD_DIR)/vmlinux.h"; \
	  "$(CLANG)" --target=bpfel -O2 -g -Wall -Wextra -Werror -Wno-unused-parameter \
	    -isystem "$(BUILD_DIR)" -isystem "$(LIBBPF_INCLUDE)" -c candidate.bpf.c -o "$(BUILD_DIR)/candidate.bpf.o"; \
	  sha256sum "$(BUILD_DIR)/candidate.bpf.o"
