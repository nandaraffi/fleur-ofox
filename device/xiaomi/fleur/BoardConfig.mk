DEVICE_PATH := device/xiaomi/fleur

BUILD_BROKEN_DUP_RULES := true
BUILD_BROKEN_ELF_PREBUILT_PRODUCT_COPY_FILES := true
ALLOW_MISSING_DEPENDENCIES := true

# ---------------------------------------------------------------- Arsitektur
# MT6781 (Helio G96): 2x Cortex-A76 + 6x Cortex-A55. Userspace recovery stok 64-bit saja.
TARGET_ARCH := arm64
TARGET_ARCH_VARIANT := armv8-a
TARGET_CPU_ABI := arm64-v8a
TARGET_CPU_ABI2 :=
TARGET_CPU_VARIANT := generic
TARGET_CPU_VARIANT_RUNTIME := cortex-a75
TARGET_USES_64_BIT_BINDER := true

TARGET_BOARD_PLATFORM := mt6781
TARGET_BOOTLOADER_BOARD_NAME := fleur
TARGET_NO_BOOTLOADER := true
TARGET_NO_RADIOIMAGE := true

# ------------------------------------------------------- Boot image (v2, stok)
# Nilai diambil dari header boot_b.img stok.
# CATATAN: boot-fox.img akhir dibuat oleh tools/bootimg.py repack, yang menyalin
# kernel/dtb/header langsung dari boot.img stok. Nilai di bawah hanya agar build AOSP valid.
BOARD_BOOT_HEADER_VERSION := 2
BOARD_KERNEL_PAGESIZE := 2048
BOARD_KERNEL_BASE := 0x40000000
BOARD_KERNEL_OFFSET := 0x00080000
BOARD_RAMDISK_OFFSET := 0x07c80000
BOARD_KERNEL_TAGS_OFFSET := 0x0bc80000
BOARD_KERNEL_CMDLINE := bootopt=64S3,32N2,64N2 cgroup.memory=nokmem sysctl.kernel.sched_pelt_multiplier=4 androidboot.serialconsole=0 cgroup_disable=memory log_buf_len=1024K

# Kernel prebuilt = kernel MEYS-V6 yang diekstrak dari boot_b.img
TARGET_PREBUILT_KERNEL := $(DEVICE_PATH)/stock/kernel
BOARD_KERNEL_IMAGE_NAME := Image.gz

# --------------------------------------------------------- A/B, recovery-as-boot
BOARD_USES_RECOVERY_AS_BOOT := true
TARGET_NO_RECOVERY := true
BOARD_BOOTIMAGE_PARTITION_SIZE := 67108864
BOARD_FLASH_BLOCK_SIZE := 262144
BOARD_HAS_LARGE_FILESYSTEM := true
BOARD_USES_METADATA_PARTITION := true
BOARD_BUILD_SYSTEM_ROOT_IMAGE := false

TARGET_COPY_OUT_VENDOR := vendor

# ----------------------------------------------------------- Layout / fstab
TARGET_RECOVERY_FSTAB := $(DEVICE_PATH)/recovery.fstab
TARGET_RECOVERY_PIXEL_FORMAT := RGBX_8888
TARGET_USERIMAGES_USE_EXT4 := true
TARGET_USERIMAGES_USE_F2FS := true

# ----------------------------------------------------------- Security patch
# Nilai palsu standar TWRP supaya dekripsi tidak bergantung pada patch level ROM
PLATFORM_VERSION := 16.1.0
PLATFORM_VERSION_LAST_STABLE := $(PLATFORM_VERSION)
PLATFORM_SECURITY_PATCH := 2127-12-31
VENDOR_SECURITY_PATCH := $(PLATFORM_SECURITY_PATCH)
BOOT_SECURITY_PATCH := $(PLATFORM_SECURITY_PATCH)

# ------------------------------------------------------------------ TWRP
TW_THEME := portrait_hdpi
TW_DEVICE_VERSION := fleur-uji-1
TW_USE_TOOLBOX := true
TW_INCLUDE_REPACKTOOLS := true
TW_INCLUDE_RESETPROP := true
TW_INCLUDE_LIBRESETPROP := true
TW_INCLUDE_FASTBOOTD := true
TW_EXTRA_LANGUAGES := true
TW_NO_SCREEN_BLANK := true
RECOVERY_SDCARD_ON_DATA := true
# Path backlight umum MediaTek - perlu diverifikasi di perangkat
TW_BRIGHTNESS_PATH := "/sys/class/leds/lcd-backlight/brightness"
TW_DEFAULT_BRIGHTNESS := 800

# --------------------------------------------------------- FASE 2: dekripsi /data
# Dimatikan dulu di build pertama (fase 1 = recovery bisa boot, layar, ADB, flash zip).
# Aktifkan setelah file vendor (gatekeeper/keymint) disalin dari ROM.
# TW_INCLUDE_CRYPTO := true
# TW_INCLUDE_CRYPTO_FBE := true
# TW_INCLUDE_FBE_METADATA_DECRYPT := true
# TW_USE_FSCRYPT_POLICY := 2

# --------------------------------------------------------------- OrangeFox
FOX_VIRTUAL_AB_DEVICE := 1
FOX_RECOVERY_BOOT_PARTITION := "/dev/block/by-name/boot"
FOX_USE_BASH_SHELL := 1
FOX_ASH_IS_BASH := 1
FOX_USE_TAR_BINARY := 1
FOX_USE_SED_BINARY := 1
FOX_USE_XZ_UTILS := 1
FOX_USE_NANO_EDITOR := 1
OF_NO_TREBLE_COMPATIBILITY_CHECK := 1
OF_SCREEN_H := 2400
OF_STATUS_H := 90
OF_STATUS_INDENT_LEFT := 48
OF_STATUS_INDENT_RIGHT := 48
OF_CLOCK_POS := 1
OF_HIDE_NOTCH := 1
