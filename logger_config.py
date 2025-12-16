"""
日志配置模块
"""

import logging
from pathlib import Path
from datetime import datetime


class LoggerConfig:
    """日志配置类"""
    
    def __init__(self, log_dir='logs'):
        self.log_dir = Path(log_dir)
        self.log_dir.mkdir(exist_ok=True)
        self.log_file = self.log_dir / f"sync_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"
        
    def setup_logger(self, name='FileSyncLogger', level=logging.INFO):
        logger = logging.getLogger(name)
        logger.setLevel(level)
        
        if logger.handlers:
            logger.handlers.clear()
        
        formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s', datefmt='%Y-%m-%d %H:%M:%S')
        
        file_handler = logging.FileHandler(self.log_file, encoding='utf-8')
        file_handler.setLevel(level)
        file_handler.setFormatter(formatter)
        
        console_handler = logging.StreamHandler()
        console_handler.setLevel(level)
        console_handler.setFormatter(formatter)
        
        logger.addHandler(file_handler)
        logger.addHandler(console_handler)
        
        return logger
    
    def get_log_file(self):
        return str(self.log_file)


_logger_config = LoggerConfig()
logger = _logger_config.setup_logger()


def get_logger():
    return logger


def get_log_file_path():
    return _logger_config.get_log_file()
