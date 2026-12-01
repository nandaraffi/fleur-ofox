# Inherit dari produk dasar (paling spesifik dulu)
$(call inherit-product, $(SRC_TARGET_DIR)/product/core_64_bit_only.mk)
$(call inherit-product, $(SRC_TARGET_DIR)/product/base.mk)
$(call inherit-product, $(SRC_TARGET_DIR)/product/virtual_ab_ota.mk)

# Konfigurasi umum TWRP/OrangeFox
$(call inherit-product, vendor/twrp/config/common.mk)

# Device
$(call inherit-product, device/xiaomi/fleur/device.mk)

PRODUCT_DEVICE := fleur
PRODUCT_NAME := twrp_fleur
PRODUCT_BRAND := POCO
PRODUCT_MODEL := POCO M4 Pro
PRODUCT_MANUFACTURER := Xiaomi
