[app]
title = KochClicker
package.name = kochclicker
package.domain = org.vova
source.dir = .
source.include_exts = py,png,jpg,jpeg,kv,ttf,mp3,wav,json
version = 2.0
requirements = python3,kivy,sqlite3,sdl2_image,sdl2_ttf,sdl2_mixer,pillow,openssl,certifi
orientation = portrait
fullscreen = 1
android.permissions = INTERNET
android.api = 34
android.minapi = 21
android.ndk = 25b
android.build_tools = 34.0.0
android.archs = arm64-v8a
android.accept_sdk_license = True
p4a.branch = release-2024.01.21

[buildozer]
log_level = 2
warn_on_root = 1
