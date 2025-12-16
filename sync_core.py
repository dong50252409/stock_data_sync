"""
同步核心模块
生产者线程扫描文件，消费者线程异步执行同步
"""

import asyncio
import threading
from queue import Queue
from pathlib import Path
from typing import Dict
from logger_config import get_logger
from file_scanner import FileScanner
from delta_sync import DeltaSync

logger = get_logger()


class SyncCore:
    """同步核心类"""
    
    def __init__(self, source_dir: str, target_dir: str, allow_patterns: list = None):
        self.source_dir = Path(source_dir)
        self.target_dir = Path(target_dir)
        self.scanner = FileScanner(allow_patterns or [])
        self.delta_syncer = DeltaSync(source_base=self.source_dir)
        self.stats = {'copied': 0, 'updated': 0, 'skipped': 0, 'failed': 0}
        self.queue = Queue()
    
    def _producer(self):
        """生产者：扫描文件并放入队列"""
        for source_file, target_file in self.scanner.iter_files(self.source_dir, self.target_dir):
            self.queue.put((source_file, target_file))
        self.queue.put(None)
    
    async def _sync_one(self, source_file: Path, target_file: Path):
        """异步同步单个文件"""
        loop = asyncio.get_event_loop()
        success, stats = await loop.run_in_executor(
            None, self.delta_syncer.sync_file, source_file, target_file
        )
        
        if success:
            method = stats.get('method', 'full')
            if method == 'skip':
                self.stats['skipped'] += 1
            elif stats.get('is_new_file'):
                self.stats['copied'] += 1
            else:
                self.stats['updated'] += 1
        else:
            self.stats['failed'] += 1
    
    async def _consume_async(self):
        """异步消费队列"""
        batch_size = 10
        tasks = []
        
        while True:
            item = self.queue.get()
            if item is None:
                break
            
            source_file, target_file = item
            tasks.append(asyncio.create_task(self._sync_one(source_file, target_file)))
            
            if len(tasks) >= batch_size:
                await asyncio.gather(*tasks)
                tasks = []
        
        if tasks:
            await asyncio.gather(*tasks)
    
    def _consumer(self):
        """消费者线程：运行异步事件循环"""
        asyncio.run(self._consume_async())
    
    def sync(self) -> Dict:
        """执行同步"""
        self.stats = {'copied': 0, 'updated': 0, 'skipped': 0, 'failed': 0}
        
        if not self.source_dir.exists():
            logger.error(f"源目录不存在: {self.source_dir}")
            return self.stats
        
        
        
        producer = threading.Thread(target=self._producer)
        consumer = threading.Thread(target=self._consumer)
        
        producer.start()
        consumer.start()
        
        producer.join()
        consumer.join()
        
        return self.stats
