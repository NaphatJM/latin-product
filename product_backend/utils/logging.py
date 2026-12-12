import logging
import re


SHARE_PATH = re.compile(r'(/shares/)[^\s/?#\'"<>]+(?:[^\s\'"<>]*)')


class RedactSharePaths(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        record.msg = SHARE_PATH.sub(r'\1[redacted]', record.getMessage())
        record.args = ()
        return True
