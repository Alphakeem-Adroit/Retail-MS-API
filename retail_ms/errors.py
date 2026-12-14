from rest_framework.views import exception_handler


def api_exception_handler(exc, context):
    response = exception_handler(exc, context)
    if response is not None and isinstance(response.data, dict):
        # Preserve existing field errors and HTTP headers.
        response.data["error"] = {"status": response.status_code}
    return response
