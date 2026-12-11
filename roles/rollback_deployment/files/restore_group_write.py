"""Restore group write permission on paths restored by a rollback.

Usage: python3 restore_group_write.py <ioc_dir>  (relative paths on stdin)

Each path is resolved one component at a time relative to <ioc_dir> using
O_NOFOLLOW, so symlinks (including symlinked parent directories) are never
followed. Only regular files and directories are modified; symlinks, missing
paths and other file types are skipped. Parent directories inside <ioc_dir> are
updated too, since git may have created them.

Must stay compatible with the EL8 platform python (3.6).
"""

import os
import stat
import sys

DIR_FLAGS = os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC
NOFOLLOW_DIR = DIR_FLAGS | os.O_NOFOLLOW
NOFOLLOW_FILE = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC


def add_group_write(fd):
    mode = stat.S_IMODE(os.fstat(fd).st_mode)
    if mode & stat.S_IWGRP:
        return 0
    os.fchmod(fd, mode | stat.S_IWGRP)
    return 1


def open_component(parent_fd, name):
    """Open a directory or regular file without following symlinks."""
    try:
        st = os.lstat(name, dir_fd=parent_fd)
    except FileNotFoundError:
        return None
    if stat.S_ISDIR(st.st_mode):
        flags = NOFOLLOW_DIR
    elif stat.S_ISREG(st.st_mode):
        flags = NOFOLLOW_FILE
    else:
        return None
    try:
        fd = os.open(name, flags, dir_fd=parent_fd)
    except OSError:
        return None
    # Guard against the path being swapped between lstat and open.
    fst = os.fstat(fd)
    if (fst.st_dev, fst.st_ino) != (st.st_dev, st.st_ino):
        os.close(fd)
        return None
    return fd


def process(root_fd, rel_path, done):
    parts = [p for p in rel_path.split("/") if p not in ("", ".")]
    if not parts or ".." in parts:
        return 0
    changed = 0
    parent_fd = os.dup(root_fd)
    try:
        for i, name in enumerate(parts):
            fd = open_component(parent_fd, name)
            if fd is None:
                return changed
            if i < len(parts) - 1 and not stat.S_ISDIR(os.fstat(fd).st_mode):
                os.close(fd)
                return changed
            key = "/".join(parts[: i + 1])
            if key not in done:
                done.add(key)
                changed += add_group_write(fd)
            os.close(parent_fd)
            parent_fd = fd
    finally:
        os.close(parent_fd)
    return changed


def main():
    root_fd = os.open(sys.argv[1], DIR_FLAGS)
    done = set()
    changed = 0
    try:
        for line in sys.stdin.read().splitlines():
            changed += process(root_fd, line, done)
    finally:
        os.close(root_fd)
    print(f"changed={changed}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
