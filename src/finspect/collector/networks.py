import psutil

def get_network_connection(proc: psutil.Process) -> dict:
    return {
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