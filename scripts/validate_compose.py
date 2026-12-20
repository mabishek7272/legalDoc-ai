from pathlib import Path

import yaml

REQUIRED_SERVICES = {"legal-api", "legal-worker", "postgres", "redis", "openclaw-gateway", "qdrant", "minio"}
FORBIDDEN_PUBLIC_PORTS = {"5432", "6379", "8000", "6333", "6334", "9000", "9001"}


def _validate_data(data: dict) -> list[str]:
    errors = []

    services = data.get("services", {})
    missing = REQUIRED_SERVICES - set(services.keys())
    if missing:
        errors.append(f"missing services: {sorted(missing)}")

    for name, definition in services.items():
        for port_mapping in definition.get("ports", []) or []:
            # NOTE: this only handles Compose's short-form port syntax
            # (e.g. "5432:5432" or "5432:5432/tcp"). Long-form mapping syntax
            # (e.g. {target: 5432, published: 5432}) is not parsed correctly
            # here: str()-ing the dict and splitting on ":" would not extract
            # the real host port. Known limitation; add long-form parsing if
            # it's ever used in this compose file.
            host_port = str(port_mapping).split(":")[0]
            if host_port in FORBIDDEN_PUBLIC_PORTS:
                errors.append(f"service {name} publicly exposes forbidden port {host_port}")

    return errors


def validate(compose_path: Path) -> list[str]:
    data = yaml.safe_load(compose_path.read_text())
    return _validate_data(data)


if __name__ == "__main__":
    import sys

    path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("deploy/docker-compose.yml")
    found = validate(path)
    if found:
        for e in found:
            print(f"FAIL: {e}")
        sys.exit(1)
    print("docker-compose.yml passes Phase 1 structural checks")
