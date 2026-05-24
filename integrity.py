#!/usr/bin/env python3
import argparse
import hashlib
import json
import os
import sys


def calculate_sha256(filepath):
    sha256_hash = hashlib.sha256()
    with open(filepath, "rb") as f:
        while True:
            chunk = f.read(65536)
            if not chunk:
                break
            sha256_hash.update(chunk)
    return sha256_hash.hexdigest()


def scan_directory(base_dir, exclude_dirs):
    snapshot = {}
    base_dir = os.path.abspath(base_dir)
    exclude_set = set(exclude_dirs) if exclude_dirs else set()

    for root, dirs, files in os.walk(base_dir):
        dirs[:] = [d for d in dirs if d not in exclude_set]
        for filename in files:
            full_path = os.path.join(root, filename)
            relative_path = os.path.relpath(full_path, base_dir)
            try:
                file_hash = calculate_sha256(full_path)
                snapshot[relative_path] = file_hash
            except (IOError, OSError) as e:
                print(f"Warning: cannot read {relative_path}: {e}", file=sys.stderr)
    return snapshot


def cmd_snapshot(args):
    if not os.path.isdir(args.dir):
        print(f"Error: directory '{args.dir}' does not exist", file=sys.stderr)
        sys.exit(1)

    snapshot = scan_directory(args.dir, args.exclude)

    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(snapshot, f, indent=2, sort_keys=True, ensure_ascii=False)

    print(f"Snapshot saved to {args.out}, {len(snapshot)} files recorded")


def cmd_verify(args):
    if not os.path.isdir(args.dir):
        print(f"Error: directory '{args.dir}' does not exist", file=sys.stderr)
        sys.exit(1)

    if not os.path.isfile(args.snapshot):
        print(f"Error: snapshot file '{args.snapshot}' does not exist", file=sys.stderr)
        sys.exit(1)

    with open(args.snapshot, "r", encoding="utf-8") as f:
        old_snapshot = json.load(f)

    current_snapshot = scan_directory(args.dir, args.exclude)

    old_files = set(old_snapshot.keys())
    current_files = set(current_snapshot.keys())

    added = current_files - old_files
    deleted = old_files - current_files
    modified = []

    for path in old_files & current_files:
        if old_snapshot[path] != current_snapshot[path]:
            modified.append(path)

    has_changes = False

    if added:
        has_changes = True
        print("Added files:")
        for path in sorted(added):
            print(f"  + {path}")

    if deleted:
        has_changes = True
        print("Deleted files:")
        for path in sorted(deleted):
            print(f"  - {path}")

    if modified:
        has_changes = True
        print("内容已变化文件:")
        for path in sorted(modified):
            print(f"  * {path}")

    a = len(added)
    d = len(deleted)
    m = len(modified)
    print(f"汇总：新增{a}个文件，删除{d}个文件，内容变化{m}个文件")

    if not has_changes:
        print("All files match the snapshot. No changes detected.")
        sys.exit(0)
    else:
        sys.exit(1)


def main():
    parser = argparse.ArgumentParser(description="File integrity checker")
    subparsers = parser.add_subparsers(dest="command", required=True)

    snapshot_parser = subparsers.add_parser("snapshot", help="Create a snapshot of directory")
    snapshot_parser.add_argument("--dir", required=True, help="Directory to scan")
    snapshot_parser.add_argument("--out", required=True, help="Output JSON file")
    snapshot_parser.add_argument("--exclude", nargs="*", default=[], help="Directories to exclude")
    snapshot_parser.set_defaults(func=cmd_snapshot)

    verify_parser = subparsers.add_parser("verify", help="Verify directory against snapshot")
    verify_parser.add_argument("--dir", required=True, help="Directory to verify")
    verify_parser.add_argument("--snapshot", required=True, help="Snapshot JSON file")
    verify_parser.add_argument("--exclude", nargs="*", default=[], help="Directories to exclude")
    verify_parser.set_defaults(func=cmd_verify)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
