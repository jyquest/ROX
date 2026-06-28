#!/bin/bash
echo "ROX 종료 중..."
pkill -9 -f clap_server 2>/dev/null
pkill -9 -f rox_voice 2>/dev/null
pkill -9 -f melo_server 2>/dev/null
sleep 1
echo "ROX 종료 완료."
