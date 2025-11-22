# utils.py
import time
import praw
from datetime import datetime, UTC

def safe_request(safe_interval, max_retries, debug_log=None):
    """通用速率控制装饰器工厂"""
    def decorator(func):
        last_call = 0
        def wrapper(*args, **kwargs):
            nonlocal last_call
            elapsed = time.time() - last_call
            if elapsed < safe_interval:
                sleep_time = safe_interval - elapsed
                if debug_log:
                    debug_log(f"请求间隔保护: 等待 {sleep_time:.1f}s")
                time.sleep(sleep_time)
            
            retries = 0
            while retries < max_retries:
                try:
                    result = func(*args, **kwargs)
                    last_call = time.time()
                    return result
                except praw.exceptions.APIException as e:
                    if e.error_type == "RATELIMIT":
                        wait_time = max(int(str(e).split()[-2]) + 15, 60)
                        msg = f"速率限制触发，等待 {wait_time}s"
                        if debug_log:
                            debug_log(msg)
                        else:
                            print(msg)
                        time.sleep(wait_time)
                        retries += 1
                    else:
                        raise
                except Exception as e:
                    error_msg = f"请求异常: {str(e)}"
                    if debug_log:
                        debug_log(error_msg)
                    else:
                        print(error_msg)
                    time.sleep(10 * (retries + 1))
                    retries += 1
            return None
        return wrapper
    return decorator

def generate_time_windows(start_year, end_year, time_window):
    """生成时间分区"""
    windows = []
    current = datetime(start_year, 1, 1, tzinfo=UTC)
    end = datetime(end_year + 1, 1, 1, tzinfo=UTC)
    
    while current < end:
        next_window = current + time_window
        windows.append((current, min(next_window, end)))
        current = next_window
    return windows

def default_debug_log(message):
    """默认调试日志"""
    timestamp = datetime.now(UTC).strftime("%Y-%m-%d %H:%M:%S")
    print(f"[{timestamp}] {message}")