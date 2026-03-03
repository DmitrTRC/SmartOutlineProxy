<div align="center">

# 🌐 Smart Outline Proxy

**A smart, cross-platform local SOCKS5 proxy client that intelligently routes traffic based on domains and IPs with a modern CustomTkinter GUI for Outline (Shadowsocks) servers.**

[![Python Version](https://img.shields.io/badge/python-3.11+-blue.svg?style=for-the-badge&logo=python)](https://www.python.org/downloads/)
[![CustomTkinter](https://img.shields.io/badge/CustomTkinter-GUI-blueviolet.svg?style=for-the-badge)](https://github.com/TomSchimansky/CustomTkinter)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg?style=for-the-badge)](https://opensource.org/licenses/MIT)

</div>

## ✨ Features

- **Domain Split-Tunneling:** Bypasses traffic automatically for specific domains configured in `bypass.txt` (e.g., `.ru`, `.su`).
- **IP Split-Tunneling:** Automatically routes local network traffic (e.g., `10.0.0.0/8`, `192.168.0.0/16`) securely directly, without going through the Outline proxy.
- **Shadowsocks Rust Engine:** Bundles or relies on `ss-local` (via `shadowsocks-rust`), providing top-tier uncrackable AEAD cipher performance.
- **Modern GUI:** A clean, minimal GUI built with `CustomTkinter`.
- **macOS System Proxy Automation:** Optionally configures the macOS network proxy (`networksetup`) auto-magically when you click START or STOP.
- **Async SOCKS5 Server:** Highly concurrent inner SOCKS5 server running alongside your GUI to process traffic seamlessly.

## 📐 Architecture

```mermaid
graph TD
    classDef direct fill:#e1f5fe,stroke:#03a9f4,stroke-width:2px;
    classDef proxy fill:#f3e5f5,stroke:#9c27b0,stroke-width:2px;
    classDef core fill:#e8f5e9,stroke:#4caf50,stroke-width:2px;
    classDef default fill:#fff,stroke:#333,stroke-width:1px;

    A[🌐 OS / Browser Traffic] -->|SOCKS5 Request| B(🔌 Async SOCKS5 Server):::core
    B -->|Parse Request| C{🧠 Router Logic}:::core
    
    C -->|bypass.txt & Local IPs| D((🎯 DIRECT CONNECTION)):::direct
    C -->|Unknown Traffic| E((🛡️ PROXY PATH)):::proxy
    
    E --> F[📦 ss-local Subprocess]:::proxy
    F -->|Encrypted chacha20-ietf-poly1305| G((☁️ Outline Server Remote)):::proxy
    
    D --> H((🌍 Internet Service))
    G --> H
    
    subgraph "Smart Outline Proxy App (Local)"
        B
        C
        F
    end
    
    style A fill:#fff3e0,stroke:#ff9800,stroke-width:2px
    style H fill:#e8eaf6,stroke:#3f51b5,stroke-width:2px
```

## 🚀 Quick Start

### 1. Requirements

Ensure you have Python 3.11+ and `uv` installed. You will also need the `shadowsocks-rust` daemon to handle Outline encryption.

**macOS Users:**

```bash
brew install shadowsocks-rust
```

### 2. Clone & Setup

```bash
git clone https://github.com/DmitrTRC/SmartOutlineProxy.git
cd SmartOutlineProxy

# Initialize environment & install dependencies via uv
uv init
uv add customtkinter pydantic
```

### 3. Configure Exceptions

Edit the `bypass.txt` file in the root directory to define domains that should bypass the proxy.

```text
.ru
.su
.рф
# Add company domains here:
intranet.local
```

### 4. Run

```bash
uv run python app.py
```

The GUI will pop up. Paste your `ss://` link into the input field, check "Set macOS System Proxy automatically" to enable transparent system-wide tunneling, and hit **START**!

## 🛠 Tech Stack

- **customtkinter**: Cross-platform UI toolkit.
- **asyncio**: Powers the high-throughput generic SOCKS5 server.
- **pydantic**: URL and configuration validation.
- **shadowsocks-rust (`ss-local`)**: Powerful Rust-based execution engine for AEAD ciphers bridging local traffic to the outline cloud.

## 🤝 Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## 📝 License

Distributed under the MIT License.
