#!/usr/bin/env python3
import ipaddress
import math
from dataclasses import dataclass
from typing import List, Optional, Tuple


# ---------- Helpers ----------
def parse_ip_mask_or_cidr(s: str) -> ipaddress.IPv4Network:
    s = s.strip()
    if " " in s:
        ip_str, mask_str = s.split()
        return ipaddress.IPv4Network(f"{ip_str}/{mask_str}", strict=False)
    return ipaddress.IPv4Network(s, strict=False)


def usable_host_range(net: ipaddress.IPv4Network) -> Tuple[Optional[ipaddress.IPv4Address], Optional[ipaddress.IPv4Address], int]:
    if net.prefixlen >= 31:
        return None, None, 0
    return net.network_address + 1, net.broadcast_address - 1, net.num_addresses - 2


def needed_prefix_for_hosts(hosts: int) -> int:
    total = hosts + 2
    bits = math.ceil(math.log2(total))
    return 32 - bits


def mask_from_prefix(prefix: int) -> str:
    return str(ipaddress.IPv4Network(f"0.0.0.0/{prefix}").netmask)


# ---------- VLAN / VLSM ----------
@dataclass
class VlanRequest:
    vlan_id: int
    name: str
    hosts_needed: int


@dataclass
class VlanAllocation:
    vlan_id: int
    name: str
    network: ipaddress.IPv4Network
    first_ip: Optional[ipaddress.IPv4Address]
    last_ip: Optional[ipaddress.IPv4Address]
    hosts: int
    gateway: Optional[ipaddress.IPv4Address]


def vlsm_allocate(base: ipaddress.IPv4Network, vlans: List[VlanRequest]) -> List[VlanAllocation]:
    vlans = sorted(vlans, key=lambda v: v.hosts_needed, reverse=True)
    current_ip = int(base.network_address)
    end_ip = int(base.broadcast_address)
    allocations = []

    for v in vlans:
        prefix = needed_prefix_for_hosts(v.hosts_needed)
        if prefix < base.prefixlen:
            prefix = base.prefixlen

        block = 1 << (32 - prefix)
        aligned = (current_ip + block - 1) // block * block
        subnet = ipaddress.IPv4Network((aligned, prefix))

        if int(subnet.broadcast_address) > end_ip:
            raise ValueError("Nuk ka hapësirë për këtë VLAN.")

        first, last, count = usable_host_range(subnet)
        allocations.append(VlanAllocation(
            vlan_id=v.vlan_id,
            name=v.name,
            network=subnet,
            first_ip=first,
            last_ip=last,
            hosts=count,
            gateway=first
        ))

        current_ip = aligned + block

    return sorted(allocations, key=lambda x: x.vlan_id)


def print_vlans(vlans: List[VlanAllocation]):
    print("\nVLAN PLAN (VLSM)")
    print("-" * 85)
    print(f"{'VLAN':<6}{'NAME':<15}{'SUBNET':<20}{'FIRST IP':<16}{'LAST IP':<16}{'HOSTS':<6}")
    print("-" * 85)
    for v in vlans:
        print(f"{v.vlan_id:<6}{v.name:<15}{str(v.network):<20}{str(v.first_ip):<16}{str(v.last_ip):<16}{v.hosts:<6}")
    print("-" * 85)


# ---------- Tasks ----------
def task_a():
    net = parse_ip_mask_or_cidr(input("IP + mask (p.sh 192.168.0.12/16): "))
    print("\nNetwork ID :", net.network_address)
    print("Broadcast  :", net.broadcast_address)


def task_b():
    net = parse_ip_mask_or_cidr(input("Network ID (p.sh 192.168.0.0/16): "))
    first, last, hosts = usable_host_range(net)
    print("\nIP parë    :", first)
    print("IP fundit  :", last)
    print("Nr hostesh :", hosts)


def task_c():
    base = parse_ip_mask_or_cidr(input("Network bazë (p.sh 192.168.0.0/16): "))
    n = int(input("Numri i subneteve: "))
    extra_bits = math.ceil(math.log2(n))
    new_prefix = base.prefixlen + extra_bits

    print(f"\nSubnet mask e re: {mask_from_prefix(new_prefix)} (/{new_prefix})\n")
    for i, sn in enumerate(base.subnets(new_prefix=new_prefix)):
        if i >= n:
            break
        first, last, hosts = usable_host_range(sn)
        print(f"Subnet {i+1}: {sn.network_address} - {sn.broadcast_address} | Hosts: {hosts}")


def task_d():
    hosts = int(input("Sa hoste duhen? "))
    prefix = needed_prefix_for_hosts(hosts)
    print("\nPrefix minimal :", f"/{prefix}")
    print("Subnet mask   :", mask_from_prefix(prefix))


def task_e_vlan():
    base = parse_ip_mask_or_cidr(input("Network bazë VLAN (p.sh 10.0.0.0/16): "))
    n = int(input("Numri i VLAN-eve: "))
    requests = []

    for i in range(n):
        print(f"\nVLAN {i+1}")
        vlan_id = int(input("VLAN ID: "))
        name = input("Emri: ")
        hosts = int(input("Hoste të nevojshme: "))
        requests.append(VlanRequest(vlan_id, name, hosts))

    vlans = vlsm_allocate(base, requests)
    print_vlans(vlans)


# ---------- Main ----------
def main():
    while True:
        print("""
IPv4 TCP/IP Calculator

1) IP + SubnetMask → Network ID & Broadcast
2) Network ID → IP parë, IP fundit, Nr hostesh
3) Network ID + nr subneteve → subnetim
4) Subnet minimal për X hoste
5) VLAN Planner (VLSM)

0) Dalje
""")
        c = input("Zgjidh: ")
        try:
            if c == "1": task_a()
            elif c == "2": task_b()
            elif c == "3": task_c()
            elif c == "4": task_d()
            elif c == "5": task_e_vlan()
            elif c == "0": break
            else: print("Opsion i pavlefshëm.")
        except Exception as e:
            print("Gabim:", e)


if __name__ == "__main__":
    main()
