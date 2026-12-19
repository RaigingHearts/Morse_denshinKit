"""Migrate personal settings from historical appconfig.py into ignored user_config.py.

Run once from the repository root after updating to the personal-settings
separation commit:

    python scripts\\migrate_user_settings.py

The script reads only the local Git history, never contacts a network, and
does not overwrite an existing user_config.py.
"""

import ast
import os
import pprint
import subprocess
import sys


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SOURCE_PATH = "morse_sound_generator/appconfig.py"
TARGET_PATH = os.path.join(ROOT, "morse_sound_generator", "user_config.py")
SETTING_NAMES = ("MY_CALLSIGN", "MY_STATE", "MY_CITY", "THEIR_CALLSIGN")


def extract_settings(source):
    """Extract only the four literal personal-setting assignments."""
    tree = ast.parse(source, filename=SOURCE_PATH)
    found = {}
    for node in tree.body:
        if isinstance(node, ast.Assign):
            names = [
                target.id for target in node.targets
                if isinstance(target, ast.Name) and target.id in SETTING_NAMES
            ]
            if names:
                value = ast.literal_eval(node.value)
                for name in names:
                    found[name] = value
        elif isinstance(node, ast.AnnAssign):
            target = node.target
            if isinstance(target, ast.Name) and target.id in SETTING_NAMES:
                found[target.id] = ast.literal_eval(node.value)

    missing = [name for name in SETTING_NAMES if name not in found]
    if missing:
        raise ValueError("Missing legacy settings: {}".format(", ".join(missing)))
    if not isinstance(found["THEIR_CALLSIGN"], (list, tuple)):
        raise ValueError("THEIR_CALLSIGN must be a list or tuple")
    return found


def read_git_file(revision):
    return subprocess.check_output(
        ["git", "show", "{}:{}".format(revision, SOURCE_PATH)],
        cwd=ROOT,
        stderr=subprocess.DEVNULL,
    ).decode("utf-8")


def find_legacy_settings():
    revisions = subprocess.check_output(
        ["git", "log", "--format=%H", "HEAD", "--", SOURCE_PATH],
        cwd=ROOT,
        stderr=subprocess.DEVNULL,
    ).decode("ascii").splitlines()
    for revision in revisions:
        try:
            return extract_settings(read_git_file(revision))
        except (ValueError, SyntaxError, subprocess.CalledProcessError):
            continue
    raise RuntimeError(
        "No historical appconfig.py containing all personal settings was found. "
        "Copy user_config.example.py to user_config.py and enter the values manually."
    )


def main():
    if os.path.exists(TARGET_PATH):
        print("既存の user_config.py があるため、上書きしません。")
        return 2

    try:
        settings = find_legacy_settings()
    except Exception as error:
        print("設定の移行に失敗しました: {}".format(error), file=sys.stderr)
        return 1

    with open(TARGET_PATH, "w", encoding="utf-8", newline="\n") as output:
        output.write('"""Local personal settings. This file is git-ignored."""\n\n')
        for name in SETTING_NAMES:
            output.write("{} = {}\n".format(name, pprint.pformat(settings[name], width=88)))
            output.write("\n")

    print("過去のGit履歴から個人設定をローカルファイルへ移行しました。")
    print("保存先: {}".format(TARGET_PATH))
    print("このファイルはGitへ追加しないでください。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
