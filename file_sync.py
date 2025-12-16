"""
文件同步GUI主程序
"""

import time
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext
import threading
import logging
from pathlib import Path

from sync_core import SyncCore
from logger_config import get_logger, get_log_file_path
from config_manager import ConfigManager

logger = get_logger()


class FileSyncGUI:
    """文件同步GUI应用"""
    
    def __init__(self, root):
        self.root = root
        self.root.title("文件同步工具 v1.0")
        self.root.resizable(False, False)
        
        self.config_manager = ConfigManager()
        config = self.config_manager.load_config()
        
        self.source_dir = tk.StringVar(value=config.get('source_dir', ''))
        self.target_dir = tk.StringVar(value=config.get('target_dir', ''))
        self.allow_patterns = tk.StringVar(value=config.get('allow_patterns', ''))
        
        self.create_widgets()
        self.setup_log_redirect()
        
        logger.info("="*60)
        logger.info("文件同步工具已启动")
        logger.info(f"日志文件: {get_log_file_path()}")
        logger.info("="*60)
    
    def create_widgets(self):
        """创建UI组件"""
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0)
        
        # 目录选择
        dir_frame = ttk.LabelFrame(main_frame, text="目录设置", padding="10")
        dir_frame.grid(row=0, column=0, sticky=(tk.W, tk.E), pady=(0, 10))
        dir_frame.columnconfigure(1, weight=1)
        
        ttk.Label(dir_frame, text="源目录:").grid(row=0, column=0, sticky=tk.W, pady=5)
        ttk.Entry(dir_frame, textvariable=self.source_dir).grid(row=0, column=1, sticky=(tk.W, tk.E), padx=5, pady=5)
        ttk.Button(dir_frame, text="浏览...", command=self.browse_source_dir).grid(row=0, column=2, pady=5)
        
        ttk.Label(dir_frame, text="目标目录:").grid(row=1, column=0, sticky=tk.W, pady=5)
        ttk.Entry(dir_frame, textvariable=self.target_dir).grid(row=1, column=1, sticky=(tk.W, tk.E), padx=5, pady=5)
        ttk.Button(dir_frame, text="浏览...", command=self.browse_target_dir).grid(row=1, column=2, pady=5)
        
        # 允许规则
        options_frame = ttk.LabelFrame(main_frame, text="允许规则（顶级目录过滤）", padding="10")
        options_frame.grid(row=1, column=0, sticky=(tk.W, tk.E), pady=(0, 10))
        options_frame.columnconfigure(1, weight=1)
        
        ttk.Label(options_frame, text="允许规则:").grid(row=0, column=0, sticky=tk.W, pady=5)
        allow_entry = ttk.Entry(options_frame, textvariable=self.allow_patterns)
        allow_entry.grid(row=0, column=1, sticky=(tk.W, tk.E), padx=5, pady=5)
        allow_entry.bind('<FocusOut>', lambda e: self.save_config())
        ttk.Label(options_frame, text="(用逗号分隔，支持通配符如 stock*。留空则同步所有)", font=('Arial', 8)).grid(row=1, column=1, sticky=tk.W, padx=5)
        
        # 同步按钮
        control_frame = ttk.Frame(main_frame)
        control_frame.grid(row=2, column=0, sticky=(tk.W, tk.E), pady=(0, 10))
        control_frame.columnconfigure(0, weight=1)
        self.sync_btn = ttk.Button(control_frame, text="立即同步", command=self.run_sync)
        self.sync_btn.grid(row=0, column=0, padx=5, sticky=(tk.W, tk.E))
        
        # 日志区域
        log_frame = ttk.LabelFrame(main_frame, text="运行日志", padding="10")
        log_frame.grid(row=3, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        log_frame.columnconfigure(0, weight=1)
        log_frame.rowconfigure(0, weight=1)
        
        self.log_text = scrolledtext.ScrolledText(log_frame, height=15, wrap=tk.WORD, font=('Consolas', 9))
        self.log_text.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        log_control_frame = ttk.Frame(log_frame)
        log_control_frame.grid(row=1, column=0, sticky=tk.E, pady=(5, 0))
        ttk.Button(log_control_frame, text="清除日志", command=self.clear_log).grid(row=0, column=0, padx=5)
        ttk.Button(log_control_frame, text="打开日志文件", command=self.open_log_file).grid(row=0, column=1)
    
    def browse_source_dir(self):
        directory = filedialog.askdirectory(title="选择源目录")
        if directory:
            self.source_dir.set(directory)
            self.save_config()
    
    def browse_target_dir(self):
        directory = filedialog.askdirectory(title="选择目标目录")
        if directory:
            self.target_dir.set(directory)
            self.save_config()
    
    def get_allow_list(self):
        patterns = self.allow_patterns.get()
        if not patterns.strip():
            return []
        return [p.strip() for p in patterns.split(',') if p.strip()]
    
    def save_config(self):
        self.config_manager.save_config({
            'source_dir': self.source_dir.get(),
            'target_dir': self.target_dir.get(),
            'allow_patterns': self.allow_patterns.get()
        })
    
    def validate_directories(self):
        if not self.source_dir.get():
            messagebox.showerror("错误", "请选择源目录")
            return False
        if not self.target_dir.get():
            messagebox.showerror("错误", "请选择目标目录")
            return False
        if not Path(self.source_dir.get()).exists():
            messagebox.showerror("错误", f"源目录不存在: {self.source_dir.get()}")
            return False
        if self.source_dir.get() == self.target_dir.get():
            messagebox.showerror("错误", "源目录和目标目录不能相同")
            return False
        return True
    
    def run_sync(self):
        if not self.validate_directories():
            return
        self.save_config()
        self.sync_btn.config(state=tk.DISABLED)
        
        def run():
            try:
                logger.info(f"开始同步...")
                start_time = time.time()
                sync_core = SyncCore(self.source_dir.get(), self.target_dir.get(), self.get_allow_list())
                stats = sync_core.sync()
                logger.info(f"新增: {stats['copied']} | 更新: {stats['updated']} | 跳过: {stats['skipped']} | 失败: {stats['failed']}")
                elapsed = time.time() - start_time
                logger.info(f"同步完成，耗时: {elapsed:.2f}秒")
            except Exception as e:
                logger.error(f"同步失败: {str(e)}")
            finally:
                self.root.after(0, lambda: self.sync_btn.config(state=tk.NORMAL))
        
        threading.Thread(target=run, daemon=True).start()
    
    def clear_log(self):
        self.log_text.delete(1.0, tk.END)
    
    def open_log_file(self):
        import subprocess
        import platform
        try:
            if platform.system() == 'Windows':
                subprocess.run(['notepad', get_log_file_path()])
            elif platform.system() == 'Darwin':
                subprocess.run(['open', get_log_file_path()])
            else:
                subprocess.run(['xdg-open', get_log_file_path()])
        except Exception as e:
            messagebox.showerror("错误", f"无法打开日志文件: {str(e)}")
    
    def setup_log_redirect(self):
        """重定向日志到GUI"""
        class TextHandler(logging.Handler):
            def __init__(self, text_widget):
                super().__init__()
                self.text_widget = text_widget
            
            def emit(self, record):
                msg = self.format(record) + '\n'
                self.text_widget.after(0, lambda: self._insert(msg))
            
            def _insert(self, msg):
                self.text_widget.insert(tk.END, msg)
                self.text_widget.see(tk.END)
        
        handler = TextHandler(self.log_text)
        handler.setFormatter(logging.Formatter('%(asctime)s - %(levelname)s - %(message)s', datefmt='%Y-%m-%d %H:%M:%S'))
        logger.addHandler(handler)


def main():
    root = tk.Tk()
    _ = FileSyncGUI(root)
    root.protocol("WM_DELETE_WINDOW", root.destroy)
    root.mainloop()


if __name__ == "__main__":
    main()
