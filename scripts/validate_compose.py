from pathlib import Path

import yaml

REQUIRED_SERVICES = {"legal-api", "legal-worker", "postgres", "redis", "openclaw"}
FORBIDDEN_PUBLIC_PORTS = {"5432", "6379", "8000"}


def validate(compose_path: Path) -> list[str]:
    data = yaml.safe_load(compose_path.read_text())
    errors = []

    services = data.get("services", {})
    missing = REQUIRED_SERVICES - set(services.keys())
    if missing:
        errors.append(f"missing services: {sorted(missing)}")

    for name, definition in services.items():
        for port_mapping in definition.get("ports", []) or []:
            host_port = str(port_mapping).split(":")[0]
            if host_port in FORBIDDEN_PUBLIC_PORTS:
                errors.append(f"service {name} publicly exposes forbidden port {host_port}")

    return errors


if __name__ == "__main__":
    import sys

    path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("deploy/docker-compose.yml")
    found = validate(path)
    if found:
        for e in found:
            print(f"FAIL: {e}")
        sys.exit(1)
    print("docker-compose.yml passes Phase 1 structural checks")
