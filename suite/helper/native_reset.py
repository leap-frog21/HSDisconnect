#!/usr/bin/python3 -I
"""One-shot experiment for a specific, preverified IPv4 TCP socket."""
import ctypes as c
import ipaddress
import json
import os
import select
import socket
import struct
import subprocess
import sys
import time

pcap = c.CDLL('/usr/lib/libpcap.A.dylib')

def bind_api(name, result, *args):
    fn = getattr(pcap, name)
    fn.restype, fn.argtypes = result, args
    return fn

ptr, integer = c.c_void_p, c.c_int
create = bind_api('pcap_create', ptr, c.c_char_p, ptr)
immediate = bind_api('pcap_set_immediate_mode', integer, ptr, integer)
activate = bind_api('pcap_activate', integer, ptr)
datalink = bind_api('pcap_datalink', integer, ptr)
fileno = bind_api('pcap_get_selectable_fd', integer, ptr)
next_packet = bind_api('pcap_next_ex', integer, ptr, c.POINTER(ptr), c.POINTER(ptr))
inject = bind_api('pcap_inject', integer, ptr, ptr, c.c_size_t)
close = bind_api('pcap_close', None, ptr)

def checksum(data):
    total = sum(struct.unpack(f'!{len(data) // 2}H', data))
    while total >> 16:
        total = (total & 0xffff) + (total >> 16)
    return (~total) & 0xffff

def established(pid, connection):
    result = subprocess.run(
        ['/usr/sbin/lsof', '-nP', '-a', '-p', pid, '-iTCP', '-sTCP:ESTABLISHED', '-Fn'],
        capture_output=True, text=True,
    )
    return result.stdout.splitlines().count('n' + connection) == 1

def open_capture(interface):
    errors = c.create_string_buffer(256)
    handle = create(interface.encode(), errors)
    if not handle:
        raise RuntimeError(errors.value)
    if immediate(handle, 1) or activate(handle) < 0:
        close(handle)
        raise RuntimeError(f'Cannot activate capture on {interface}')
    return handle

def find_ack(handle, addresses, ports):
    link = datalink(handle)
    if link not in (0, 1):
        raise RuntimeError(f'Unsupported capture link type {link}')
    offset = 4 if link == 0 else 14
    deadline = time.monotonic() + 12
    fd = fileno(handle)
    while (remaining := deadline - time.monotonic()) > 0:
        if not select.select([fd], [], [], remaining)[0]:
            break
        header, packet = ptr(), ptr()
        if next_packet(handle, c.byref(header), c.byref(packet)) != 1:
            continue
        caplen = c.c_uint32.from_address(header.value + 2 * c.sizeof(c.c_long)).value
        ip = c.string_at(packet, min(caplen, 128))[offset:]
        if len(ip) < 40 or ip[0] >> 4 != 4 or ip[9] != socket.IPPROTO_TCP or ip[12:20] != addresses:
            continue
        tcp = ip[(ip[0] & 15) * 4:]
        if len(tcp) >= 20 and tcp[:4] == ports and tcp[13] & 16 and not tcp[13] & 7:
            return tcp[8:12]
    raise TimeoutError('No ACK seen for the exact target. No packet sent.')

def main():
    pid, local, remote = json.loads(sys.stdin.readline(512))
    if not all(isinstance(value, str) for value in (pid, local, remote)) or not pid.isdecimal():
        raise RuntimeError("Invalid request")
    caller = os.environ.get("SUDO_UID", "")
    process = subprocess.check_output(
        ["/bin/ps", "-p", pid, "-o", "uid=", "-o", "comm="], text=True,
    ).strip().split(maxsplit=1)
    game = "/Applications/Hearthstone/Hearthstone.app/Contents/MacOS/Hearthstone"
    if not caller or process != [caller, game]:
        raise RuntimeError("Target is not the caller's Hearthstone process")
    connection = f'{local}->{remote}'
    if not pid.isdecimal() or not established(pid, connection):
        raise RuntimeError('Target is no longer uniquely established')
    local_ip, local_port = local.split(':')
    remote_ip, remote_port = remote.split(':')
    addresses = ipaddress.IPv4Address(local_ip).packed + ipaddress.IPv4Address(remote_ip).packed
    ports = struct.pack('!HH', int(local_port), int(remote_port))
    route = subprocess.check_output(['/sbin/route', '-n', 'get', remote_ip], text=True)
    interface = next(line.split()[1] for line in route.splitlines() if 'interface:' in line)
    sender = open_capture('lo0')
    try:
        if datalink(sender) != 0:
            raise RuntimeError('Unexpected loopback link type')
        receiver = open_capture(interface)
        try:
            seq = find_ack(receiver, addresses, ports)
        finally:
            close(receiver)
        if not established(pid, connection):
            raise RuntimeError('Target changed before reset. No packet sent.')
        reversed_addresses = addresses[4:] + addresses[:4]
        tcp = ports[2:] + ports[:2] + seq + bytes.fromhex('000000005004000000000000')
        pseudo = reversed_addresses + struct.pack('!BBH', 0, socket.IPPROTO_TCP, len(tcp))
        tcp = tcp[:16] + struct.pack('!H', checksum(pseudo + tcp)) + tcp[18:]
        ip = struct.pack('!BBHHHBBH', 0x45, 0, 40, 0, 0, 64, socket.IPPROTO_TCP, 0) + reversed_addresses
        ip = ip[:10] + struct.pack('!H', checksum(ip)) + ip[12:]
        frame = struct.pack('=I', socket.AF_INET) + ip + tcp
        if inject(sender, c.create_string_buffer(frame), len(frame)) != len(frame):
            raise RuntimeError('Reset injection failed')
        for _ in range(10):
            if not established(pid, connection):
                print('Exact original TCP connection no longer established after reset.')
                return
            time.sleep(0.2)
        raise RuntimeError('Reset sent but original connection is still established.')
    finally:
        close(sender)

if __name__ == '__main__':
    main()
