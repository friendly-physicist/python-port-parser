import socket, argparse, json, sys, ipaddress
from concurrent.futures import ThreadPoolExecutor, as_completed
import struct
import errno
import threading

def parse_args():
    parser = argparse.ArgumentParser()
    parser.add_argument("target")
    parser.add_argument(
        "-p", "--ports",
        default="1-1024",
        help="Ports to scan: 22,80,443 or 1-1024 (default: 1-1024)"
    )
    parser.add_argument("--scan-type", default="connect")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--output")
    parser.add_argument("--threads", type=int, default=100)
    parser.add_argument("--timeout", type=float, default=1.0)

    return parser.parse_args()


def resolve_targets(target):
    try: return [str(ipaddress.ip_address(target))]
    except: pass
    try: 
        ips = []
        network = ipaddress.ip_network(target, strict=False)
        for host in network.hosts():
            ips.append(str(host))
        return ips
        
    except: pass
    try: return [str(socket.gethostbyname(target))]
    except: pass

    return []


def parse_ports(spec :str ) -> list[int]:
    ports = []
    if spec == "-p-":
        for i in range(1, 65536):
            ports.append(i)
        return ports

    for part in spec.split(","):
        if "-" in part:
            start, end = part.split("-")
            for i in range(int(start), int(end)+1):
                ports.append(i)
        else:
            ports.append(int(part))
    return ports

def connect_scan(ip, port): 
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    #sock.settimeout(timeout)
    result = sock.connect_ex((ip,port))
    sock.close()

    if result == 0:
        return "open"
    elif result == errno.ECONNREFUSED:
        return "closed"
    else:
        return "filtered"

def main():
    args = parse_args()
    if args.threads < 1:
        raise SystemExit("Threads must be at least 1")

    if args.timeout <= 0:
        raise SystemExit("timeout must be >= 0")

    targets = resolve_targets(args.target)
    ports = parse_ports(args.ports)

    with ThreadPoolExecutor(max_workers=args.threads) as executor:
        futures = [
            executor.submit(connect_scan, ip, port, args.timeout)
            for ip in targets
            for port in targets
        ]
        for future in as_completed(futures):
            ip, port, state = future.result()
            print(ip, port, state)



    for ip in targets:
        for port in ports:
            t = threading.Thread(target=connect_scan(ip,port))
            state = connect_scan(ip, port)
            print(ip, port, state)

            
if __name__ == "__main__":
    main()