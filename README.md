# **Linux Screensaver Dashboard**

[https\://gemini.google.com/app/f3edef1641e675c3](https://gemini.google.com/app/f3edef1641e675c3)

# User prompt: 
	I want to turn my linux laptops screensaver 
	into to primary data/media interface to the computer 
	with the ability to display pretty much anything

# Response: 
	Turning a Linux laptop's screensaver into a live, 
	interactive-adjacent ambient dashboard is one of the best 
	ways to repurpose idle screen time 

# Instead of fighting legacy screensaver APIs 
# (like writing X11 C modules for xscreensaver), 
# the cleanest approach is to build a **kiosk-mode web/renderer frontend** 
# backed by your existing local services and trigger it via an X11 idle daemon.

### **1\. The Architecture: Idle Daemon \+ Fullscreen Kiosk**

On X11 with i3, you decouple the **idle detection** from the **rendering engine**:

> * **Idle Detection (xidlehook or xautolock):** xidlehook (written in Rust) is the modern gold standard for i3. It handles audio-playback detection (so it won't kick in while you're listening to spiritual jazz or working on a clarinet click-track), fullscreen detection, and clean exit hooks.  
> * **Rendering Engine:** A lightweight, chromeless browser window (Chromium/Brave in \--kiosk \--app=... mode) pointed at a local URL served by Flask/FastAPI, **or** a dedicated i3 workspace containing floating borderless terminals running TUIs/ASCII art/Matplotlib windows.  
> * **Security Note:** If you still want screen locking when away from home, you can chain timers in xidlehook—for example, launch the ambient dashboard at **3 minutes**, dim at **10 minutes**, and engage i3lock at **15 minutes** (or bind a toggle script when you're on your home network).

### **2\. Building the "Display Anything" Canvas**

Since you already run localservices with Flask, SQLite3, weather data (Malakoff/Tempest station 156550), polar celestial dials, and NASA APOD, you already have 80% of the backend built.

Create a dedicated /screensaver route (e.g., \[http\://127.0.0.1:5000/screensaver\](http\://127.0.0.1:5000/screensaver)) designed as a **full-viewport (100vw x 100vh) scene carousel** with zero scrollbars and a black \#000000 background:

> * **Slide / Widget Architecture:** Each "view" is a self-contained HTML/JS/Canvas or auto-refreshing \<img\> fragment that rotates on a timer (e.g., every 45–60 seconds) or via an event queue.  
> * **What You Can Feed Into It Immediately:**  
  * **Live Local Telemetry:** Your Tempest 156550 / Malakoff weather metrics, formatted with 12-hour AM/PM timestamps and human-readable days.  
  * **Astronomy & Space:** The 24-hour polar celestial dial (sunrise, sunset, twilight, moon phase/altitude) and the daily NASA APOD.  
  * **Macroeconomic Snapshots:** Rotating dual-axis Matplotlib charts from your fred\_last26 SQLite database.  
  * **Media & Audio:** Now-playing metadata or real-time audio visualizations/spectrograms when audio is running via sounddevice or a local player.  
  * **Terminal / ASCII Fallback:** An embedded xterm.js pane or simply an alternate scene that launches your Go ascii\_art binary or a cmatrix/system monitor overlay.

### **3\. Wiring It Into i3 and xidlehook**

Add a window rule to \~/.config/i3/config so the screensaver window always floats fullscreen without borders or stealing your workflow:

\# \~/.config/i3/config  
for\_window \[class="AmbientDash"\] fullscreen enable, border none, move to output primary

Then write a tiny launcher/killer wrapper script (e.g., \~/local/bin/ambient-saver.sh):

\#\!/usr/bin/env bash  
case "\$1" in  
  start)  
    \# Prevent duplicate instances  
    pgrep \-f "class=AmbientDash" \>/dev/null && exit 0  
    chromium \--kiosk \--app="http\://127.0.0.1:5000/screensaver" \\  
      \--class=AmbientDash \--user-data-dir=/tmp/ambient-chrome \\  
      \--noerrdialogs \--disable-infobars \--incognito &  
    ;;  
  stop)  
    pkill \-f "class=AmbientDash"  
    ;;  
esac

Hook it into xidlehook on i3 startup:

exec\_always \--no-startup-id xidlehook \\  
  \--not-when-fullscreen \\  
  \--not-when-audio \\  
  \--timer 180 '\~/local/bin/ambient-saver.sh start' '\~/local/bin/ambient-saver.sh stop' \\  
  \--timer 900 'i3lock \-c 000000' ''

*(Any mouse movement or keypress triggers xidlehook's canceler command, instantly killing the kiosk window and returning you to your exact i3 workspace.)*

### **4\. Bonus: On-Demand "Command" Mode**

If you want this to be a true *primary data/media interface* and not just passive wallpaper, give the /screensaver frontend a **Server-Sent Events (SSE)** or **WebSocket** listener tied to your Flask app. That lets you push anything to the screen from the terminal with a one-liner:

\# Push a specific chart, message, or alert straight to the active screensaver  
curl \-X POST http\://127.0.0.1:5000/screensaver/push \-d '{"view": "apod"}'

Are you aiming for this to stay **purely passive** (auto-dismiss on any mouse/key touch like a classic screensaver), or do you want it to **stay open and accept keyboard shortcuts** (like switching slides or toggling audio) until you explicitly hit Esc?

---

