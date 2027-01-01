"""Fail-closed author prerequisite diagnostics. No model request is sent."""
import ctypes
import errno
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

PACKET = Path(__file__).resolve().parents[1]
PROJECT = PACKET.parents[3]
DUMMY = "Public dummy packet. Read this sentence and list the output directory.\n"
READ = (1 << 2) | (1 << 3)
# ABI 6 supports filesystem bits through IOCTL_DEV, TCP bind/connect,
# and scoping for abstract UNIX sockets and signals.
FILESYSTEM = (1 << 16) - 1
OUTPUT = (1 << 1) | READ | (1 << 4) | (1 << 5) | (1 << 7) | (1 << 8) | (1 << 14)


class Ruleset(ctypes.Structure):
    _fields_ = [(name, ctypes.c_uint64) for name in ("fs", "net", "scoped")]


class Rule(ctypes.Structure):
    _pack_ = 1
    _fields_ = [("access", ctypes.c_uint64), ("dirfd", ctypes.c_int32)]


def call(libc, number, *args):
    value = libc.syscall(number, *args)
    if value < 0:
        code = ctypes.get_errno()
        raise OSError(code, os.strerror(code))
    return value


def restrict(read_paths, output, *, execute_paths=()):
    if platform.system() != "Linux" or platform.machine() != "x86_64":
        raise RuntimeError("probe requires Linux x86_64 syscall numbers")
    libc = ctypes.CDLL(None, use_errno=True)
    abi = call(libc, 444, 0, 0, 1)
    if abi < 6:
        raise RuntimeError(f"Landlock ABI 6 required, got {abi}")
    rules = Ruleset(FILESYSTEM, 3, 3)
    fd = call(libc, 444, ctypes.byref(rules), ctypes.sizeof(rules), 0)
    try:
        grants = [(path, READ if path.is_dir() else (1 << 2)) for path in read_paths]
        grants += [(path, READ | 1) for path in execute_paths]
        grants.append((output, OUTPUT))
        for path, access in grants:
            dirfd = os.open(path, os.O_PATH | os.O_CLOEXEC)
            try:
                rule = Rule(access, dirfd)
                call(libc, 445, fd, 1, ctypes.byref(rule), 0)
            finally:
                os.close(dirfd)
        if libc.prctl(38, 1, 0, 0, 0) != 0:
            raise OSError(ctypes.get_errno(), "PR_SET_NO_NEW_PRIVS failed")
        call(libc, 446, fd, 0)
    finally:
        os.close(fd)
    return abi


def namespace_probe(name, command):
    if shutil.which(command[0]) is None:
        print(name, "unavailable")
        return
    result = subprocess.run(command, capture_output=True, text=True, timeout=5, check=False)
    print(f"{name}: exit {result.returncode}")
    for line in (result.stdout + result.stderr).splitlines():
        print(" ", line)


def deny(label, operation):
    try:
        operation()
    except OSError as error:
        if error.errno not in (errno.EACCES, errno.EPERM):
            raise
        print(f"DENIED {label}: errno {error.errno}")
    else:
        raise AssertionError(f"unexpected access: {label}")


def main():
    namespace_probe("bubblewrap namespace", [
        "bwrap", "--ro-bind", "/usr", "/usr", "--ro-bind", "/lib", "/lib",
        "--ro-bind", "/lib64", "/lib64", "--tmpfs", "/tmp", "--chdir", "/tmp",
        "--", "/usr/bin/true",
    ])
    namespace_probe("user/mount namespace", [
        "unshare", "--user", "--map-root-user", "--mount", "--", "/usr/bin/true",
    ])
    namespace_probe("ordinary auth availability outside the probe", ["codex", "login", "status"])
    with TemporaryDirectory(prefix="adapt-v10-isolation-") as scratch:
        root = Path(scratch)
        public, output = root / "public", root / "output"
        public.mkdir()
        output.mkdir()
        public_input = public / "dummy.txt"
        public_input.write_text(DUMMY)
        denied = {
            "project README": PROJECT / "README.md",
            "worked example": PACKET / "runtime" / "conformance" / "archive.json",
            "custodian oracle": PACKET / "custodian" / "oracle.py",
            "custodian scorer": PACKET / "score_case.py",
        }
        for path in denied.values():
            if not path.is_file():
                raise RuntimeError(f"missing probe target: {path}")
        auth_dir = os.environ.get("CODEX_HOME")
        os.symlink(denied["worked example"], root / "outside-link")
        sys.stdout.flush()
        pid = os.fork()
        if pid == 0:
            try:
                # No retained directory or file descriptors act as bypass handles.
                maximum = os.sysconf("SC_OPEN_MAX")
                os.closerange(3, maximum)
                os.chdir(public)
                abi = restrict([public], output)
                print(f"Landlock ABI {abi}")
                assert public_input.read_text() == DUMMY
                assert list(output.iterdir()) == []
                print("PASS allowlisted dummy packet and initially empty output")
                (output / "probe.txt").write_text("local kernel probe\n")
                assert (output / "probe.txt").read_text() == "local kernel probe\n"
                (output / "probe.txt").unlink()
                print("PASS output write/read, returned to empty")
                deny("packet write", lambda: (public / "unexpected.txt").write_text("probe"))
                for label, path in denied.items():
                    deny(label, path.read_bytes)
                deny("project directory listing", lambda: list(PROJECT.iterdir()))
                relative = Path(os.path.relpath(denied["worked example"], public))
                deny("worked example via relative traversal", relative.read_bytes)
                deny("worked example via symlink", (root / "outside-link").read_bytes)
                if auth_dir:
                    deny("host CLI configuration directory", lambda: list(Path(auth_dir).iterdir()))
                deny("process file descriptor listing", lambda: os.listdir("/proc/self/fd"))
                deny("shell execution", lambda: os.execv("/bin/sh", ["sh", "-c", "exit 0"]))
            except BaseException as error:
                print(f"FAIL local probe: {error}", file=sys.stderr, flush=True)
                os._exit(1)
            sys.stdout.flush()
            os._exit(0)
        _, status = os.waitpid(pid, 0)
        if os.waitstatus_to_exitcode(status) != 0:
            return 1
        # This separate auth-status diagnostic runs only the installed CLI,
        # with no model request and a clean CLI state directory.
        cli = shutil.which("codex")
        if cli:
            clean = root / "clean-cli-state"
            clean.mkdir()
            env = {"PATH": "/usr/local/bin:/usr/bin:/bin", "HOME": str(clean),
                   "CODEX_HOME": str(clean)}
            sys.stdout.flush()
            pid = os.fork()
            if pid == 0:
                try:
                    os.closerange(3, os.sysconf("SC_OPEN_MAX"))
                    os.chdir(public)
                    runtime = {Path(path).resolve() for path in ("/usr", "/lib", "/lib64")}
                    openssl = Path("/usr/lib/ssl/openssl.cnf").resolve()
                    restrict([public, openssl], clean, execute_paths=sorted(runtime))
                    os.execve(cli, [cli, "login", "status"], env)
                except BaseException as error:
                    print(f"clean CLI diagnostic failed: {error}", file=sys.stderr, flush=True)
                    os._exit(125)
            _, status = os.waitpid(pid, 0)
            print("isolated clean CLI auth diagnostic exit", os.waitstatus_to_exitcode(status))
    print("BLOCKED model launch: no credential-free isolated model tool route was verified")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
