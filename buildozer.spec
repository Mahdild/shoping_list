
[app]

title = خریدیار
package.name = kharidyar
package.domain = com.mahdild
p4a.branch = develop
source.dir = .
source.include_exts = py,ttf,json
source.include_patterns = *.py,*.ttf,*.json
version = 1.0.0

requirements = python3,kivy,arabic-reshaper,python-bidi

orientation = portrait
fullscreen = 0

android.minapi = 29
android.api = 35
android.archs = arm64-v8a, armeabi-v7a
android.accept_sdk_license = True

android.permissions = 

[buildozer]

log_level = 2
warn_on_root = 1

