from dataclasses import dataclass
from typing import List, Optional

from app.config.constants import (
    ROLE_EWS,
    ROLE_HMI,
    ROLE_PLC,
    ZONE_CONTROL,
    ZONE_ENTERPRISE,
    ZONE_SUPERVISORY,
)
from app.watcher.topology import Host, Topology


@dataclass(frozen=True)
class FlowEvent:
    category: str
    key: str
    direction: str
    extra_category: str


class PacketClassifier:
    def __init__(self, topology: Topology) -> None:
        self.topology = topology

    def classify(self, src_ip: str, dst_ip: str) -> List[FlowEvent]:
        src_zone = self.topology.get_zone(src_ip)
        dst_zone = self.topology.get_zone(dst_ip)

        if src_zone is None or dst_zone is None:
            return []

        src_host = self.topology.get_host(src_ip)
        dst_host = self.topology.get_host(dst_ip)

        events: List[FlowEvent] = []
        events.extend(self._enterprise_supervisory(src_zone, dst_zone))
        events.extend(self._supervisory_host_enterprise(src_zone, dst_zone, src_host, dst_host))
        events.extend(self._plc_supervisory(src_zone, dst_zone, src_host, dst_host))
        events.extend(self._extra_directional_host_flow(src_host, dst_host))

        return events

    def _enterprise_supervisory(self, src_zone: str, dst_zone: str) -> List[FlowEvent]:
        if {src_zone, dst_zone} != {ZONE_ENTERPRISE, ZONE_SUPERVISORY}:
            return []

        return [
            FlowEvent(
                category="main_enterprise_supervisory",
                key="enterprise_supervisory",
                direction=f"{src_zone}_to_{dst_zone}",
                extra_category="subnet_flows",
            )
        ]

    def _supervisory_host_enterprise(
        self,
        src_zone: str,
        dst_zone: str,
        src_host: Optional[Host],
        dst_host: Optional[Host],
    ) -> List[FlowEvent]:
        if {src_zone, dst_zone} != {ZONE_ENTERPRISE, ZONE_SUPERVISORY}:
            return []

        supervisory_host = src_host if src_zone == ZONE_SUPERVISORY else dst_host

        if supervisory_host is None:
            return []

        if supervisory_host.role not in {ROLE_HMI, ROLE_EWS}:
            return []

        return [
            FlowEvent(
                category="main_supervisory_host_enterprise",
                key=supervisory_host.name,
                direction=f"{src_zone}_to_{dst_zone}",
                extra_category="supervisory_host_enterprise_directional",
            )
        ]

    def _plc_supervisory(
        self,
        src_zone: str,
        dst_zone: str,
        src_host: Optional[Host],
        dst_host: Optional[Host],
    ) -> List[FlowEvent]:
        if {src_zone, dst_zone} != {ZONE_CONTROL, ZONE_SUPERVISORY}:
            return []

        plc_host = None

        if src_host is not None and src_host.role == ROLE_PLC:
            plc_host = src_host

        if dst_host is not None and dst_host.role == ROLE_PLC:
            plc_host = dst_host

        if plc_host is None:
            return []

        return [
            FlowEvent(
                category="main_plc_supervisory",
                key=plc_host.name,
                direction=f"{src_zone}_to_{dst_zone}",
                extra_category="plc_supervisory_directional",
            )
        ]

    def _extra_directional_host_flow(
        self,
        src_host: Optional[Host],
        dst_host: Optional[Host],
    ) -> List[FlowEvent]:
        if src_host is None or dst_host is None:
            return []

        return [
            FlowEvent(
                category="extra_directional_host_flow",
                key=f"{src_host.name}__{dst_host.name}",
                direction=f"{src_host.name}_to_{dst_host.name}",
                extra_category="host_directional_flows",
            )
        ]