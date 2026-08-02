from flask import Flask, render_template
import psutil
import platform
import socket
from datetime import datetime

app = Flask(__name__)

# -------------------------------
# Network Status Function
# -------------------------------
def network_status():
    try:
        socket.create_connection(("8.8.8.8", 53), timeout=3)
        return "🟢 Connected"
    except OSError:
        return "🔴 Disconnected"


@app.route("/")
def home():

    # CPU Usage
    cpu = psutil.cpu_percent(interval=1)

    # Memory Usage
    memory = psutil.virtual_memory().percent

    # Disk Usage
    disk = psutil.disk_usage('/').percent

    # Computer Name
    hostname = socket.gethostname()

    # IP Address
    ip_address = socket.gethostbyname(hostname)

    # Operating System
    os_name = platform.system()

    # Processor Information
    processor = platform.processor()

    # Current Date & Time
    current_time = datetime.now().strftime("%d-%m-%Y %I:%M:%S %p")

    # System Uptime
    boot_time = datetime.fromtimestamp(psutil.boot_time())
    uptime = datetime.now() - boot_time

    # Network Status
    status = network_status()

    return render_template(
        "index.html",
        cpu=cpu,
        memory=memory,
        disk=disk,
        hostname=hostname,
        ip_address=ip_address,
        os_name=os_name,
        processor=processor,
        current_time=current_time,
        uptime=uptime,
        status=status
    )


if __name__ == "__main__":
    app.run(debug=True)