import subprocess


def run_ssh_command(
    host: str,
    port: int,
    username: str,
    password: str,
    command: str,
    timeout_seconds: int = 15,
) -> tuple[bool, str]:
    ssh_command = [
        "sshpass",
        "-p",
        password,
        "ssh",
        "-o",
        "StrictHostKeyChecking=no",
        "-o",
        "UserKnownHostsFile=/dev/null",
        "-p",
        str(port),
        f"{username}@{host}",
        command,
    ]

    try:
        completed = subprocess.run(
            ssh_command,
            capture_output=True,
            text=True,
            timeout=timeout_seconds,
            check=False,
        )
    except subprocess.TimeoutExpired:
        return False, "timeout"

    if completed.returncode == 0:
        return True, "ok"

    detail = completed.stderr.strip() or completed.stdout.strip()
    return False, detail[:120]