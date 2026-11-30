[app]
title = Vova Clicker
package.name = vovaclicker
package.domain = org.vova
source.dir = .
source.include_exts = py,png,jpg,kv,atlas,mp3,ogg,json
version = 1.0
requirements = python3,kivy,requests,urllib3,certifi,charset-normalizer,idna
orientation = portrait
fullscreen = 1
android.permissions = INTERNET
android.archs = arm64-v8a, armeabi-v7a
android.allow_backup = True

[buildozer]
log_level = 2
warn_on_root = 1
