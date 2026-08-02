import os
from dotenv import load_dotenv

# Load environment variables from .env file if it exists
load_dotenv()

class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "network-monitor-super-secret-key")
    DEBUG = os.environ.get("DEBUG", "True").lower() == "true"
    PORT = int(os.environ.get("PORT", 5000))
    HOST = os.environ.get("HOST", "0.0.0.0")
    
    # Alert thresholds
    ALERT_CPU_THRESHOLD = float(os.environ.get("ALERT_CPU_THRESHOLD", 80.0))
    ALERT_MEMORY_THRESHOLD = float(os.environ.get("ALERT_MEMORY_THRESHOLD", 85.0))
    ALERT_DISK_THRESHOLD = float(os.environ.get("ALERT_DISK_THRESHOLD", 90.0))
    
    # Logging Config
    LOG_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "logs", "app.log")
    LOG_LEVEL = os.environ.get("LOG_LEVEL", "INFO")
class DevelopmentConfig(Config):
    DEBUG = True

class ProductionConfig(Config):
    DEBUG = False

# Mapping configurations
configs = {
    "development": DevelopmentConfig,
    "production": ProductionConfig,
    "default": DevelopmentConfig
}

def get_config():
    env = os.environ.get("FLASK_ENV", "development").lower()
    return configs.get(env, configs["default"])
