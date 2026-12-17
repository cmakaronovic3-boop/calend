[app]
title = Календарь
package.name = darkcalendar
package.domain = org.example
source.dir = .
source.include_exts = py
source.exclude_dirs = tests
version = 1.0
requirements = python3,kivy==2.3.0
orientation = portrait
fullscreen = 0
android.presplash_color = #000000
android.api = 34
android.minapi = 24
android.ndk = 25b
android.archs = arm64-v8a, armeabi-v7a
android.accept_sdk_license = True
p4a.branch = v2024.01.21

[buildozer]
log_level = 2
warn_on_root = 0
