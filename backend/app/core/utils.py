from datetime import datetime, timedelta, timezone

def get_china_time():
    """获取中国标准时间 (UTC+8)"""
    return datetime.now(timezone(timedelta(hours=8)))
