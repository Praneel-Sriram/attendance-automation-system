import logging
import os 
LOG_DIR = "output/logs"
os.makedirs(LOG_DIR, exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler(os.path.join(LOG_DIR, "attendance_system.log")),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger("attendance_System")
