# middlewares.py

from scrapy import signals


class TravelokaSpiderMiddleware:
    """Middleware spider standar (tidak memodifikasi proses)."""

    @classmethod
    def from_crawler(cls, crawler):
        middleware = cls()
        crawler.signals.connect(middleware.spider_opened, signal=signals.spider_opened)
        return middleware

    def process_spider_input(self, response, spider):
        """Dipanggil sebelum response masuk ke spider."""
        return None

    def process_spider_output(self, response, result, spider):
        """Dipanggil setelah spider menghasilkan output."""
        for item in result:
            yield item

    def process_spider_exception(self, response, exception, spider):
        """Jika spider error."""
        spider.logger.error(f"[SPIDER ERROR] {exception}")
        return None

    def spider_opened(self, spider):
        spider.logger.info(f"[SPIDER OPENED] {spider.name}")


class TravelokaDownloaderMiddleware:
    """Downloader middleware standar (tidak memodifikasi request/response)."""

    @classmethod
    def from_crawler(cls, crawler):
        middleware = cls()
        crawler.signals.connect(middleware.spider_opened, signal=signals.spider_opened)
        return middleware

    def process_request(self, request, spider):
        """Dipanggil ketika request dikirim ke downloader."""
        return None

    def process_response(self, request, response, spider):
        """Dipanggil sebelum response diberikan ke spider."""
        return response

    def process_exception(self, request, exception, spider):
        """Dipanggil jika request menyebabkan exception."""
        spider.logger.error(f"[DOWNLOADER ERROR] {exception}")
        return None

    def spider_opened(self, spider):
        spider.logger.info(f"[DOWNLOADER] Spider opened: {spider.name}")
