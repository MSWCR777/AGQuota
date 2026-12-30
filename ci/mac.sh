#!/bin/bash
set -euo pipefail
cd macOS
zsh build.sh
bin=AGQuota.app/Contents/MacOS/AGQuota
swiftc -O -target x86_64-apple-macos13.0 Sources/AGQuota/*.swift -o .build/intel
swiftc -O -target arm64-apple-macos13.0 Sources/AGQuota/*.swift -o .build/arm
lipo -create .build/intel .build/arm -output "$bin"
codesign --force --sign - AGQuota.app
codesign --verify --strict AGQuota.app
mkdir -p .build/image
ditto AGQuota.app .build/image/AGQuota.app
ln -sfn /Applications .build/image/Applications
hdiutil create -ov -volname AGQuota -srcfolder .build/image -format UDZO AGQuota.dmg
hdiutil verify AGQuota.dmg
mount=$(mktemp -d)
hdiutil attach -readonly -nobrowse -mountpoint "$mount" AGQuota.dmg
trap 'hdiutil detach "$mount"' EXIT
codesign --verify --strict "$mount/AGQuota.app"
cat > .build/mock <<'END'
#!/bin/sh
echo '{"status":"SUCCESS","command":{"data":{"groups":[{"name":"Gemini","buckets":[{"window":"weekly","remaining_fraction":0.52}]}]}}}'
touch "$TEST_MARKER"
END
chmod +x .build/mock
export TEST_MARKER="$PWD/.build/marker-$$"
AGY_PATH="$PWD/.build/mock" "$mount/AGQuota.app/Contents/MacOS/AGQuota" &
pid=$!
sleep 6
kill -0 "$pid"
kill "$pid"
wait "$pid" || true
test -f "$TEST_MARKER"
