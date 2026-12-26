#!/bin/bash
name="$1"; url="$2"; curl -g -L -f -sS --connect-timeout 12 --max-time 45 -w 'http=%{http_code} size=%{size_download} type=%{content_type}\n' -o "$name.data" "$url" >"$name.log" 2>&1; echo "exit=$?" >>"$name.log"
