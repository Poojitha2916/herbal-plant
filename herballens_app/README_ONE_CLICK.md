# One-click launcher

- **What I added:** `oneclick_run.bat` at the project root. It invokes the existing `run_app.bat` which starts backend and frontend.
- **How to use:** Double-click `oneclick_run.bat` in Explorer to start the app. The frontend will be available at http://localhost:8080.
- **Create a Desktop shortcut (recommended):**
  1. Right-click `oneclick_run.bat` → `Create shortcut`.
 2. Move the created shortcut to your Desktop or Pin to Taskbar/Start.
 3. Double-click the Desktop shortcut to launch without opening VS Code.
- **Notes:**
  - The script assumes Python is available on PATH and the project files are present in this folder.
  - If you want the app to start automatically on login, I can add instructions to create a Scheduled Task.
 
Additional option: register a custom URL protocol to launch by clicking a link
---------------------------------------------------------------

- **Files added:** `register_greenmed_protocol.reg` — register a per-user `greenmed:` URL protocol that launches `oneclick_run.bat`.
- **Launcher page:** `launcher.html` — click the `greenmed://open` link to start the app from a browser or file.

Steps to register and use (no admin required):

1. Double-click `register_greenmed_protocol.reg` in the project root to add the protocol handler to your user registry. If your project folder is not `C:\Users\POOJITHA\OneDrive\Desktop\herballens_app`, edit the .reg file and update the path.

2. Open `launcher.html` in your browser (double-click the file). Click the "Launch GreenMed App" link.

3. The first click will run `oneclick_run.bat` which starts the backend and frontend, then opens `http://localhost:8080` in your browser.

Alternative (command-line): import the .reg file from command prompt / PowerShell:

```
reg import "C:\Users\POOJITHA\OneDrive\Desktop\herballens_app\register_greenmed_protocol.reg"
```

If you'd like, I can change the registration to write under `HKCR` (system-wide) instead of `HKCU`, or create a Scheduled Task to run the app on login.
