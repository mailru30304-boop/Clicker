[app]
title = Vova Clicker
package.name = vovaclicker
package.domain = org.vova
source.dir = .
source.include_exts = py,png,jpg,kv,atlas,mp3,ogg,json
version = 1.0
requirements = python3,kivy==2.3.0
orientation = portrait
fullscreen = 1
android.permissions = INTERNET
android.api = 33
android.minapi = 21
android.ndk = 25b
android.archs = arm64-v8a, armeabi-v7a
android.accept_sdk_license = True
p4a.branch = release-2024.01.21

[buildozer]
log_level = 2
warn_on_root = 1
