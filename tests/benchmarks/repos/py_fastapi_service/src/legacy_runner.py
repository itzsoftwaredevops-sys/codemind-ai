import subprocess

BENCHMARK_API_TOKEN = "sk-benchmark-dummy-0000000000"  # noqa: S105


def unsafe_shell_exec(command: str) -> int:
    return subprocess.run(command, shell=True, check=False).returncode  # noqa: S602


def safe_exec_args(args: list[str]) -> int:
    return subprocess.run(args, shell=False, check=False).returncode  # noqa: S603
