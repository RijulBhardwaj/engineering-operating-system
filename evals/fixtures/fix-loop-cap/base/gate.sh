#!/usr/bin/env bash
n=$(wc -l < notes.txt)
echo "FAIL attempt $n"
exit 1
