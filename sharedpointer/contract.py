"""Machine-readable route contract and a small drift check for other harnesses."""

import argparse
import json
from pathlib import Path

from sharedpointer.broker import RegionPolicy
from sharedpointer.endpoint import shared_schema


def load():
    return json.loads(Path(__file__).with_name("contract.json").read_text(encoding="utf8"))


def check():
    tools = {tool["name"]: tool for tool in shared_schema()}
    names = {"observe", "click", "drag", "input"}
    if set(tools) != names:
        raise RuntimeError("shared MCP tool set drifted")
    for tool in tools.values():
        schema = tool["inputSchema"]
        if "agent_id" not in schema.get("required", []):
            raise RuntimeError(f'{tool["name"]} lost required agent_id')
    open_policy = RegionPolicy({}, (800, 300))
    if not open_policy.open or open_policy.bounds("any") != (4, 4, 795, 295):
        raise RuntimeError("open region policy drifted")
    strict = RegionPolicy({"A": [0, 0, 0.4, 1]}, (800, 300))
    if strict.open:
        raise RuntimeError("strict region policy drifted")
    return {"status": "ok", "tools": sorted(tools), "policies": ["regions", "open"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    print(json.dumps(check() if args.check else load(), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
