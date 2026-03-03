#!/bin/bash

echo "Building Smart Outline Proxy macOS App Bundle..."
uv run pyinstaller --noconfirm \
    --windowed \
    --name "SmartOutlineProxy" \
    --collect-all customtkinter \
    app.py

echo "Build complete! The app bundle is located at: dist/SmartOutlineProxy.app"
