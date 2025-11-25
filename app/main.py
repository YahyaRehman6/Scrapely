import asyncio
import json
import traceback
from concurrent.futures import ThreadPoolExecutor

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from pydantic import ValidationError

from app.schemas import (
    RequestSchema, Response, BatchRequestSchema, BatchResponse,
    ErrorDetail, ErrorType, OperationStatus
)
from .bot import BotasaurusBrowser
from .config import logger, settings
from .utils import execute_single_request

app = FastAPI(title=settings.APP_NAME)


@app.websocket("/connect")
async def websocket_endpoint(websocket: WebSocket):
    """Enhanced WebSocket endpoint with better error handling"""

    await websocket.accept()
    executor = ThreadPoolExecutor(max_workers=1)
    loop = asyncio.get_event_loop()
    bot = None

    logger.info("WebSocket connection accepted")

    try:
        # Send connection confirmation
        await websocket.send_json(Response(
            status=True,
            message="Connected to Botasaurus WebSocket Server"
        ).to_dict())

        # Initialize bot
        try:
            bot = await loop.run_in_executor(executor, BotasaurusBrowser)
            logger.info("Bot instance created successfully")
        except Exception as e:
            logger.error(f"Failed to create bot instance: {e}")
            await websocket.send_json(Response(
                status=False,
                message=f"Failed to initialize browser: {str(e)}"
            ).to_dict())
            return

        while True:
            try:
                # Receive and parse message
                raw_data = await asyncio.wait_for(
                    websocket.receive_text(),
                    timeout=settings.INACTIVITY_TIMEOUT
                )

                logger.debug(f"Received message: {raw_data[:200]}...")

                try:
                    payload = json.loads(raw_data)
                except json.JSONDecodeError as e:
                    logger.error(f"Invalid JSON: {e}")
                    await websocket.send_json(Response(
                        status=False,
                        operation_status=OperationStatus.VALIDATION_ERROR,
                        message=f"Invalid JSON: {str(e)}"
                    ).to_dict())
                    continue

                is_batch = "batch_id" in payload and "operations" in payload

                if is_batch:
                    # Handle batch request
                    try:
                        batch_request = BatchRequestSchema(**payload)
                    except ValidationError as e:
                        await websocket.send_json(Response(
                            status=False,
                            operation_status=OperationStatus.VALIDATION_ERROR,
                            message=f"Invalid batch request: {str(e)}",
                            error_detail=ErrorDetail(
                                error_message=f"Invalid batch request: {str(e)}",
                                error_type=ErrorType.VALIDATION_ERROR,
                                stack_trace=traceback.format_exc()
                            )
                        ).to_dict())
                        continue

                    results = []
                    completed = 0
                    failed = 0
                    optional_failed = 0
                    skipped = 0
                    should_stop = False

                    for idx, operation in enumerate(batch_request.operations):
                        if should_stop:
                            skipped_response = Response(
                                status=False,
                                request_id=operation.request_id,
                                operation_status=OperationStatus.SKIPPED,
                                message="Skipped due to previous required operation failure",
                                optional=operation.ignore_errors,
                                skipped=True,
                                method=operation.method,
                                description=operation.description
                            )
                            results.append(skipped_response)
                            skipped += 1
                            continue

                        response = await execute_single_request(bot, operation, loop, executor)
                        results.append(response)

                        if response.status:
                            completed += 1
                        else:
                            if operation.ignore_errors:
                                optional_failed += 1
                                logger.warning(
                                    f"⚠ Operation {idx + 1} failed (optional): {operation.method} - "
                                    f"{response.message}"
                                )
                            else:
                                should_stop = True
                                failed += 1
                                logger.error(
                                    f"✗ Operation {idx + 1} failed (required): {operation.method} - "
                                    f"{response.message}"
                                )

                    # Calculate batch metrics
                    overall_status = (failed == 0)

                    batch_response = BatchResponse(
                        status=overall_status,
                        batch_id=batch_request.batch_id,
                        message=f"Batch completed",
                        results=results,
                        completed=completed,
                        failed=failed,
                        optional_failed=optional_failed,
                        skipped=skipped
                    )

                    logger.info(batch_response.get_summary())
                    await websocket.send_json(batch_response.to_dict())

                else:
                    # Handle single request
                    try:
                        request = RequestSchema(**payload)
                    except ValidationError as e:
                        logger.error(f"Request validation error: {e}")
                        await websocket.send_json(Response(
                            status=False,
                            operation_status=OperationStatus.VALIDATION_ERROR,
                            message=f"Invalid request: {str(e)}"
                        ).to_dict())
                        continue

                    logger.info(f"Processing single request: {request.method}")
                    response = await execute_single_request(bot, request, loop, executor)
                    await websocket.send_json(response.to_dict())

            except asyncio.TimeoutError:
                logger.warning("WebSocket inactivity timeout")
                await websocket.send_json(Response(
                    status=False,
                    message="Connection timeout due to inactivity"
                ).to_dict())
                break

            except WebSocketDisconnect:
                logger.info("Client disconnected")
                await loop.run_in_executor(executor, bot.close)
                break

            except Exception as e:
                logger.exception(f"Error handling message: {e}")
                try:
                    await websocket.send_json(Response(
                        status=False,
                        message=f"Server error: {str(e)}"
                    ).to_dict())
                except:
                    await loop.run_in_executor(executor, bot.close)
                    break

    except Exception as e:
        logger.exception(f"Fatal WebSocket error: {e}")
    finally:
        if bot:
            try:
                await loop.run_in_executor(executor, bot.close)
                logger.info("Bot closed successfully")
            except Exception as e:
                logger.error(f"Error closing bot: {e}")

        try:
            await websocket.close()
        except:
            pass

        logger.info("WebSocket connection closed")
