#!/bin/bash

if [ -z "$1" ]; then
    echo "Usage: $0 [on|off]"
    exit 1
fi

MODE=$1
echo "Setting incident mode to: $MODE"
curl -X POST http://localhost:8000/incident/$MODE
echo ""
