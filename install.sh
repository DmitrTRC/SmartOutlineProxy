#!/bin/bash

echo "Installing Smart Outline Proxy..."

# Ensure the AppData directory exists
APP_DATA_DIR="$HOME/Library/Application Support/SmartOutlineProxy"
mkdir -p "$APP_DATA_DIR"
echo "Ensured data directory exists at: $APP_DATA_DIR"

if [ -d "dist/SmartOutlineProxy.app" ]; then
    echo "Removing existing installation (if any)..."
    rm -rf "/Applications/SmartOutlineProxy.app"
    
    echo "Copying SmartOutlineProxy.app to /Applications..."
    cp -R "dist/SmartOutlineProxy.app" "/Applications/"
    
    echo "Smart Outline Proxy installed successfully! 🎉"
    echo "You can now launch it from Launchpad or /Applications."
else
    echo "Error: dist/SmartOutlineProxy.app not found."
    echo "Please run ./build_app.sh first to build the application."
    exit 1
fi
