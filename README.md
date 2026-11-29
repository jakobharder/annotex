# annotex

A command line tool to generate DDS BC7/BC1 textures with LOD for Anno.
It is based on [bc7enc](https://github.com/richgel999/bc7enc_rdo).

The reason I made this is because I needed a CPU-based encoder to run
[Modding Tools for Anno](https://github.com/anno-mods/vscode-anno-modding-tools) in GitHub actions.
Otherwise I would have chosen [texconv](https://github.com/microsoft/DirectXTex).

## Download

Native archives are published in [GitHub releases](https://github.com/jakobharder/annotex/releases)
for macOS ARM64, Linux x64 and Windows x64. Extract the matching archive and run
`annotex` (`annotex.exe` on Windows). Each archive includes the license, this README,
and `build.json` with the source revision and executable SHA-256. A separate
`.sha256` file verifies the archive.

Release binaries use serial encoding to avoid an OpenMP runtime dependency.
Linux binaries statically link the C++ runtime and are built on Ubuntu 22.04;
Ubuntu 22.04 or newer is the tested baseline. Windows binaries include the C++
runtime. macOS ARM64 binaries target macOS 11 or newer. No Wine or .NET is needed.
Source builds can still enable OpenMP when available.

## Build

Requires CMake 3.16+, a C++14 compiler and Python 3 for tests.

```sh
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build --config Release --parallel 2
ctest --test-dir build -C Release --output-on-failure
cmake --install build --config Release --prefix dist
```

The executable is `dist/bin/annotex` (`annotex.exe` on Windows). Native build CI
covers macOS ARM64, Linux x64 and Windows x64. OpenMP is optional: Linux and
Windows use it when available; Apple Clang can build a serial encoder without
installing an OpenMP runtime. The default encoder does not require ISPC or x86
instructions on ARM64.

## VS Code / texconv compatibility

The extension's PNG → DDS conversion already uses annotex, including BC1 masks,
BC7 textures, mipmaps, separate LOD files and normal/metal channel packing.
Its remaining texconv call converts arbitrary DDS files to PNG, overwrites an
existing image (`-y`), and writes to an explicit output directory (`-o`).

Annotex cannot currently replace that call: it only reads PNG and writes DDS.
Although the underlying libraries include BC1, BC3–BC5 and BC7 block decompression,
there is no DDS container reader or decode CLI. A replacement needs legacy and
DX10 header validation, format dispatch, mip/array/cubemap handling with defined
image selection, clipped partial blocks, PNG output, overwrite/output-directory
options, and explicit errors for unsupported or truncated files. Cover the DDS
formats actually present in Anno assets (including uncompressed formats and BC6H
if encountered) before removing texconv. BC6H is not supplied by the existing
block decoder. Preserve RGBA channels when exporting; channel packing for
`_rga` and `_r_a` input is an encoding operation, not a DDS → PNG transform.

## How to use

To generate a BC7 DDS texture with LOD from 0 to 2 simply call:

```shell
annotex.exe townhall_diff.png -l=3
```

The output will be 3 files including mipmaps:

- townhall_diff_0.dds
- townhall_diff_1.dds
- townhall_diff_2.dds


```
Usage: annotex.exe [options] input.png

-f=<format>  Specify encoding format. Default: auto
   auto: Select below formats based on file ending.
   diff: Encode to BC7 (default).
   mask: Encode to BC1.
         Extension for auto: '_mask.png'.
   rga:  Encode normal map to BC7. Converts blue to alpha (glossiness).
         Extension for auto: '_rga.png'.
         Optional: uses blue channel from '_r_a+b.png' for glow.
   r_a:  Encode metal map to BC7. Converts blue to alpha (ambient occlusion).
         Extension for auto: '_r_a.png' or '_r_a+b.png'
-l=<0-9>  Number of LOD to generate with '_<LOD>.png' ending.
          0 will disable LODs (default)
-v  verbose
```

### Downscale Algorithm

Mipmap and LOD generation are scaled down with a simple box downscale that relies on power of 2 textures (1024, 2048, ...).
A sum of two power of 2 sizes is also OK (e.g. 1536 = 1024 + 512).

Width and height can be different.

Other sizes will work, but ignore odd pixels when downscaling.

## Changes

### 1.3.0

- Native macOS ARM64, Linux x64 and Windows x64 builds and release archives.
- Portable CMake configuration with optional OpenMP and no ISPC requirement.
- Fix the standard C++ constructor declaration and short filename checks.
- Initialize DDS bit depth so automatic format selection writes valid headers.
- Conversion tests cover BC1/BC7, LODs, mipmaps, channel-packing filenames and errors.

### 1.2

- Added `_r_a.png`, `_r_a+b.png` to `_metal.dds` conversion
- Fixed non-square maps with `_rga`.

### 1.1

- Added `_rga.png` to `_norm.dds` conversion

## Notes & License

The original code in this repository is unmodified to enable me to rebase to newer bc7enc if I need to. Only `annotex.cpp`, `annotex/` has been added.

Native builds are configured in `.github/workflows/build.yml`.

bc7enc: [MIT License](./LICENSE), Copyright(c) 2020-2021 Richard Geldreich, Jr.

annotex: MIT, Jakob Harder
