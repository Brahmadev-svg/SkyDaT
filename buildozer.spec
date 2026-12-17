[app]
title = SkyDaT
package.name = skydat
package.domain = org.brahmadev
source.dir = .
source.include_exts = py,png,jpg,kv,atlas,ttf
version = 1.0
icon.filename = %(source.dir)s/icon.png
requirements = python3,kivy==2.3.0,requests,urllib3,certifi,charset-normalizer,idna,pillow
orientation = portrait
fullscreen = 0
android.permissions = INTERNET,READ_EXTERNAL_STORAGE,WRITE_EXTERNAL_STORAGE,MANAGE_EXTERNAL_STORAGE
android.api = 33
android.accept_sdk_license = True
android.minapi = 21
android.archs = arm64-v8a
android.allow_backup = True
p4a.branch = release-2024.01.21

[buildozer]
log_level = 2
warn_on_root = 1
