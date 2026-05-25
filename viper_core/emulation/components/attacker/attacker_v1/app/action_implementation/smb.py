from app.action_implementation.payloads import generate_so_payload
from app.clients.smb import pseudo_smb_upload, smb_probe as client_smb_probe
from app.core.stealth import get_stealth_profile
from app.utils.randomisation import choose


def smb_probe(
    host_ip: str,
    port: int,
) -> bool:
    return client_smb_probe(
        host=host_ip,
        port=port,
    )


def smb_pseudo_upload(
    host_ip: str,
    port: int,
    stealth_level: int,
) -> int:
    profile = get_stealth_profile(stealth_level)
    size_kb = choose(profile["payload_size_kb"])

    payload = generate_so_payload(size_kb)

    pseudo_smb_upload(
        host=host_ip,
        port=port,
        payload=payload,
    )

    return size_kb
