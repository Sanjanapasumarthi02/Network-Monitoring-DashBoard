import subprocess
import logging

def format_bytes(n):
    """
    Format bytes to human readable format (KB, MB, GB, etc.)
    """
    if n is None:
        return "N/A"
    
    symbols = ('B', 'KB', 'MB', 'GB', 'TB', 'PB')
    prefix = {}
    for i, s in enumerate(symbols):
        prefix[s] = 1 << (i * 10)
    for s in reversed(symbols):
        if n >= prefix[s]:
            value = float(n) / prefix[s]
            return f"{value:.2f} {s}"
    return f"{n} B"

def format_duration(seconds):
    """
    Format duration in seconds to human readable form (e.g., 2d 5h 12m 30s)
    """
    if seconds is None:
        return "N/A"
    
    seconds = int(seconds)
    days, seconds = divmod(seconds, 86400)
    hours, seconds = divmod(seconds, 3600)
    minutes, seconds = divmod(seconds, 60)
    
    parts = []
    if days > 0:
        parts.append(f"{days}d")
    if hours > 0 or days > 0:
        parts.append(f"{hours}h")
    if minutes > 0 or hours > 0 or days > 0:
        parts.append(f"{minutes}m")
    parts.append(f"{seconds}s")
    
    return " ".join(parts)

def safe_subprocess_run(args, timeout=5):
    """
    Executes subprocess command list safely.
    Restricts command executions to simple system diagnostic tools.
    """
    allowed_commands = {"ping", "uname", "ipconfig", "systeminfo", "netstat", "ip", "df", "route", "uptime"}
    
    if not args or args[0] not in allowed_commands:
        logging.warning("Subprocess command execution rejected: Command %s is not whitelisted", args[0] if args else "None")
        return {"success": False, "error": "Command not allowed for security reasons"}
        
    try:
        logging.info("Executing secure command: %s", " ".join(args))
        # Shell=False prevents command injection
        result = subprocess.run(
            args,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            timeout=timeout,
            shell=False
        )
        return {
            "success": True,
            "stdout": result.stdout,
            "stderr": result.stderr,
            "returncode": result.returncode
        }
    except subprocess.TimeoutExpired:
        logging.error("Command timed out: %s", " ".join(args))
        return {"success": False, "error": "Command execution timed out"}
    except Exception as e:
        logging.error("Exception during execution of %s: %s", " ".join(args), str(e))
        return {"success": False, "error": str(e)}
