import psutil
from os import readlink

def get_network_namespace(pid: int) -> str:
    namespace = readlink(f"/proc/{pid}/ns/net")
    return namespace.split("[")[1].rstrip("]")

def get_network_connection(proc: psutil.Process) -> dict:
    return {
        "namespace": get_network_namespace(proc.pid),
        "net_connections": [
            {
                "family": conn.family.name,
                "type": conn.type.name,
                "local_address": conn.laddr.ip,
                "local_port": conn.laddr.port,
                "remote_address": conn.raddr.ip if conn.raddr else None,
                "remote_port": conn.raddr.port if conn.raddr else None,
                "status": conn.status,
            }
            for conn in proc.net_connections(kind="inet")
        ]
    }