"""
增量同步模块
负责：对比文件、选择同步方式、执行同步
"""

import os
import shutil
from pathlib import Path
from typing import Tuple, Dict
from io import BytesIO
from logger_config import get_logger

logger = get_logger()

from pyrsync import signature, delta, patch, get_signature_args


class DeltaSync:
    """增量同步类"""
    
    def __init__(self, source_base: Path = None):
        """
        初始化
        
        Args:
            source_base: 源目录基础路径（用于日志显示相对路径）
        """
        self.source_base = source_base
    
    def sync_file(self, source_file: Path, target_file: Path) -> Tuple[bool, Dict]:
        """
        同步文件
        
        职责：
        1. 对比时间戳判断是否需要同步
        2. 选择同步方式（增量/完整复制）
        3. 执行同步
        
        Args:
            source_file: 源文件路径
            target_file: 目标文件路径
            
        Returns:
            (成功标志, 统计信息)
        """
        rel_path = str(source_file.relative_to(self.source_base)) if self.source_base else source_file.name
        
        # 目标文件不存在,则完整复制
        if not target_file.exists():
            return self._full_copy(source_file, target_file, rel_path, is_new=True)
        
        # 比较时间戳 如果源文件修改时间小于等于目标文件修改时间，则无需同步
        source_mtime = os.path.getmtime(source_file)
        target_mtime = os.path.getmtime(target_file)
        if source_mtime <= target_mtime:
            return True, {'method': 'skip', 'is_new_file': False}
        else:
            # 使用增量同步
            success, stats = self._delta_sync(source_file, target_file, rel_path)
            if success:
                return True, stats
            else:
                # 增量失败，降级到完整复制
                return self._full_copy(source_file, target_file, rel_path, is_new=False)
    
    def _full_copy(self, source_file: Path, target_file: Path, rel_path: str, is_new: bool) -> Tuple[bool, Dict]:
        """完整复制"""
        try:
            source_size = source_file.stat().st_size
            shutil.copy2(source_file, target_file)
            
            # 日志
            size_mb = source_size / (1024 * 1024)
            logger.info(f"{rel_path} [{size_mb:.2f}MB]")
            
            return True, {'method': 'full','is_new_file': is_new}
        except Exception as e:
            logger.error(f"复制失败 {rel_path}: {str(e)}")
            return False, {'error': str(e)}
    
    def _delta_sync(self, source_file: Path, target_file: Path, rel_path: str) -> Tuple[bool, Dict]:
        """增量同步"""
        try:
            source_size = source_file.stat().st_size
            
            # 读取文件
            with open(source_file, 'rb') as f:
                src_data = f.read()
            with open(target_file, 'rb') as f:
                dst_data = f.read()
            
            # 生成签名
            dst_io = BytesIO(dst_data)
            sig_io = BytesIO()
            magic, block_len, strong_len = get_signature_args(len(dst_data))
            signature(dst_io, sig_io, strong_len, magic, block_len)
            
            # 生成增量
            src_io = BytesIO(src_data)
            sig_io.seek(0)
            delta_io = BytesIO()
            delta(src_io, sig_io, delta_io)
            
            # 应用补丁
            dst_io.seek(0)
            delta_io.seek(0)
            out_io = BytesIO()
            patch(dst_io, delta_io, out_io)
            
            # 写入文件
            temp_file = target_file.with_suffix(target_file.suffix + '.tmp')
            try:
                with open(temp_file, 'wb') as f:
                    f.write(out_io.getvalue())
                shutil.move(str(temp_file), str(target_file))
                shutil.copystat(str(source_file), str(target_file))
            finally:
                if temp_file.exists():
                    temp_file.unlink()
            
            # 日志
            size_mb = source_size / (1024 * 1024)
            logger.info(f"{rel_path} [{size_mb:.2f}MB] 增量")
            
            return True, {'method': 'delta','is_new_file': False}
        except Exception as e:
            logger.warning(f"增量同步失败 {rel_path}: {str(e)}，将使用完整复制")
            return False, {'error': str(e)}
