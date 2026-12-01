LOCAL_PATH := device/xiaomi/fleur

# A/B + Virtual A/B + dynamic partitions (terbukti dari partisi `super` dan fstab stok)
AB_OTA_UPDATER := true
PRODUCT_USE_DYNAMIC_PARTITIONS := true
PRODUCT_VIRTUAL_AB_OTA := true

AB_OTA_PARTITIONS += \
    boot \
    dtbo \
    vbmeta \
    vbmeta_system \
    vbmeta_vendor \
    system \
    system_ext \
    product \
    vendor \
    odm

# Boot control (untuk deteksi/ganti slot di recovery)
PRODUCT_PACKAGES += \
    android.hardware.boot@1.2-impl \
    android.hardware.boot@1.2-impl.recovery

# fstab recovery
PRODUCT_COPY_FILES += \
    $(LOCAL_PATH)/recovery.fstab:$(TARGET_COPY_OUT_RECOVERY)/root/system/etc/recovery.fstab

# Tambahan library yang umum dibutuhkan UI/dekripsi
PRODUCT_PACKAGES += \
    libion \
    libxml2

# Agar build tidak berhenti karena dependensi yang tidak ada di manifest minimal
ALLOW_MISSING_DEPENDENCIES := true
