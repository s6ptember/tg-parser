from iphone_monitor.utils.http_client import HttpClient


class BaseParser:
    def __init__(self, http_client: HttpClient):
        self.http_client = http_client
