[app]
title = Link Downloader
package.name = linkdl
package.domain = org.example
source.dir = .
source.include_exts = py
version = 0.1
requirements = python3,kivy,openssl,certifi,yt_dlp
orientation = portrait
fullscreen = 0
android.permissions = INTERNET,WRITE_EXTERNAL_STORAGE,READ_EXTERNAL_STORAGE
android.api = 33
android.minapi = 24
android.archs = arm64-v8a
android.accept_sdk_license = True

[buildozer]
log_level = 2
warn_on_root = 1
