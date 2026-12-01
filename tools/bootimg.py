#!/usr/bin/env python3
"""
Alat boot.img (header v2) untuk POCO M4 Pro 4G (fleur) - recovery-as-boot.

Perintah:
  info     <boot.img>
  extract  <boot_stok.img> <folder_keluaran>
  repack   --fox-boot <boot.img_hasil_build> --stock <folder_stok> --out <boot-fox.img>

Prinsip repack:
  - kernel, dtb, dan seluruh nilai header diambil dari boot.img STOK
    (supaya kernel MEYS-V6 dan cara boot hp tidak berubah)
  - ramdisk diambil dari hasil build OrangeFox (recovery)
  - folder first_stage_ramdisk/ milik stok disalin ke ramdisk OrangeFox
    supaya boot normal ke Android (force_normal_boot) tetap jalan
"""
import argparse
import gzip
import hashlib
import json
import os
import struct
import sys

PAD_DEFAULT = 64 * 1024 * 1024  # ukuran partisi boot_a/boot_b


# ---------------------------------------------------------------- LZ4 legacy
def _lz4_block(src):
    out = bytearray()
    i, n = 0, len(src)
    while i < n:
        t = src[i]
        i += 1
        lit = t >> 4
        if lit == 15:
            while True:
                b = src[i]
                i += 1
                lit += b
                if b != 255:
                    break
        out += src[i:i + lit]
        i += lit
        if i >= n:
            break
        off = src[i] | (src[i + 1] << 8)
        i += 2
        m = t & 15
        if m == 15:
            while True:
                b = src[i]
                i += 1
                m += b
                if b != 255:
                    break
        m += 4
        s = len(out) - off
        for k in range(m):
            out.append(out[s + k])
    return bytes(out)


def _lz4_legacy(d):
    pos, out = 4, bytearray()
    while pos + 4 <= len(d):
        sz = struct.unpack('<I', d[pos:pos + 4])[0]
        pos += 4
        if sz == 0x184C2102:
            continue
        if pos + sz > len(d):
            break
        out += _lz4_block(d[pos:pos + sz])
        pos += sz
    return bytes(out)


def decompress_ramdisk(d):
    if d[:2] == b'\x1f\x8b':
        return gzip.decompress(d), 'gzip'
    if d[:4] == b'\x02\x21\x4c\x18':
        return _lz4_legacy(d), 'lz4'
    if d[:6] == b'070701':
        return d, 'raw'
    raise SystemExit('Format ramdisk tidak dikenal: %s' % d[:8].hex())


# --------------------------------------------------------------------- cpio
def cpio_read(data):
    ents, o = [], 0
    while True:
        if data[o:o + 6] != b'070701':
            raise SystemExit('cpio rusak di offset %d' % o)
        f = [int(data[o + 6 + 8 * i:o + 14 + 8 * i], 16) for i in range(13)]
        ino, mode, uid, gid, nlink, mtime, fsize, dmaj, dmin, rmaj, rmin, nsz, _ = f
        name = data[o + 110:o + 110 + nsz - 1].decode('utf-8', 'surrogateescape')
        o2 = (o + 110 + nsz + 3) & ~3
        if name == 'TRAILER!!!':
            break
        ents.append(dict(ino=ino, mode=mode, uid=uid, gid=gid, nlink=nlink,
                         mtime=mtime, dmaj=dmaj, dmin=dmin, rmaj=rmaj, rmin=rmin,
                         name=name, body=bytes(data[o2:o2 + fsize])))
        o = (o2 + fsize + 3) & ~3
    return ents


def cpio_write(ents):
    out = bytearray()

    def emit(e):
        nm = e['name'].encode('utf-8', 'surrogateescape') + b'\0'
        vals = [e['ino'], e['mode'], e['uid'], e['gid'], e['nlink'], e['mtime'],
                len(e['body']), e['dmaj'], e['dmin'], e['rmaj'], e['rmin'], len(nm), 0]
        out.extend(('070701' + ''.join('%08X' % v for v in vals)).encode())
        out.extend(nm)
        while len(out) % 4:
            out.append(0)
        out.extend(e['body'])
        while len(out) % 4:
            out.append(0)

    for e in ents:
        emit(e)
    emit(dict(ino=0, mode=0, uid=0, gid=0, nlink=1, mtime=0, dmaj=0, dmin=0,
              rmaj=0, rmin=0, name='TRAILER!!!', body=b''))
    return bytes(out)


# -------------------------------------------------------------- boot.img v2
def _up(n, page):
    return (n + page - 1) // page * page


def parse_boot(path):
    f = open(path, 'rb').read()
    if f[:8] != b'ANDROID!':
        raise SystemExit('%s bukan boot.img Android' % path)
    (_, ksz, kaddr, rsz, raddr, ssz, saddr, taddr, page, ver, osv) = struct.unpack('<8s10I', f[:0x30])
    if ver != 2:
        raise SystemExit('Hanya header v2 yang didukung (file ini v%d)' % ver)
    name = f[0x30:0x40].split(b'\0')[0]
    cmdline = f[0x40:0x240].split(b'\0')[0]
    extra = f[0x260:0x660].split(b'\0')[0]
    rdsz, rdoff, hsz, dtbsz, dtbaddr = struct.unpack('<IQIIQ', f[0x660:0x660 + 28])
    koff = page
    roff = koff + _up(ksz, page)
    soff = roff + _up(rsz, page)
    rdo = soff + _up(ssz, page)
    dto = rdo + _up(rdsz, page)
    return dict(
        header=dict(kernel_addr=kaddr, ramdisk_addr=raddr, second_addr=saddr,
                    tags_addr=taddr, page_size=page, header_version=ver,
                    os_version=osv, name=name.decode('latin-1'),
                    cmdline=cmdline.decode('latin-1'),
                    extra_cmdline=extra.decode('latin-1'),
                    dtb_addr=dtbaddr, header_size=hsz,
                    recovery_dtbo_size=rdsz),
        kernel=f[koff:koff + ksz],
        ramdisk=f[roff:roff + rsz],
        second=f[soff:soff + ssz],
        recovery_dtbo=f[rdo:rdo + rdsz],
        dtb=f[dto:dto + dtbsz],
        total=len(f),
    )


def build_boot(h, kernel, ramdisk, dtb, pad_to=0, second=b'', recovery_dtbo=b''):
    page = h['page_size']
    cmd = h['cmdline'].encode('latin-1')
    ext = h['extra_cmdline'].encode('latin-1')
    if len(cmd) > 511 or len(ext) > 1023:
        raise SystemExit('cmdline terlalu panjang')
    sha = hashlib.sha1()
    for blob in (kernel, ramdisk, second, recovery_dtbo, dtb):
        sha.update(blob)
        sha.update(struct.pack('<I', len(blob)))
    ident = sha.digest().ljust(32, b'\0')
    hdr = struct.pack('<8s10I', b'ANDROID!', len(kernel), h['kernel_addr'],
                      len(ramdisk), h['ramdisk_addr'], len(second), h['second_addr'],
                      h['tags_addr'], page, h['header_version'], h['os_version'])
    hdr += h['name'].encode('latin-1').ljust(16, b'\0')
    hdr += cmd.ljust(512, b'\0')
    hdr += ident
    hdr += ext.ljust(1024, b'\0')
    hdr += struct.pack('<IQI', len(recovery_dtbo), 0, h['header_size'])
    hdr += struct.pack('<IQ', len(dtb), h['dtb_addr'])
    out = bytearray(hdr.ljust(page, b'\0'))
    for blob in (kernel, ramdisk, second, recovery_dtbo, dtb):
        out += blob.ljust(_up(len(blob), page), b'\0')
    if pad_to:
        if len(out) > pad_to:
            raise SystemExit('Image %d byte melebihi ukuran partisi %d byte' % (len(out), pad_to))
        out += b'\0' * (pad_to - len(out))
    return bytes(out)


# ----------------------------------------------------------------- perintah
def cmd_info(a):
    b = parse_boot(a.boot)
    h = b['header']
    print('ukuran file     :', b['total'])
    print('kernel          : %d byte, magic %s' % (len(b['kernel']), b['kernel'][:2].hex()))
    rd, kind = decompress_ramdisk(b['ramdisk'])
    ents = cpio_read(rd)
    print('ramdisk         : %d byte (%s), %d byte setelah dekompres, %d entri' % (len(b['ramdisk']), kind, len(rd), len(ents)))
    print('dtb             : %d byte' % len(b['dtb']))
    for k in ('page_size', 'header_version', 'kernel_addr', 'ramdisk_addr', 'tags_addr', 'dtb_addr'):
        v = h[k]
        print('%-16s: %s' % (k, hex(v) if k.endswith('addr') else v))
    print('os_version      :', hex(h['os_version']))
    print('cmdline         :', h['cmdline'])
    names = {e['name'] for e in ents}
    print('ada system/bin/recovery :', 'system/bin/recovery' in names)
    print('ada first_stage_ramdisk :', any(n.startswith('first_stage_ramdisk') for n in names))


def cmd_extract(a):
    b = parse_boot(a.boot)
    os.makedirs(a.out, exist_ok=True)
    open(os.path.join(a.out, 'kernel'), 'wb').write(b['kernel'])
    open(os.path.join(a.out, 'dtb.img'), 'wb').write(b['dtb'])
    json.dump(b['header'], open(os.path.join(a.out, 'header.json'), 'w'), indent=2)
    rd, kind = decompress_ramdisk(b['ramdisk'])
    ents = cpio_read(rd)
    open(os.path.join(a.out, 'ramdisk-stok.cpio'), 'wb').write(rd) if a.keep_full else None
    fs = [e for e in ents if e['name'] == 'first_stage_ramdisk' or e['name'].startswith('first_stage_ramdisk/')]
    open(os.path.join(a.out, 'first_stage_ramdisk.cpio'), 'wb').write(cpio_write(fs))
    for e in ents:
        if e['name'] == 'system/etc/recovery.fstab':
            open(os.path.join(a.out, 'recovery.fstab.stok'), 'wb').write(e['body'])
    print('ramdisk stok: %s, %d entri; first_stage_ramdisk: %d entri' % (kind, len(ents), len(fs)))
    print('tertulis ke', a.out)


def cmd_repack(a):
    stock_h = json.load(open(os.path.join(a.stock, 'header.json')))
    kernel = open(os.path.join(a.stock, 'kernel'), 'rb').read()
    dtb = open(os.path.join(a.stock, 'dtb.img'), 'rb').read()
    fs = cpio_read(open(os.path.join(a.stock, 'first_stage_ramdisk.cpio'), 'rb').read())

    fox = parse_boot(a.fox_boot)
    rd, kind = decompress_ramdisk(fox['ramdisk'])
    ents = cpio_read(rd)
    names = {e['name'] for e in ents}
    if 'system/bin/recovery' not in names:
        print('PERINGATAN: system/bin/recovery tidak ada di ramdisk hasil build', file=sys.stderr)
    ents = [e for e in ents if not (e['name'] == 'first_stage_ramdisk' or e['name'].startswith('first_stage_ramdisk/'))]
    ents += fs
    new_rd = gzip.compress(cpio_write(ents), 9, mtime=0)  # kernel mendukung RD_GZIP
    pad = 0 if a.no_pad else PAD_DEFAULT
    img = build_boot(stock_h, kernel, new_rd, dtb, pad_to=pad)
    open(a.out, 'wb').write(img)
    print('ramdisk OrangeFox (%s): %d entri + %d entri first_stage_ramdisk stok' % (kind, len(ents) - len(fs), len(fs)))
    print('ramdisk akhir (gzip): %d byte' % len(new_rd))
    print('tertulis: %s (%d byte)' % (a.out, len(img)))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = p.add_subparsers(dest='cmd', required=True)
    s = sp.add_parser('info'); s.add_argument('boot'); s.set_defaults(fn=cmd_info)
    s = sp.add_parser('extract'); s.add_argument('boot'); s.add_argument('out')
    s.add_argument('--keep-full', action='store_true'); s.set_defaults(fn=cmd_extract)
    s = sp.add_parser('repack'); s.add_argument('--fox-boot', required=True)
    s.add_argument('--stock', required=True); s.add_argument('--out', required=True)
    s.add_argument('--no-pad', action='store_true'); s.set_defaults(fn=cmd_repack)
    a = p.parse_args()
    a.fn(a)


if __name__ == '__main__':
    main()
