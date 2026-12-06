#!/usr/bin/env python3
# Fetch flatpak permissions for a given app ID from the Flathub remote.
# Outputs a tab-separated line: appid\tpermissions_json
#
# The permissions JSON contains:
#   - filesystems: list of filesystem access strings
#   - sockets: list of socket access strings
#   - devices: list of device access strings
#   - shared: list of shared resources
#   - session_bus: list of session bus policies
#   - system_bus: list of system bus policies

import json
import os
import select
import subprocess
import sys
import time

# Hard cap on how much of `flatpak remote-info` we will ever hold in memory, and
# how long the child may run. The metadata dump comes from a configured/remote
# source, so it is untrusted input: without a byte bound a hostile or broken
# remote could stream an arbitrarily large document into this process (and then
# into the panel's StdioCollector) within the timeout. Fail closed on overflow.
MAX_OUTPUT_BYTES = 256 * 1024
TIMEOUT_SECONDS = 15
READ_CHUNK = 8192


class OutputTooLarge(Exception):
    """The child produced more than MAX_OUTPUT_BYTES; the run was aborted."""


def run_bounded(argv, limit, timeout):
    """Run argv and return (stdout_text, returncode), reading at most `limit` bytes.

    stdout is streamed in fixed-size chunks with a shared deadline rather than
    collected by a buffering helper: the cap is enforced as the bytes arrive, so
    memory use stays bounded no matter what the child writes.
    stderr is discarded (never buffered), so only stdout can grow. On overflow
    or timeout the child is killed and the exception propagates; callers treat
    that as a failed lookup.
    """
    proc = subprocess.Popen(
        argv,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
    )
    deadline = time.monotonic() + timeout
    chunks = []
    total = 0
    try:
        fd = proc.stdout.fileno()
        while True:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise subprocess.TimeoutExpired(argv, timeout)
            ready, _, _ = select.select([fd], [], [], remaining)
            if not ready:
                raise subprocess.TimeoutExpired(argv, timeout)
            # Never ask for more than one byte past the cap: that is enough to
            # notice an overflow without ever holding the overflow.
            chunk = os.read(fd, min(READ_CHUNK, limit + 1 - total))
            if not chunk:
                break
            total += len(chunk)
            if total > limit:
                raise OutputTooLarge()
            chunks.append(chunk)
        remaining = deadline - time.monotonic()
        try:
            returncode = proc.wait(timeout=max(remaining, 0.1))
        except subprocess.TimeoutExpired:
            raise subprocess.TimeoutExpired(argv, timeout)
    except BaseException:
        proc.kill()
        proc.wait()
        raise
    finally:
        if proc.stdout is not None:
            proc.stdout.close()
    return b"".join(chunks).decode("utf-8", "replace"), returncode

def parse_flatpak_metadata(text):
    """Parse flatpak remote-info --show-metadata output into a dict."""
    sections = {}
    current_section = None
    current_data = {}
    
    for line in text.split('\n'):
        line = line.strip()
        if not line:
            continue
        if line.startswith('[') and line.endswith(']'):
            if current_section:
                sections[current_section] = current_data
            current_section = line[1:-1]
            current_data = {}
        elif '=' in line and current_section:
            key, value = line.split('=', 1)
            current_data[key.strip()] = value.strip()
    
    if current_section:
        sections[current_section] = current_data
    
    return sections

def extract_permissions(sections):
    """Extract permission info from parsed metadata sections."""
    perms = {
        'filesystems': [],
        'sockets': [],
        'devices': [],
        'shared': [],
        'session_bus': [],
        'system_bus': [],
    }
    
    context = sections.get('Context', {})
    
    # Filesystems
    if 'filesystems' in context:
        perms['filesystems'] = [fs.strip() for fs in context['filesystems'].split(';') if fs.strip()]
    
    # Sockets
    if 'sockets' in context:
        perms['sockets'] = [s.strip() for s in context['sockets'].split(';') if s.strip()]
    
    # Devices
    if 'devices' in context:
        perms['devices'] = [d.strip() for d in context['devices'].split(';') if d.strip()]
    
    # Shared
    if 'shared' in context:
        perms['shared'] = [s.strip() for s in context['shared'].split(';') if s.strip()]
    
    # Session Bus Policy
    session_bus = sections.get('Session Bus Policy', {})
    for key, value in session_bus.items():
        perms['session_bus'].append(f"{key}={value}")
    
    # System Bus Policy (if present)
    system_bus = sections.get('System Bus Policy', {})
    for key, value in system_bus.items():
        perms['system_bus'].append(f"{key}={value}")
    
    return perms

def format_permission_chips(perms):
    """Convert permissions to human-readable chip labels."""
    chips = []
    
    # Filesystem access
    for fs in perms['filesystems']:
        if fs == 'host':
            chips.append(('🔓', 'Host FS'))
        elif fs.startswith('xdg-'):
            if 'create' in fs or 'ro' in fs:
                chips.append(('📁', fs.replace('xdg-', '').split(':')[0]))
            else:
                chips.append(('📁', fs))
        elif fs == 'host-os':
            chips.append(('🔓', 'Host OS'))
        elif fs == 'home':
            chips.append(('🏠', 'Home'))
        else:
            chips.append(('📁', fs))
    
    # Sockets
    for sock in perms['sockets']:
        if sock == 'wayland':
            chips.append(('🖥️', 'Wayland'))
        elif sock == 'x11' or sock == 'fallback-x11':
            chips.append(('🖥️', 'X11'))
        elif sock == 'pulseaudio':
            chips.append(('🔊', 'PulseAudio'))
        elif sock == 'pipewire':
            chips.append(('🔊', 'PipeWire'))
        elif sock == 'network':
            chips.append(('🌐', 'Network'))
        elif sock == 'ssh-auth':
            chips.append(('🔑', 'SSH Auth'))
        elif sock == 'gpg-agent':
            chips.append(('🔐', 'GPG Agent'))
        elif sock == 'cups':
            chips.append(('🖨️', 'CUPS'))
        else:
            chips.append(('🔌', sock))
    
    # Devices
    for dev in perms['devices']:
        if dev == 'all':
            chips.append(('📱', 'All Devices'))
        elif dev == 'dri':
            chips.append(('🎮', 'GPU (DRI)'))
        elif dev == 'kvm':
            chips.append(('🖥️', 'KVM'))
        elif dev == 'v4l2':
            chips.append(('📹', 'Video4Linux'))
        else:
            chips.append(('📱', dev))
    
    # Shared
    for shr in perms['shared']:
        if shr == 'ipc':
            chips.append(('🔗', 'IPC'))
        elif shr == 'network':
            chips.append(('🌐', 'Network'))
        else:
            chips.append(('🔗', shr))
    
    return chips

def main():
    if len(sys.argv) < 2:
        print("Usage: flatpak_permissions.py <appid>", file=sys.stderr)
        sys.exit(1)
    
    appid = sys.argv[1].strip()
    if not appid:
        sys.exit(1)
    
    # Fetch metadata from Flathub remote (bounded: bytes, time, stderr discarded)
    try:
        stdout, returncode = run_bounded(
            ['flatpak', 'remote-info', '--show-metadata', 'flathub', appid],
            limit=MAX_OUTPUT_BYTES,
            timeout=TIMEOUT_SECONDS,
        )
    except subprocess.TimeoutExpired:
        print(json.dumps({'error': 'timeout'}), file=sys.stderr)
        sys.exit(1)
    except OutputTooLarge:
        print(json.dumps({'error': 'output too large'}), file=sys.stderr)
        sys.exit(1)
    except FileNotFoundError:
        print(json.dumps({'error': 'flatpak not found'}), file=sys.stderr)
        sys.exit(1)

    if returncode != 0:
        print(json.dumps({'error': 'not found'}), file=sys.stderr)
        sys.exit(1)

    sections = parse_flatpak_metadata(stdout)
    perms = extract_permissions(sections)
    chips = format_permission_chips(perms)
    
    # Output: appid, raw permissions JSON, formatted chips JSON
    output = {
        'appid': appid,
        'permissions': perms,
        'chips': chips
    }
    print(json.dumps(output))

if __name__ == '__main__':
    main()