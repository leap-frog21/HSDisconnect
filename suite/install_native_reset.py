"""Install the narrowly scoped local reset helper for the current macOS user."""
import json
import os
from pathlib import Path
import shlex
import subprocess

HELPER = "/Library/PrivilegedHelperTools/local.leap.hsdisconnect-reset"
POLICY = "/private/etc/sudoers.d/hsdisconnect-reset"


def main():
    uid = os.getuid()
    if uid == 0:
        raise SystemExit("Run this installer as the account that plays Hearthstone.")
    source = (Path(__file__).resolve().parent / "helper/native_reset.py").read_text()
    rule = f'#{uid} ALL=(root) NOPASSWD: {HELPER} ""\n'
    script = f"""set -eu
stage=$(/usr/bin/mktemp -d)
cleanup() {{
    test ! -e "$stage/helper" || /bin/unlink "$stage/helper"
    test ! -e "$stage/policy" || /bin/unlink "$stage/policy"
    /bin/rmdir "$stage"
}}
trap cleanup EXIT
printf %s {shlex.quote(source)} > "$stage/helper"
printf %s {shlex.quote(rule)} > "$stage/policy"
/bin/chmod 440 "$stage/policy"
/usr/sbin/visudo -cf "$stage/policy"
if test -e {POLICY} && ! /usr/bin/cmp -s "$stage/policy" {POLICY}; then
    echo 'An existing reset policy differs. Review it before reinstalling.' >&2
    exit 1
fi
/usr/bin/install -o root -g wheel -m 755 "$stage/helper" {HELPER}
/usr/bin/install -o root -g wheel -m 440 "$stage/policy" {POLICY}
"""
    subprocess.run([
        "/usr/bin/osascript", "-e",
        "do shell script " + json.dumps(script) + " with administrator privileges",
    ], check=True)
    subprocess.run(["/usr/bin/sudo", "-k", "-n", "-l", HELPER], check=True)


if __name__ == "__main__":
    main()
