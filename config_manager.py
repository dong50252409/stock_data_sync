"""
配置管理模块
"""

import json
from pathlib import Path
from typing import Dict


class ConfigManager:
    """配置管理类"""
    
    def __init__(self, config_file: str = "config.json"):
        self.config_file = Path(config_file)
        self.default_config = {
            'source_dir': '',
            'target_dir': '',
            'allow_patterns': ''
        }
    
    def load_config(self) -> Dict:
        """加载配置"""
        if not self.config_file.exists():
            return self.default_config.copy()
        
        try:
            with open(self.config_file, 'r', encoding='utf-8') as f:
                config = json.load(f)
                for key in self.default_config:
                    if key not in config:
                        config[key] = self.default_config[key]
                return config
        except Exception:
            return self.default_config.copy()
    
    def save_config(self, config: Dict) -> bool:
        """保存配置"""
        try:
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(config, f, ensure_ascii=False, indent=2)
            return True
        except Exception:
            return False
