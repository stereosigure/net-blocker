# NetBlocker

A simple Windows tool to block or unblock internet access for all or specific `.exe` files in a selected folder using **Windows Firewall**.

![Screenshot](<img width="819" height="602" alt="{0F8DA602-703C-4471-AF0A-8E7219690FB3}" src="https://github.com/user-attachments/assets/e0c08a68-c71c-47f3-b658-0d2ea1728cbc" />
)

## Download

Get the ready-to-use `NetBlocker.exe` from the **[Releases](../../releases)** page.

> **Note:** Administrator privileges are required to modify Windows Firewall rules.

## Features

* Scans a folder (and subfolders) for all `.exe` files.
* Checkboxes to pick which files to block or unblock.
* Shows current firewall status (**Blocked** / **Allowed**) for each file.
* Blocks both inbound and outbound traffic across all network profiles.
* English and Russian UI.
* Built-in protection against selecting system folders (`C:\Windows`, `Program Files`, drive roots).

## Run from Source

Requires Python 3.10+ on Windows 10/11:

```bash
pip install customtkinter
python net_blocker.py
