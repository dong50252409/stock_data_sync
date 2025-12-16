"""
文件扫描模块
只负责：遍历目录、过滤文件、创建目标目录、返回路径
"""

import os
from pathlib import Path
from fnmatch import fnmatch
from typing import List, Generator, Tuple
from logger_config import get_logger

logger = get_logger()


class FileScanner:
    """文件扫描器"""
    
    def __init__(self, allow_patterns: List[str] = None):
        self.allow_patterns = allow_patterns or []
        
    def _should_allow(self, path: Path, base_path: Path) -> bool:
        """检查顶级目录是否被允许"""
        if not self.allow_patterns:
            return True
        
        try:
            rel_path = path.relative_to(base_path)
        except ValueError:
            return False
        
        parts = str(rel_path).replace('\\', '/').split('/')
        top_level = parts[0] if len(parts) > 1 else path.name
        
        for pattern in self.allow_patterns:
            if fnmatch(top_level, pattern):
                return True
        return False
    
    def iter_files(self, source_dir: Path, target_dir: Path) -> Generator[Tuple[Path, Path], None, None]:
        """
        迭代遍历源目录
        
        Yields:
            元组：(源文件路径, 目标文件路径)
        """
        if not source_dir.exists() or not source_dir.is_dir():
            logger.error(f"源目录无效: {source_dir}")
            return
        
        if not target_dir.exists():
            target_dir.mkdir(parents=True, exist_ok=True)
            logger.info(f"创建目标目录: {target_dir}")
        
        for root, dirs, filenames in os.walk(source_dir):
            root_path = Path(root)
            
            if not self._should_allow(root_path, source_dir):
                dirs.clear()
                continue
            
            for filename in filenames:
                source_file = root_path / filename
                rel_path = source_file.relative_to(source_dir)
                target_file = target_dir / rel_path
                
                if not target_file.parent.exists():
                    target_file.parent.mkdir(parents=True, exist_ok=True)
                
                yield (source_file, target_file)
