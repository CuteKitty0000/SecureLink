# SecureLink — LAN-Only Firewall Enforcement
"""
Ensures all sockets bind exclusively to the LAN interface.
Rejects any connection from non-private IP addresses.
"""
import socket
import ipaddress
from src.utils.logger import log_event

def get_lan_ip() -> str:
    """
    Determine the machine's primary LAN IP.
    Prefers RFC-1918 addresses; falls back to 169.254.x.x (APIPA)
    which is used when two PCs are directly connected via Ethernet with no DHCP.
    """
    import ipaddress
    try:
        # First try: connect outward to find preferred interface
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("10.255.255.255", 1))
        ip = s.getsockname()[0]
        s.close()
        addr = ipaddress.ip_address(ip)
        if addr.is_private or addr.is_link_local:
            return ip
    except Exception:
        pass
    # Fallback: enumerate all local IPs and pick the best one
    try:
        import socket as _s
        hostname = _s.gethostname()
        all_ips = _s.getaddrinfo(hostname, None, _s.AF_INET)
        private_ip = None
        link_local_ip = None
        for item in all_ips:
            ip = item[4][0]
            addr = ipaddress.ip_address(ip)
            if addr.is_private and not addr.is_loopback and private_ip is None:
                private_ip = ip
            elif addr.is_link_local and link_local_ip is None:
                link_local_ip = ip
        return private_ip or link_local_ip or "0.0.0.0"
    except Exception:
        return "0.0.0.0"

def is_private_ip(ip: str) -> bool:
    """Allow RFC-1918 private IPs and 169.254.x.x APIPA link-local (direct Ethernet)."""
    try:
        addr = ipaddress.ip_address(ip)
        return (addr.is_private or addr.is_link_local) and not addr.is_loopback
    except ValueError:
        return False

def enforce_lan_only(sock: socket.socket, peer_addr: tuple) -> bool:
    """
    Call after accept(). Returns True if peer is on LAN.
    Closes socket and logs violation if peer is non-LAN.
    """
    peer_ip = peer_addr[0]
    if not is_private_ip(peer_ip):
        log_event("SECURITY_VIOLATION", f"Non-LAN connection rejected from {peer_ip}", peer_ip)
        try:
            sock.close()
        except Exception:
            pass
        return False
    return True

def get_subnet() -> str:
    """Return local subnet string like '192.168.1.0/24'."""
    ip = get_lan_ip()
    try:
        parts = ip.split(".")
        parts[-1] = "0"
        return ".".join(parts) + "/24"
    except Exception:
        return "192.168.0.0/24"
