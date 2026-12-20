#!/usr/bin/env python3
"""Combine a folder of .eml files into a single .mbox file."""

import argparse
import os
import re
import sys
import time
from email.parser import BytesHeaderParser
from email.utils import mktime_tz, parseaddr, parsedate_tz
from pathlib import Path

# Body lines that look like a message separator get an extra ">" (mboxrd style).
FROM_LINE = re.compile(rb"^(>*From )", re.MULTILINE)


def find_emls(folder):
    """Find .eml files, ignoring everything else (including macOS "._" files)."""
    return sorted(
        p
        for p in folder.rglob("*")
        if p.suffix.lower() == ".eml" and not p.name.startswith("._") and p.is_file()
    )


def read_message(path):
    """Return the message bytes with LF line endings and no mbox/BOM prefix."""
    data = path.read_bytes().removeprefix(b"\xef\xbb\xbf")
    data = data.replace(b"\r\n", b"\n").replace(b"\r", b"\n").lstrip(b"\n")
    if data.startswith(b"From "):
        data = data.partition(b"\n")[2]
    if not data.strip():
        raise ValueError("file is empty")
    return data


def parse_headers(data):
    return BytesHeaderParser().parsebytes(data.partition(b"\n\n")[0] + b"\n\n")


def message_time(headers, path):
    """Timestamp from the Date header, falling back to the file's modified time."""
    try:
        stamp = mktime_tz(parsedate_tz(str(headers["Date"])))
        time.gmtime(stamp)
        return stamp
    except (TypeError, ValueError, OverflowError, OSError):
        return path.stat().st_mtime


def separator(headers, stamp):
    sender = "MAILER-DAEMON"
    for name in ("Return-Path", "From"):
        address = parseaddr(str(headers[name] or ""))[1]
        if "@" in address and address.isascii() and not re.search(r"\s", address):
            sender = address
            break
    return f"From {sender} {time.asctime(time.gmtime(stamp))}\n".encode("ascii")


def convert(folder, output):
    """Write the mbox, oldest message first. Returns (written, skipped)."""
    entries, skipped = [], 0
    for path in find_emls(folder):
        try:
            headers = parse_headers(read_message(path))
            stamp = message_time(headers, path)
            entries.append((stamp, path, separator(headers, stamp)))
        except (OSError, ValueError) as err:
            print(f"Skipped {path}: {err}", file=sys.stderr)
            skipped += 1
    if not entries:
        return 0, skipped
    entries.sort(key=lambda entry: entry[:2])

    # Build in a temporary file so a failure never leaves a half-written mbox.
    partial = output.with_name(output.name + ".partial")
    try:
        with partial.open("wb") as mbox:
            for _, path, from_line in entries:
                body = FROM_LINE.sub(rb">\1", read_message(path))
                mbox.write(from_line + body)
                mbox.write(b"\n" if body.endswith(b"\n") else b"\n\n")
        os.replace(partial, output)
    finally:
        partial.unlink(missing_ok=True)
    return len(entries), skipped


def default_output(folder):
    return Path((folder.resolve().name or "mail") + ".mbox")


def typed_path(text):
    """Turn typed or dragged-in text into a path (handles quotes, "\\ " and ~)."""
    text = text.strip()
    if len(text) > 1 and text[0] == text[-1] and text[0] in "'\"":
        text = text[1:-1]
    path = Path(os.path.expanduser(text))
    if os.sep == "/" and "\\" in text and not path.exists():
        path = Path(os.path.expanduser(re.sub(r"\\(.)", r"\1", text)))
    return path


def ask_folder():
    while True:
        answer = input("Which folder are your .eml files in? ")
        if not answer.strip():
            continue
        folder = typed_path(answer)
        if not folder.is_dir():
            print(f"  Can't find a folder at {folder}. Try again.")
            continue
        count = len(find_emls(folder))
        if count:
            print(f"  Found {count} .eml file(s).")
            return folder
        print("  There are no .eml files in that folder. Try another one.")


def ask_output(folder):
    default = default_output(folder)
    while True:
        answer = input(f"What should the mbox file be called? [{default}] ")
        output = typed_path(answer) if answer.strip() else default
        if output.is_dir():
            output = output / default.name
        elif output.suffix.lower() != ".mbox":
            output = output.with_name(output.name + ".mbox")
        if output.is_dir() or not output.parent.is_dir():
            print(f"  Can't create a file at {output}. Try again.")
            continue
        if output.exists():
            reply = input(f"  {output} already exists. Replace it? [y/N] ")
            if reply.strip().lower() not in ("y", "yes"):
                continue
        return output


def ask_questions():
    try:
        import readline  # noqa: F401  (makes arrow keys work while typing)
    except ImportError:
        pass
    try:
        folder = ask_folder()
        return folder, ask_output(folder)
    except (KeyboardInterrupt, EOFError):
        sys.exit("\nCancelled.")


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, epilog="Run it with no arguments to be asked for everything."
    )
    parser.add_argument(
        "folder", type=Path, nargs="?", help="folder of .eml files (includes subfolders)"
    )
    parser.add_argument(
        "output", type=Path, nargs="?", help="mbox file to create (default: <folder name>.mbox)"
    )
    parser.add_argument("-f", "--force", action="store_true", help="overwrite an existing output file")
    args = parser.parse_args()

    if args.folder is None:
        if args.force:
            parser.error("--force needs a folder")
        folder, output = ask_questions()
    else:
        folder, output = args.folder, args.output or default_output(args.folder)
        if not folder.is_dir():
            parser.error(f"not a folder: {folder}")
        if output.is_dir():
            parser.error(f"output is a folder: {output}")
        if output.exists() and not args.force:
            parser.error(f"{output} already exists (use --force to overwrite)")

    try:
        written, skipped = convert(folder, output)
    except OSError as err:
        sys.exit(f"Failed: {err}")
    if not written:
        sys.exit(f"No usable .eml files found in {folder}")
    print(f"Wrote {written} message(s) to {output.resolve()}" + (f", skipped {skipped}" if skipped else ""))
    return 1 if skipped else 0


if __name__ == "__main__":
    sys.exit(main())
