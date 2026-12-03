"""Say whether a promotion would carry anything that belongs to an extension.

Promotion is a decision someone makes, because CI here is a lint: a green
develop says nothing about whether an extension works, and whatever reaches
main reaches every catalog user. The one promotion that needs no decision is
the one that carries nothing of an extension's at all — workflow changes,
dependency bumps, repository docs. The Promote workflow's weekly run asks this
script, and opens the pull request only when the answer is no.

Deliberately stricter than the version bump's idea of a change. The bump
exempts an extension's markdown and its metadata.json, because neither is owed
a version increase. Here any path under xExtension-* counts: metadata.json is
what the catalog reads, and a hand-set version on develop is exactly the kind
of pending release a timer must not ship.

Usage: promotion_scope.py <base-ref> <head-ref>

Prints what it found and emits `extensions_touched=true|false` to
$GITHUB_OUTPUT when set. Any git failure raises, so the workflow step fails
and nothing is opened.
"""

import os
import sys

from versions import changed_files, extension_paths


def main_with(argv: list[str]) -> int:
    if len(argv) != 2:
        print("usage: promotion_scope.py <base-ref> <head-ref>", file=sys.stderr)
        return 2
    base, head = argv

    touched = extension_paths(changed_files(base, head))
    if touched:
        print(f"{len(touched)} path(s) under an extension changed since {base}:")
        for path in touched:
            print(f"  {path}")
    else:
        print(f"Nothing under an extension changed since {base}.")

    output = os.environ.get("GITHUB_OUTPUT")
    if output:
        with open(output, "a", encoding="utf-8") as handle:
            handle.write(f"extensions_touched={'true' if touched else 'false'}\n")
    return 0


def main() -> int:
    return main_with(sys.argv[1:])


if __name__ == "__main__":
    sys.exit(main())
