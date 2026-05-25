import random
import shlex
import subprocess

from app.action_implementation.payloads import generate_st_program


def run_ssh_command(
    host_ip: str,
    username: str,
    password: str,
    command: str,
    port: int = 22,
) -> None:
    ssh_command = [
        "sshpass",
        "-p",
        password,
        "ssh",
        "-o",
        "StrictHostKeyChecking=no",
        "-o",
        "UserKnownHostsFile=/dev/null",
        "-o",
        "ConnectTimeout=5",
        "-p",
        str(port),
        f"{username}@{host_ip}",
        command,
    ]

    subprocess.run(
        ssh_command,
        check=False,
        timeout=15,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )


def run_remote_plcctl(
    host_ip: str,
    username: str,
    password: str,
    args: list[str],
    port: int = 22,
) -> None:
    command = "plcctl " + " ".join(
        shlex.quote(arg)
        for arg in args
    )

    run_ssh_command(
        host_ip=host_ip,
        username=username,
        password=password,
        command=command,
        port=port,
    )


def run_remote_command(
    host_ip: str,
    username: str,
    password: str,
    command: str,
    port: int = 22,
) -> None:
    run_ssh_command(
        host_ip=host_ip,
        username=username,
        password=password,
        command=command,
        port=port,
    )


def explore_filesystem(
    host_ip: str,
    username: str,
    password: str,
    port: int = 22,
) -> None:
    command = random.choice([
        "ls -la /",
        "ls -la /tmp",
        "ls -la /etc",
        "find /tmp -maxdepth 1 -type f",
        "ps aux",
        "id",
    ])

    run_remote_command(
        host_ip=host_ip,
        username=username,
        password=password,
        command=command,
        port=port,
    )


def system_recon(
    host_ip: str,
    username: str,
    password: str,
    port: int = 22,
) -> None:
    commands = [
        "whoami",
        "hostname",
        "id",
        "ps aux",
        "ls -la /tmp",
        "ls -la /etc",
        "find /tmp -maxdepth 1",
        "netstat -an || ss -tunap",
        "ip addr",
    ]

    selected = random.sample(
        commands,
        k=random.randint(2, 5),
    )

    joined = " ; ".join(selected)

    run_remote_command(
        host_ip=host_ip,
        username=username,
        password=password,
        command=joined,
        port=port,
    )


def craft_st_on_ews(
    host_ip: str,
    username: str,
    password: str,
    port: int = 22,
) -> None:
    filename = f"/tmp/logic_{random.randint(1000, 9999)}.st"
    content = generate_st_program()

    command = (
        f"printf %s {shlex.quote(content)} > {shlex.quote(filename)} "
        f"&& ls -l {shlex.quote(filename)} "
        f"&& rm -f {shlex.quote(filename)}"
    )

    run_ssh_command(
        host_ip=host_ip,
        username=username,
        password=password,
        command=command,
        port=port,
    )