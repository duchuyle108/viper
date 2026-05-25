from dataclasses import dataclass
from ipaddress import IPv4Address, IPv4Network, ip_address, ip_network
from typing import Any, Dict, Optional

from app.common.errors import InvalidTopologyError
from app.config.constants import (
    ROLE_ATTACKER,
    ROLE_CLIENT,
    ROLE_EWS,
    ROLE_HMI,
    ROLE_PLC,
    ZONE_CONTROL,
    ZONE_ENTERPRISE,
    ZONE_SUPERVISORY,
)


@dataclass(frozen=True)
class Host:
    name: str
    ip: IPv4Address
    zone: str
    role: str


class Topology:
    def __init__(self, subnets: Dict[str, str], hosts: Dict[str, Any]) -> None:
        self.enterprise_net = self._load_subnet(subnets, ZONE_ENTERPRISE)
        self.supervisory_net = self._load_subnet(subnets, ZONE_SUPERVISORY)
        self.control_net = self._load_subnet(subnets, ZONE_CONTROL)

        self.hosts_by_ip: Dict[IPv4Address, Host] = {}
        self.hosts_by_name: Dict[str, Host] = {}

        self._load_hosts(hosts)

    def _load_subnet(self, subnets: Dict[str, str], name: str) -> IPv4Network:
        if name not in subnets:
            raise InvalidTopologyError(f"Missing subnet: {name}")

        try:
            return ip_network(subnets[name])
        except ValueError as exc:
            raise InvalidTopologyError(f"Invalid subnet {name}: {subnets[name]}") from exc

    def _load_hosts(self, hosts: Dict[str, Any]) -> None:
        self._load_host_group(hosts, ZONE_ENTERPRISE, "clients", ROLE_CLIENT)
        self._load_host_group(hosts, ZONE_ENTERPRISE, "attackers", ROLE_ATTACKER)

        self._load_host_group(hosts, ZONE_SUPERVISORY, "hmis", ROLE_HMI)
        self._load_host_group(hosts, ZONE_SUPERVISORY, "ewss", ROLE_EWS)

        self._load_host_group(hosts, ZONE_CONTROL, "plcs", ROLE_PLC)

    def _load_host_group(
        self,
        hosts: Dict[str, Any],
        zone: str,
        group: str,
        role: str,
    ) -> None:
        zone_obj = hosts.get(zone, {})
        if not isinstance(zone_obj, dict):
            raise InvalidTopologyError(f"Host zone {zone} must be an object")

        group_obj = zone_obj.get(group, {})
        if not isinstance(group_obj, dict):
            raise InvalidTopologyError(f"Host group {zone}.{group} must be an object")

        for name, ip_raw in group_obj.items():
            try:
                ip = ip_address(str(ip_raw))
            except ValueError as exc:
                raise InvalidTopologyError(f"Invalid IP for {name}: {ip_raw}") from exc

            if not isinstance(ip, IPv4Address):
                raise InvalidTopologyError(f"Only IPv4 is supported: {name}={ip_raw}")

            host = Host(
                name=name,
                ip=ip,
                zone=zone,
                role=role,
            )
            self._add_host(host)

    def _add_host(self, host: Host) -> None:
        if host.name in self.hosts_by_name:
            raise InvalidTopologyError(f"Duplicate host name: {host.name}")

        if host.ip in self.hosts_by_ip:
            raise InvalidTopologyError(f"Duplicate host IP: {host.ip}")

        if not self.is_ip_in_zone(host.ip, host.zone):
            raise InvalidTopologyError(
                f"Host {host.name}={host.ip} is outside zone {host.zone}"
            )

        self.hosts_by_name[host.name] = host
        self.hosts_by_ip[host.ip] = host

    def get_host(self, ip_raw: str) -> Optional[Host]:
        try:
            ip = ip_address(ip_raw)
        except ValueError:
            return None

        if not isinstance(ip, IPv4Address):
            return None

        return self.hosts_by_ip.get(ip)

    def get_zone(self, ip_raw: str) -> Optional[str]:
        try:
            ip = ip_address(ip_raw)
        except ValueError:
            return None

        if not isinstance(ip, IPv4Address):
            return None

        if ip in self.enterprise_net:
            return ZONE_ENTERPRISE

        if ip in self.supervisory_net:
            return ZONE_SUPERVISORY

        if ip in self.control_net:
            return ZONE_CONTROL

        return None

    def is_ip_in_zone(self, ip: IPv4Address, zone: str) -> bool:
        if zone == ZONE_ENTERPRISE:
            return ip in self.enterprise_net

        if zone == ZONE_SUPERVISORY:
            return ip in self.supervisory_net

        if zone == ZONE_CONTROL:
            return ip in self.control_net

        return False

    def get_supervisory_host_names(self) -> list[str]:
        return [
            host.name
            for host in self.hosts_by_name.values()
            if host.zone == ZONE_SUPERVISORY
               and host.role in {ROLE_HMI, ROLE_EWS}
        ]

    def get_plc_names(self) -> list[str]:
        return [
            host.name
            for host in self.hosts_by_name.values()
            if host.zone == ZONE_CONTROL
               and host.role == ROLE_PLC
        ]