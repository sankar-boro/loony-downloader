That error is actually expected on modern Debian/Ubuntu systems (Python 3.12+) due to **PEP 668**—it prevents you from breaking the system Python.

Good news: there are clean, developer-friendly ways to fix it.

---

## ✅ Recommended Fix (Use Virtual Environment)

This is the safest and standard approach:

```bash
python3 -m venv venv
source venv/bin/activate
pip install yt-dlp
```

Now run your script inside the venv:

```bash
python downloader.py <URL>
```

When done:

```bash
deactivate
```

---

## ⚡ Alternative 1: Use pipx (Best for CLI tools)

If you just want `yt-dlp` as a tool:

```bash
sudo apt install pipx
pipx install yt-dlp
```

Then use it directly:

```bash
yt-dlp <URL>
```

👉 This is actually the cleanest approach for tools.

---

## ⚠️ Alternative 2: Break System Packages (Not Recommended)

You _can_ force install:

```bash
pip install yt-dlp --break-system-packages
```

But:

- May break system Python
- Can conflict with OS packages

Only use this in disposable environments (containers, etc.)

---

## 🧠 Why This Happens

Your OS (Debian/Ubuntu) manages Python packages via `apt`, so it blocks `pip` from modifying system-level packages to avoid dependency conflicts.

---

## 🔥 Pro Dev Setup (What I Recommend)

If you're doing development regularly:

```bash
sudo apt install python3-venv python3-full pipx
pipx ensurepath
```

Then:

- Use **venv** for projects
- Use **pipx** for global tools

---

If you want, I can convert your downloader into:

- a pipx-installable CLI tool
- or a Docker container (no Python headaches at all)
