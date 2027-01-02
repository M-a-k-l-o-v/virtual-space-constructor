#!/bin/zsh
# Builds "Ply Viewer.app" into ~/Applications. Add --default to also make it open every .ply.
set -e
cd "${0:A:h}"
A="$HOME/Applications/Ply Viewer.app"
mkdir -p "$A/Contents/MacOS" "$A/Contents/Resources"
cp viewer.html "$A/Contents/Resources/"
cat > "$A/Contents/Info.plist" <<'P'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
<key>CFBundleName</key><string>Ply Viewer</string><key>CFBundleIdentifier</key><string>local.ply-viewer</string>
<key>CFBundleExecutable</key><string>PlyViewer</string><key>CFBundlePackageType</key><string>APPL</string>
<key>CFBundleVersion</key><string>1</string><key>CFBundleShortVersionString</key><string>1.0</string>
<key>LSMinimumSystemVersion</key><string>13.0</string><key>NSHighResolutionCapable</key><true/>
<key>CFBundleDocumentTypes</key><array><dict><key>CFBundleTypeName</key><string>Polygon file</string><key>CFBundleTypeRole</key><string>Viewer</string>
<key>LSHandlerRank</key><string>Default</string><key>LSItemContentTypes</key><array><string>public.polygon-file-format</string></array></dict></array>
</dict></plist>
P
swiftc -O -o "$A/Contents/MacOS/PlyViewer" main.swift
codesign --force --sign - "$A"
/System/Library/Frameworks/CoreServices.framework/Frameworks/LaunchServices.framework/Support/lsregister -f "$A"
[[ "$1" == --default ]] && "$A/Contents/MacOS/PlyViewer" --make-default
echo "Built $A"
