from celery import shared_task


@shared_task
def add(x, y):
    """Example task that adds two numbers."""
    return x + y


@shared_task
def multiply(x, y):
    """Example task that multiplies two numbers."""
    return x * y


@shared_task(bind=True)
def error_handler_task(self):
    """Example task that will raise an exception to demonstrate error handling."""
    try:
        raise ValueError('This is a demo exception')
    except Exception as exc:
        # Retry task after 30 seconds, maximum 3 retries
        raise self.retry(exc=exc, countdown=30, max_retries=3) from exc
