# NetBlocker

A simple Windows tool to block or unblock internet access for all or specific `.exe` files in a selected folder using **Windows Firewall**.

<img width="836" height="634" alt="{B6ECEBBB-E716-4617-A8EE-C0D893382E4C}" src="https://github.com/user-attachments/assets/f65f6d65-106b-4c4f-911f-56dfa96d91b8" />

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
