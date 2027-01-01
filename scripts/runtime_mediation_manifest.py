#!/usr/bin/env python3
"""Build or verify a runtime-mediation scenario-pack digest manifest."""

from __future__ import annotations

import argparse
import json

from runtime_mediation.scenario import (
    build_manifest,
    load_manifest,
    verify_manifest,
    write_manifest,
)


def main() -> int:
    parser = argparse.ArgumentParser()
    subparsers = parser.add_subparsers(dest="command", required=True)
    build = subparsers.add_parser("build", help="build a manifest from a scenario directory")
    build.add_argument("scenario_dir")
    build.add_argument("output")
    verify = subparsers.add_parser("verify", help="verify a manifest against a scenario directory")
    verify.add_argument("scenario_dir")
    verify.add_argument("manifest")
    args = parser.parse_args()

    if args.command == "build":
        manifest = build_manifest(args.scenario_dir)
        write_manifest(manifest, args.output)
        print(
            json.dumps(
                {
                    "pack_digest": manifest.pack_digest,
                    "scenario_count": len(manifest.entries),
                    "output": args.output,
                },
                sort_keys=True,
            )
        )
        return 0

    manifest = load_manifest(args.manifest)
    ok, errors = verify_manifest(args.scenario_dir, manifest)
    print(json.dumps({"ok": ok, "errors": errors}, sort_keys=True))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
