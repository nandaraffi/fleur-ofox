# OrangeFox untuk POCO M4 Pro 4G (fleur) - recovery menyatu di boot.img

Status: **build pertama, belum pernah diuji di perangkat.** Fase 1 = recovery bisa booting,
layar/sentuh, ADB, flash zip. Dekripsi /data (fase 2) sengaja dimatikan dulu.

## Isi
- `device/xiaomi/fleur/` device tree (A/B, Virtual A/B, dynamic partitions, recovery-as-boot)
- `device/xiaomi/fleur/stock/` kernel MEYS-V6, dtb, header, dan `first_stage_ramdisk` dari boot_b.img Anda
- `tools/bootimg.py` repack: kernel+dtb+header stok, ramdisk OrangeFox, first_stage_ramdisk stok
- `.github/workflows/build.yml` workflow build

## Cara build
1. Buat repo GitHub baru, upload isi folder ini persis seperti strukturnya.
2. Tab **Actions** > **OrangeFox fleur** > **Run workflow** (biarkan default 14.1 dan twrp_fleur).
3. Selesai (sync + build bisa lama), unduh artifact `orangefox-fleur`:
   - `boot-fox-fleur.img` = yang dipakai
   - `boot-mentah-build.img` = hasil mentah build (untuk debug)
4. Kalau build gagal, kirim ke saya 50-80 baris terakhir log langkah yang merah.

## Cara uji (aman: slot B tidak disentuh)
Slot aktif sekarang B. Kita uji di slot A dulu.

Di Termux (root), simpan hasil unduhan di /sdcard:
```
su
dd if=/dev/block/by-name/boot_a of=/sdcard/boot_a-asli.img
dd if=/sdcard/boot-fox-fleur.img of=/dev/block/by-name/boot_a
bootctl set-active-boot-slot 0
reboot recovery
```
Kalau recovery tidak muncul / macet: tahan Power + Vol Atas untuk masuk lagi,
atau masuk fastboot lalu `fastboot set_active b` untuk kembali ke Android seperti semula.

Kembali ke slot B (Android biasa) dari terminal: `bootctl set-active-boot-slot 1` lalu `reboot`.

Catatan: slot A mungkin tidak berisi ROM yang bisa booting, jadi tes ini hanya untuk recovery.
Jalur boot normal ke Android baru bisa diuji setelah image ini diflash ke boot_b.
Sebelum itu simpan boot_b.img asli (sudah ada) agar bisa dikembalikan dengan
`fastboot flash boot_b boot_b.img`.

## Yang perlu dicek bila ada masalah
- Layar gelap: path backlight `TW_BRIGHTNESS_PATH` di BoardConfig.mk (cek `ls /sys/class/leds/`)
- OTG tidak terdeteksi: nama device di baris `/usbotg` pada recovery.fstab
- Bootloop setelah flash ke boot_b: kembalikan boot_b.img stok
