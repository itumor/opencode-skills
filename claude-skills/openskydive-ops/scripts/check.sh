#!/bin/bash
# Run the Python suite in three parts and the Swift suite, all at once.
cd ~/opendive/app || exit 1
L=$(mktemp -d)
echo "logs: $L"
export SDKROOT=/Library/Developer/CommandLineTools/SDKs/MacOSX26.5.sdk
F=/Library/Developer/CommandLineTools/Library/Developer
for i in 0 1 2; do
  files=$(ls tests/test_*.py | grep -v test_install_script | awk -v i="$i" 'NR%3==i')
  env -u OPENAI_API_KEY .venv/bin/python -m pytest -q $files >"$L/py$i.log" 2>&1 &
done
(cd app && swift test -Xswiftc -F -Xswiftc "$F/Frameworks" -Xlinker -rpath -Xlinker "$F/Frameworks" \
  -Xlinker -rpath -Xlinker "$F/usr/lib" --skip onDeviceVoiceRendersTheReply >"$L/sw.log" 2>&1; echo "swift exit $?") &
wait
for i in 0 1 2; do tail -1 "$L/py$i.log"; grep '^FAILED' "$L/py$i.log"; done
grep -E '✘|error:|Test run with' "$L/sw.log" | cut -c1-200
