#!/bin/bash
# Compiles and runs all unit tests in test/. No hardware or PlatformIO
# needed -- everything here is portable C++ that also runs on the ESP32-S3
# later unchanged.
set -e
cd "$(dirname "$0")"

mkdir -p build

for test_file in test/test_*.cpp; do
    name=$(basename "$test_file" .cpp)
    echo "=== $name ==="
    g++ -std=c++17 -Wall -Wextra -o "build/$name" \
        "$test_file" src/*.cpp
    "./build/$name"
    echo
done

echo "All test suites passed."
