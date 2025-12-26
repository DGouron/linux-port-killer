"""Port scanning module using ss command."""

import subprocess
import re
from dataclasses import dataclass


@dataclass
class PortInfo:
    """Information about a listening port."""
    port: int
    pid: int
    process_name: str
    protocol: str
    local_address: str

    @property
    def display_name(self) -> str:
        """Return formatted display name."""
        return f"{self.process_name} (PID: {self.pid})"


def get_listening_ports() -> list[PortInfo]:
    """
    Get all listening TCP ports using the ss command.

    Returns:
        List of PortInfo objects for each listening port.
    """
    ports = []

    try:
        result = subprocess.run(
            ["ss", "-tlnp"],
            capture_output=True,
            text=True,
            timeout=5
        )

        if result.returncode != 0:
            return ports

        lines = result.stdout.strip().split("\n")

        # Skip header line
        for line in lines[1:]:
            port_info = _parse_ss_line(line)
            if port_info:
                ports.append(port_info)

    except (subprocess.TimeoutExpired, FileNotFoundError):
        pass

    return sorted(ports, key=lambda p: p.port)


def _parse_ss_line(line: str) -> PortInfo | None:
    """
    Parse a single line from ss output.

    Example line:
    LISTEN 0 4096 127.0.0.1:3000 0.0.0.0:* users:(("node",pid=12345,fd=20))
    """
    parts = line.split()

    if len(parts) < 5 or parts[0] != "LISTEN":
        return None

    # Extract local address (format: ip:port or [ipv6]:port)
    local_addr = parts[3]

    # Handle IPv6 addresses like [::1]:port or [::]:port
    if local_addr.startswith("["):
        match = re.match(r'\[([^\]]+)\]:(\d+)', local_addr)
        if match:
            address = match.group(1)
            port = int(match.group(2))
        else:
            return None
    else:
        # IPv4 format: ip:port
        addr_parts = local_addr.rsplit(":", 1)
        if len(addr_parts) != 2:
            return None
        address = addr_parts[0]
        try:
            port = int(addr_parts[1])
        except ValueError:
            return None

    # Extract process info from users:(("name",pid=123,fd=4))
    process_name = "unknown"
    pid = 0

    # Find the users:(...) part
    users_match = re.search(r'users:\(\(([^)]+)\)\)', line)
    if users_match:
        users_content = users_match.group(1)

        # Extract process name (quoted)
        name_match = re.search(r'"([^"]+)"', users_content)
        if name_match:
            process_name = name_match.group(1)

        # Extract PID
        pid_match = re.search(r'pid=(\d+)', users_content)
        if pid_match:
            pid = int(pid_match.group(1))

    if pid == 0:
        return None

    return PortInfo(
        port=port,
        pid=pid,
        process_name=process_name,
        protocol="tcp",
        local_address=address
    )


def kill_process(pid: int) -> bool:
    """
    Kill a process by PID.

    Args:
        pid: Process ID to kill.

    Returns:
        True if successful, False otherwise.
    """
    try:
        result = subprocess.run(
            ["kill", "-9", str(pid)],
            capture_output=True,
            timeout=5
        )
        return result.returncode == 0
    except (subprocess.TimeoutExpired, FileNotFoundError):
        return False


def filter_ports(ports: list[PortInfo], query: str) -> list[PortInfo]:
    """
    Filter ports by search query.

    Args:
        ports: List of PortInfo objects.
        query: Search string (matches port number or process name).

    Returns:
        Filtered list of PortInfo objects.
    """
    if not query:
        return ports

    query = query.lower()

    return [
        p for p in ports
        if query in str(p.port) or query in p.process_name.lower()
    ]
