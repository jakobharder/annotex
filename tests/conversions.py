"""Exercise the actual CLI and DDS output without external image dependencies."""
import pathlib
import struct
import subprocess
import sys
import tempfile
import unittest
import zlib

BINARY = str(pathlib.Path(sys.argv.pop(1)).resolve())


def png(width, height):
    def chunk(kind, data):
        return struct.pack('>I', len(data)) + kind + data + struct.pack('>I', zlib.crc32(kind + data))
    pixels = b''.join(b'\0' + bytes([80, 120, 200, 160]) * width for _ in range(height))
    return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', width, height, 8, 6, 0, 0, 0))
            + chunk(b'IDAT', zlib.compress(pixels)) + chunk(b'IEND', b''))


class Conversions(unittest.TestCase):
    def test_formats_lods_and_paths(self):
        for name, output, format_name in [('a.png', 'a', 'BC7'), ('test_mask.png', 'test_mask', 'BC1'),
                                           ('test_rga.png', 'test_norm', 'BC7'),
                                           ('test_r_a.png', 'test_metal', 'BC7'),
                                           ('test_r_a+b.png', 'test_metal', 'BC7')]:
            for lods in [0, 3]:
                with self.subTest(name=name, lods=lods), tempfile.TemporaryDirectory() as temporary:
                    root = pathlib.Path(temporary)
                    source = root / 'source with spaces'
                    target = root / 'output with spaces'
                    source.mkdir()
                    target.mkdir()
                    (source / name).write_bytes(png(16, 8))
                    subprocess.run([BINARY, str(source / name), f'-l={lods}'], cwd=target, check=True,
                                   stdout=subprocess.PIPE, stderr=subprocess.PIPE)
                    for lod in range(lods or 1):
                        data = (target / (output + (f'_{lod}' if lods else '') + '.dds')).read_bytes()
                        self.assertEqual(data[:4], b'DDS ')
                        height, width = struct.unpack_from('<II', data, 12)
                        self.assertEqual((width, height), (16 >> lod, 8 >> lod))
                        mips = struct.unpack_from('<I', data, 28)[0]
                        self.assertEqual(mips, 5 - lod)
                        self.assertEqual(data[84:88], b'DXT1' if format_name == 'BC1' else b'DX10')
                        offset = 128 if format_name == 'BC1' else 148
                        block_size = 8 if format_name == 'BC1' else 16
                        payload = sum(((max(1, width >> m) + 3) // 4) *
                                      ((max(1, height >> m) + 3) // 4) * block_size for m in range(mips))
                        self.assertEqual(len(data), offset + payload)
                        self.assertEqual(struct.unpack_from('<I', data, 20)[0],
                                         ((width + 3) // 4) * ((height + 3) // 4) * block_size)
                        if format_name == 'BC7':
                            self.assertEqual(struct.unpack_from('<I', data, 128)[0], 98)

    def test_invalid_inputs_fail(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = pathlib.Path(temporary)
            (root / 'bad.png').write_bytes(b'not a png')
            for args in [[], ['missing.png'], ['bad.png'], ['bad.png', '-f=invalid'], ['bad.png', '-l=10']]:
                with self.subTest(args=args):
                    result = subprocess.run([BINARY, *args], cwd=root, capture_output=True)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertFalse(list(root.glob('*.dds')))


if __name__ == '__main__':
    unittest.main()
