"""Publish structured evidence after rejecting credentials and raw payloads."""

import argparse
from hashlib import sha256
import json
import re
import tempfile
from pathlib import Path

if __package__:
    from .acceptance_contract import ContractError, validate_report
else:
    from acceptance_contract import ContractError, validate_report


SENSITIVE_KEYS = {
    "authorization", "proxyauthorization", "cookie", "setcookie", "password",
    "clientsecret", "apikey", "clientkeydata", "token", "accesstoken", "refreshtoken",
    "xegonsubjecttoken", "xegonworkloadtoken", "privatekey", "secretvalue",
    "stringdata", "secretdata", "secretvalues", "requestbody", "responsebody",
    "body", "payload", "configdump", "sds", "secretdiscoveryservice", "packets",
    "capturebytes", "kubeconfig", "environ", "environmentvariables",
}
SENSITIVE_TEXT = re.compile(
    r"-----BEGIN [A-Z ]*PRIVATE KEY-----|[\w-]{8,}\.[\w-]{12,}\.[\w-]{12,}"
    r"|(?:authorization|cookie|set-cookie|x-egon-(?:subject|workload)-token"
    r"|client[_ -]?secret|password)\s*[:=]\s*\S"
    r"|\b(?:bearer|basic)\s+[A-Za-z0-9_.+/-]+",
    re.I,
)
TEXT = re.compile(r"[A-Za-z0-9][A-Za-z0-9./_:@+-]{0,255}")
SHA256 = re.compile(r"(?:sha256:)?[a-f0-9]{64}")
TEST_ID = re.compile(r"TEST-[0-9]{3}")
STRING_FIELDS = {
    "kind", "name", "namespace", "uid", "ownerUid", "serviceAccount", "condition",
    "status", "protocol", "reason", "verdict", "version", "node", "testId",
    "resourceVersion", "addressFamily", "method", "image", "traceId",
}
DIGEST_FIELDS = {"sha256", "digest", "artifactDigest"}
NUMBER_FIELDS = {"generation", "observedGeneration", "count", "attempts", "durationMs", "bytes"}
MAX_JSON_BYTES = 2_000_000


class EvidenceError(ValueError):
    """A source record cannot enter the published evidence set."""


def _scan(value):
    if isinstance(value, dict):
        kind = value.get("kind")
        if isinstance(kind, str) and kind.lower() == "secret":
            raise EvidenceError("Secret objects are not evidence")
        for key, item in value.items():
            normalized = re.sub(r"[^a-z0-9]", "", key.lower())
            if normalized in SENSITIVE_KEYS or SENSITIVE_TEXT.search(key):
                raise EvidenceError("sensitive or raw evidence field")
            _scan(item)
    elif isinstance(value, list):
        for item in value:
            _scan(item)
    elif isinstance(value, str) and SENSITIVE_TEXT.search(value):
        raise EvidenceError("sensitive text in evidence source")


def _identifier(value):
    if not isinstance(value, str) or not TEXT.fullmatch(value):
        raise EvidenceError("invalid allowlisted evidence identifier")
    return value


def _provenance(data):
    if not isinstance(data, dict) or type(data.get("step")) is not int or data["step"] < 1:
        raise EvidenceError("missing or invalid evidence step")
    mode = data.get("mode")
    if mode not in ("offline", "staging"):
        raise EvidenceError("missing or invalid evidence mode")
    test_ids = data.get("testIds")
    if not isinstance(test_ids, list) or not test_ids or any(
        not isinstance(item, str) or not TEST_ID.fullmatch(item) for item in test_ids
    ):
        raise EvidenceError("missing or invalid evidence test IDs")
    result = {"step": data["step"], "mode": mode, "source": _identifier(data.get("source")),
              "testIds": test_ids.copy()}
    if "revision" in data:
        result["revision"] = _identifier(data["revision"])
    if mode == "staging":
        result["context"] = _identifier(data.get("context"))
        result["clusterUid"] = _identifier(data.get("clusterUid"))
    return result


def _observation(record):
    if not isinstance(record, dict):
        raise EvidenceError("expected an observation object")
    result = {"kind": _identifier(record.get("kind"))}
    for key in STRING_FIELDS & record.keys():
        result[key] = _identifier(record[key])
    for key in DIGEST_FIELDS & record.keys():
        value = record[key]
        if not isinstance(value, str) or not SHA256.fullmatch(value):
            raise EvidenceError("invalid evidence digest")
        result[key] = value
    for key in NUMBER_FIELDS & record.keys():
        value = record[key]
        if type(value) is not int or value < 0:
            raise EvidenceError("invalid evidence counter")
        result[key] = value
    if "secretRef" in record:
        reference = record["secretRef"]
        if not isinstance(reference, dict):
            raise EvidenceError("invalid Secret reference metadata")
        result["secretRef"] = {key: _identifier(reference.get(key)) for key in ("name", "namespace")}
    return result


def sanitize(record):
    if not isinstance(record, dict) or type(record.get("schemaVersion")) is not int or record["schemaVersion"] not in (1, 2):
        raise EvidenceError("unsupported evidence schema")
    try:
        _scan(record)
    except RecursionError as exc:
        raise EvidenceError("evidence nesting is too deep") from exc
    if record["schemaVersion"] == 2:
        try:
            return validate_report(record)
        except ContractError as exc:
            raise EvidenceError(str(exc)) from exc
    observations = record.get("observations")
    if not isinstance(observations, list) or not observations:
        raise EvidenceError("evidence observations are required")
    return {
        "schemaVersion": 1,
        "provenance": _provenance(record.get("provenance")),
        "observations": [_observation(item) for item in observations],
    }


def _unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise EvidenceError("duplicate evidence JSON member")
        result[key] = value
    return result


def read_checked_with_digest(path):
    if path.is_symlink() or not path.is_file() or path.suffix != ".json":
        raise EvidenceError("expected bounded structured JSON evidence files")
    try:
        with path.open("rb") as source:
            raw = source.read(MAX_JSON_BYTES + 1)
        if len(raw) > MAX_JSON_BYTES:
            raise EvidenceError("expected bounded structured JSON evidence files")
        obj = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique_pairs)
    except EvidenceError:
        raise
    except (OSError, ValueError, RecursionError) as exc:
        raise EvidenceError("could not read structured evidence") from exc
    return sanitize(obj), sha256(raw).hexdigest()


def _read_checked(path):
    record, _ = read_checked_with_digest(path)
    return record

def publish(source, target):
    source, target = Path(source), Path(target)
    if source.is_symlink() or target.is_symlink() or source.resolve() in (
        target.resolve(), *target.resolve().parents
    ):
        raise EvidenceError("evidence source and output must use separate paths")
    if source.is_dir():
        entries = sorted(source.rglob("*"))
        if any(path.is_symlink() for path in entries):
            raise EvidenceError("symlink in evidence source")
        records = [path for path in entries if not path.is_dir()]
        relative_root = source
    else:
        records, relative_root = [source], source.parent
    if not records:
        raise EvidenceError("evidence source is empty")
    checked = {path.relative_to(relative_root): _read_checked(path) for path in records}
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".checked-", dir=target.parent) as work:
        candidate = Path(work) / "evidence"
        candidate.mkdir()
        for relative_path, record in checked.items():
            output = candidate / relative_path
            output.parent.mkdir(parents=True, exist_ok=True)
            output.write_text(json.dumps(record, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        if target.exists():
            existing = list(target.rglob("*"))
            matches = (target.is_dir() and not any(path.is_symlink() for path in existing)
                       and {path.relative_to(target) for path in existing if not path.is_dir()} == set(checked)
                       and all((target / key).read_bytes() == (candidate / key).read_bytes() for key in checked))
            if not matches:
                raise EvidenceError("evidence output already exists with different content")
        else:
            candidate.rename(target)
    return len(checked)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--check", action="store_true", help="require validated JSON (always enforced)")
    args = parser.parse_args()
    try:
        count = publish(args.input, args.output)
    except (EvidenceError, OSError) as exc:
        message = str(exc) if isinstance(exc, EvidenceError) else "evidence file operation failed"
        parser.exit(1, f"BLOCKED: {message}\n")
    print(f"Verified and published {count} evidence record(s)")


if __name__ == "__main__":
    main()
