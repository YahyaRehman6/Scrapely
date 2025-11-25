import asyncio
import traceback

from .bot import BotasaurusBrowser
from .config import settings, logger
from .schemas import (
    RequestSchema, Response,
    Element, ErrorDetail, ErrorType, OperationStatus
)


async def execute_single_request(
        bot: BotasaurusBrowser,
        request: RequestSchema,
        loop,
        executor
) -> Response | None:
    """Execute a single request with comprehensive error handling, retries, and professional logging"""

    method_name = request.method
    kwargs = request.kwargs

    logger.debug(f"Starting execution: method={method_name}, request_id={request.request_id}, kwargs={kwargs}")

    for attempt in range(request.retry_count + 1):
        try:
            if attempt > 0:
                logger.info(f"Retrying method '{method_name}' (attempt {attempt}) after {request.retry_delay}s delay")
                await asyncio.sleep(request.retry_delay)

            # Validate method exists
            if not hasattr(bot, method_name):
                logger.error(f"Validation error: Bot has no method '{method_name}' (request_id={request.request_id})")
                return Response(
                    status=False,
                    data=None,
                    request_id=request.request_id,
                    operation_status=OperationStatus.VALIDATION_ERROR,
                    message=f"Bot has no method '{method_name}'",
                    optional=request.ignore_errors,
                    method=method_name,
                    description=request.description,
                    error_detail=ErrorDetail(
                        error_type=ErrorType.VALIDATION_ERROR,
                        error_message=f"Method '{method_name}' does not exist",
                        stack_trace=None
                    )
                )

            method = getattr(bot, method_name)
            if not callable(method):
                logger.error(f"Validation error: '{method_name}' is not callable (request_id={request.request_id})")
                return Response(
                    status=False,
                    data=None,
                    request_id=request.request_id,
                    operation_status=OperationStatus.VALIDATION_ERROR,
                    message=f"'{method_name}' is not callable",
                    optional=request.ignore_errors,
                    method=method_name,
                    description=request.description
                )

            logger.debug(f"Executing method '{method_name}' (request_id={request.request_id})")
            result = await asyncio.wait_for(
                loop.run_in_executor(executor, lambda: method(**kwargs)),
                timeout=settings.INACTIVITY_TIMEOUT
            )
            logger.info(f"Method '{method_name}' result ({result})")

            if result is True:
                logger.info(f"Method '{method_name}' succeeded (request_id={request.request_id})")
                return Response(
                    status=True,
                    data=None,
                    message="",
                    request_id=request.request_id,
                    operation_status=OperationStatus.SUCCESS,
                    optional=request.ignore_errors,
                    retry_attempt=attempt,
                    method=method_name,
                    description=request.description
                )

            elif result is False:
                last_error = "Operation returned False"
                if attempt < request.retry_count:
                    logger.warning(f"Method '{method_name}' returned False, retrying... (attempt {attempt})")
                    continue
                logger.error(
                    f"Method '{method_name}' failed after {attempt + 1} attempts (request_id={request.request_id})")
                return Response(
                    status=False,
                    data=None,
                    request_id=request.request_id,
                    operation_status=OperationStatus.FAILED,
                    message=f"Operation returned False after {attempt + 1} attempts",
                    optional=request.ignore_errors,
                    retry_attempt=attempt,
                    method=method_name,
                    description=request.description,
                    error_detail=ErrorDetail(
                        error_type=ErrorType.ELEMENT_NOT_FOUND,
                        error_message=last_error,
                        stack_trace=None
                    )
                )

            elif isinstance(result, (list, dict, str, Element)):
                data = result if not isinstance(result, str) else {"text": result}
                logger.info(f"Method '{method_name}' returned data successfully (request_id={request.request_id})")
                return Response(
                    status=True,
                    message=None,
                    request_id=request.request_id,
                    operation_status=OperationStatus.SUCCESS,
                    data=data,
                    optional=request.ignore_errors,
                    retry_attempt=attempt,
                    method=method_name,
                    description=request.description,
                    error_detail=None
                )
            else:
                logger.error(
                    f"Unexpected result type from '{method_name}': {type(result)} (request_id={request.request_id})")
                return Response(
                    status=False,
                    request_id=request.request_id,
                    operation_status=OperationStatus.FAILED,
                    message=f"Unexpected result type: {type(result)}",
                    optional=request.ignore_errors,
                    method=method_name,
                    description=request.description
                )

        except asyncio.TimeoutError:
            last_error = "Operation timed out"
            logger.warning(f"Timeout on method '{method_name}' (attempt {attempt}, request_id={request.request_id})")
            if attempt >= request.retry_count:
                return Response(
                    status=False,
                    request_id=request.request_id,
                    operation_status=OperationStatus.TIMEOUT,
                    message=last_error,
                    optional=request.ignore_errors,
                    retry_attempt=attempt,
                    method=method_name,
                    description=request.description,
                    error_detail=ErrorDetail(
                        error_type=ErrorType.TIMEOUT,
                        error_message=last_error
                    )
                )

        except Exception as e:
            last_error = str(e)
            logger.exception(
                f"Exception on method '{method_name}' (attempt {attempt}, request_id={request.request_id}): {last_error}")
            if attempt >= request.retry_count:
                return Response(
                    status=False,
                    request_id=request.request_id,
                    operation_status=OperationStatus.FAILED,
                    message=f"Exception after {attempt + 1} attempts: {last_error}",
                    optional=request.ignore_errors,
                    retry_attempt=attempt,
                    method=method_name,
                    description=request.description,
                    error_detail=ErrorDetail(
                        # error_type=bot._classify_error(e, kwargs),
                        error_message=last_error,
                        stack_trace=traceback.format_exc()
                    )
                )
