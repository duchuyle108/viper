import paramiko


def try_ssh_login(
    host: str,
    port: int,
    username: str,
    password: str,
) -> bool:
    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())

    try:
        client.connect(
            hostname=host,
            port=port,
            username=username,
            password=password,
            timeout=5,
            auth_timeout=5,
            banner_timeout=5,
            look_for_keys=False,
            allow_agent=False,
        )

        return True

    except Exception:
        return False

    finally:
        client.close()