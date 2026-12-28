# NetBlocker

A simple Windows tool to block or unblock internet access for all or specific `.exe` files in a selected folder using **Windows Firewall**.

<img width="836" height="639" alt="{A78760D3-D368-4F6B-9AA6-F78601F916BB}" src="https://github.com/user-attachments/assets/1484c994-f299-48df-b170-c07064e54b4a" />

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
