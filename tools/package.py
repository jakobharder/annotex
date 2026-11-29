"""Package a tested native annotex executable with licenses and source provenance."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import struct
import subprocess
import zipfile

ROOT = Path(__file__).resolve().parents[1]
VERSION = '1.3.0'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--binary', type=Path, required=True)
    parser.add_argument('--target', choices=['darwin-arm64', 'linux-x64', 'win32-x64'], required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    binary = args.binary.resolve()
    data = binary.read_bytes()
    if args.target == 'darwin-arm64':
        valid = struct.unpack_from('<II', data) == (0xfeedfacf, 0x100000c)
    elif args.target == 'linux-x64':
        valid = data[:5] == b'\x7fELF\x02' and struct.unpack_from('<H', data, 18)[0] == 62
    else:
        offset = struct.unpack_from('<I', data, 60)[0]
        valid = data[:2] == b'MZ' and data[offset:offset + 4] == b'PE\0\0' and struct.unpack_from('<H', data, offset + 4)[0] == 0x8664
    if not valid:
        parser.error('Executable architecture does not match the target')
    # The existing CLI prints its version with usage when invoked without input.
    banner = subprocess.run([str(binary)], capture_output=True, check=False).stdout.decode().splitlines()[0]
    if not banner.startswith('annotex ' + VERSION + ' - '):
        parser.error('Executable version does not match the release')
    revision = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()
    tag = os.environ.get('GITHUB_REF_NAME', '')
    if os.environ.get('GITHUB_REF_TYPE') == 'tag' and tag != 'jakob/v' + VERSION:
        parser.error('Tag does not match the executable version')
    metadata = {'version': VERSION, 'revision': revision, 'target': args.target,
                'binary_sha256': hashlib.sha256(data).hexdigest(), 'ci_run': os.environ.get('GITHUB_RUN_ID')}
    prefix = 'annotex-' + args.target + '/'
    name = 'annotex.exe' if args.target == 'win32-x64' else 'annotex'
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(args.output, 'w', zipfile.ZIP_DEFLATED) as archive:
        info = zipfile.ZipInfo(prefix + name)
        info.create_system = 3
        info.external_attr = 0o100755 << 16
        info.compress_type = zipfile.ZIP_DEFLATED
        archive.writestr(info, data)
        for file in ['LICENSE', 'README.md']:
            archive.writestr(prefix + file, subprocess.check_output(['git', 'show', 'HEAD:' + file], cwd=ROOT))
        archive.writestr(prefix + 'build.json', json.dumps(metadata, indent=2) + '\n')
    checksum = args.output.with_name(args.output.name + '.sha256')
    checksum.write_text(hashlib.sha256(args.output.read_bytes()).hexdigest() + '  ' + args.output.name + '\n')
    print(args.output)


if __name__ == '__main__':
    main()
