import os
import time
import socket
import platform
from datetime import datetime
import psutil
import logging
from utils.helpers import format_bytes, format_duration, safe_subprocess_run

class SystemService:
    _prev_net_io = None
    _prev_net_time = None

    @classmethod
    def get_basic_info(cls):
        """Returns basic, fast-changing host identifiers and time info"""
        hostname = socket.gethostname()
        try:
            ip_address = socket.gethostbyname(hostname)
        except Exception:
            ip_address = "127.0.0.1"

        boot_time_timestamp = psutil.boot_time()
        uptime_seconds = time.time() - boot_time_timestamp
        
        return {
            "hostname": hostname,
            "ip_address": ip_address,
            "os_name": f"{platform.system()} {platform.release()}",
            "os_version": platform.version(),
            "architecture": platform.machine(),
            "system_time": datetime.now().strftime("%Y-%m-%d %I:%M:%S %p"),
            "boot_time": datetime.fromtimestamp(boot_time_timestamp).strftime("%Y-%m-%d %I:%M:%S"),
            "uptime_seconds": uptime_seconds,
            "uptime_formatted": format_duration(uptime_seconds),
            "python_version": platform.python_version()
        }

    @classmethod
    def get_cpu_metrics(cls):
        """Returns CPU usage details"""
        cpu_percent = psutil.cpu_percent(interval=None)
        cpu_per_cpu = psutil.cpu_percent(interval=None, percpu=True)
        cpu_count_logical = psutil.cpu_count()
        cpu_count_physical = psutil.cpu_count(logical=False)
        
        freq = psutil.cpu_freq()
        freq_info = {
            "current": f"{freq.current:.2f} MHz" if freq else "N/A",
            "min": f"{freq.min:.2f} MHz" if freq and freq.min else "N/A",
            "max": f"{freq.max:.2f} MHz" if freq and freq.max else "N/A"
        }

        # Status rules
        status = "healthy"
        if cpu_percent >= 90:
            status = "critical"
        elif cpu_percent >= 80:
            status = "warning"

        return {
            "percent": cpu_percent,
            "cores_percent": cpu_per_cpu,
            "logical_cores": cpu_count_logical,
            "physical_cores": cpu_count_physical,
            "frequency": freq_info,
            "status": status
        }

    @classmethod
    def get_memory_metrics(cls):
        """Returns physical memory usage"""
        mem = psutil.virtual_memory()
        
        status = "healthy"
        if mem.percent >= 90:
            status = "critical"
        elif mem.percent >= 80:
            status = "warning"

        return {
            "total": format_bytes(mem.total),
            "available": format_bytes(mem.available),
            "used": format_bytes(mem.used),
            "percent": mem.percent,
            "status": status
        }

    @classmethod
    def get_disk_metrics(cls):
        """Returns overall disk details and individual partitions"""
        partitions = []
        overall_total = 0
        overall_used = 0
        overall_free = 0

        for part in psutil.disk_partitions(all=False):
            if os.name == 'nt' and 'cdrom' in part.opts:
                continue
            try:
                usage = psutil.disk_usage(part.mountpoint)
                overall_total += usage.total
                overall_used += usage.used
                overall_free += usage.free

                partitions.append({
                    "device": part.device,
                    "mountpoint": part.mountpoint,
                    "fstype": part.fstype,
                    "opts": part.opts,
                    "total": format_bytes(usage.total),
                    "used": format_bytes(usage.used),
                    "free": format_bytes(usage.free),
                    "percent": usage.percent
                })
            except PermissionError:
                continue
            except Exception:
                continue

        overall_percent = 0.0
        if overall_total > 0:
            overall_percent = round((overall_used / overall_total) * 100, 1)

        status = "healthy"
        if overall_percent >= 90:
            status = "critical"
        elif overall_percent >= 80:
            status = "warning"

        return {
            "total": format_bytes(overall_total),
            "used": format_bytes(overall_used),
            "free": format_bytes(overall_free),
            "percent": overall_percent,
            "partitions": partitions,
            "status": status
        }

    @classmethod
    def get_network_metrics(cls):
        """Returns network configuration, interfaces, and speed calculations"""
        interfaces = []
        net_if_addrs = psutil.net_if_addrs()
        net_if_stats = psutil.net_if_stats()

        for name, addrs in net_if_addrs.items():
            ip_v4 = "N/A"
            mac_addr = "N/A"
            for addr in addrs:
                if addr.family == socket.AF_INET:
                    ip_v4 = addr.address
                elif addr.family == psutil.AF_LINK or (hasattr(socket, 'AF_PACKET') and addr.family == socket.AF_PACKET):
                    mac_addr = addr.address

            stats = net_if_stats.get(name)
            is_up = stats.isup if stats else False
            speed = f"{stats.speed} Mbps" if stats and stats.speed > 0 else "Unknown"

            interfaces.append({
                "name": name,
                "ip": ip_v4,
                "mac": mac_addr,
                "is_up": is_up,
                "speed": speed
            })

        current_net_io = psutil.net_io_counters()
        current_time = time.time()

        upload_speed = "0 B/s"
        download_speed = "0 B/s"

        if cls._prev_net_io and cls._prev_net_time:
            time_delta = current_time - cls._prev_net_time
            if time_delta > 0:
                sent_delta = current_net_io.bytes_sent - cls._prev_net_io.bytes_sent
                recv_delta = current_net_io.bytes_recv - cls._prev_net_io.bytes_recv
                
                upload_speed = f"{format_bytes(sent_delta / time_delta)}/s"
                download_speed = f"{format_bytes(recv_delta / time_delta)}/s"

        cls._prev_net_io = current_net_io
        cls._prev_net_time = current_time

        return {
            "interfaces": interfaces,
            "bytes_sent": format_bytes(current_net_io.bytes_sent),
            "bytes_recv": format_bytes(current_net_io.bytes_recv),
            "upload_speed": upload_speed,
            "download_speed": download_speed
        }

    @classmethod
    def get_battery_info(cls):
        """Returns battery status if a battery is detected"""
        try:
            battery = psutil.sensors_battery()
            if battery:
                return {
                    "percent": battery.percent,
                    "power_plugged": battery.power_plugged,
                    "secsleft": "unlimited" if battery.secsleft == psutil.POWER_TIME_UNLIMITED else (
                        "unknown" if battery.secsleft == psutil.POWER_TIME_UNKNOWN else format_duration(battery.secsleft)
                    )
                }
        except Exception as e:
            logging.debug("Error checking battery status: %s", str(e))
        return None

    @classmethod
    def get_users_info(cls):
        """Returns details of logged-in users"""
        users_list = []
        try:
            for user in psutil.users():
                users_list.append({
                    "name": user.name,
                    "terminal": user.terminal or "N/A",
                    "host": user.host or "Local",
                    "started": datetime.fromtimestamp(user.started).strftime("%Y-%m-%d %H:%M:%S") if user.started else "N/A"
                })
        except Exception as e:
            logging.debug("Error querying users: %s", str(e))
        return users_list

    @classmethod
    def run_network_latency_check(cls):
        """Performs a ping measurement latency check using secure subprocess"""
        is_windows = (platform.system().lower() == "windows")
        ping_args = ["ping", "-n", "1", "8.8.8.8"] if is_windows else ["ping", "-c", "1", "8.8.8.8"]
        
        result = safe_subprocess_run(ping_args, timeout=4)
        if not result.get("success"):
            return {"status": "Disconnected", "latency": "N/A", "details": result.get("error")}
            
        stdout = result.get("stdout", "")
        latency = "Unknown"
        import re
        match = re.search(r"time[=<](\d+(?:\.\d+)?)\s*(?:ms)?", stdout, re.IGNORECASE)
        if match:
            latency = f"{match.group(1)} ms"
        elif "Average =" in stdout:
            match_avg = re.search(r"Average\s*=\s*(\d+)\s*(?:ms)?", stdout, re.IGNORECASE)
            if match_avg:
                latency = f"{match_avg.group(1)} ms"

        status = "Disconnected"
        if "reply from" in stdout.lower() or "bytes from" in stdout.lower():
            status = "Connected"

        return {
            "status": status,
            "latency": latency,
            "raw_output": stdout.strip()
        }
