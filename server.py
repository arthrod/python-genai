import asyncio
import websockets
import google.genai as genai
from google.genai import types
import json
import os
import base64
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# --- Configuration ---
WEBSOCKET_HOST = os.environ.get("WEBSOCKET_HOST", "localhost")
WEBSOCKET_PORT = int(os.environ.get("WEBSOCKET_PORT", 8765))
# Ensure GOOGLE_API_KEY is set as an environment variable
# Example: export GOOGLE_API_KEY="YOUR_API_KEY"

MODEL_NAME = os.environ.get("GOOGLE_GENAI_MODEL", "models/gemini-1.5-flash-latest") # Using a generally available model, ensure it supports live/streaming if that's the primary goal or adjust. For true "live" features, specific models are needed.
# For true "live" functionality, a model like "models/gemini-2.0-flash-live-001" or a Vertex equivalent is needed.
# The "gemini-1.5-flash-latest" is a good general model that supports function calling.
# If GOOGLE_GENAI_LIVE_MODEL is set, prefer that.
if os.environ.get("GOOGLE_GENAI_LIVE_MODEL"):
    MODEL_NAME = os.environ.get("GOOGLE_GENAI_LIVE_MODEL")


# --- Tool Definition ---
WEATHER_TOOL_SCHEMA = types.Tool(
    function_declarations=[
        types.FunctionDeclaration(
            name="get_weather",
            description="Gets the current weather for a specified location.",
            parameters=types.Schema(
                type=types.Type.OBJECT,
                properties={
                    "location": types.Schema(type=types.Type.STRING, description="The city and state, e.g., San Francisco, CA")
                },
                required=["location"]
            )
        )
    ]
)

# --- WebSocket Helper ---
async def send_to_client(websocket, message_dict):
    """Sends a JSON message to the client."""
    try:
        await websocket.send(json.dumps(message_dict))
    except websockets.exceptions.ConnectionClosed:
        logger.warning("Client connection closed, unable to send message.")
    except Exception as e:
        logger.error(f"Error sending message to client: {e}")


# --- WebSocket Handler ---
async def handler(websocket, path):
    logger.info(f"Client connected from {websocket.remote_address}")

    api_key = os.environ.get("GOOGLE_API_KEY")
    if not api_key:
        logger.error("GOOGLE_API_KEY not found in environment variables.")
        await send_to_client(websocket, {"type": "error", "data": {"message": "Server configuration error: Missing API key."}})
        return

    try:
        # Configure the client within the handler if preferred, or globally.
        # Using client = genai.Client() allows for more direct control if needed.
        # genai.configure(api_key=api_key) # Can be called multiple times, but usually once is enough.
        # Let's initialize a client instance to be sure.
        client = genai.GenerativeModel(model_name=MODEL_NAME, tools=[WEATHER_TOOL_SCHEMA])
        # For the 'live' API, the connection method is different.
        # The provided code uses client.aio.live.connect, which is correct for the live API.
        # Let's adjust the client initialization for that pattern.
        # The `genai.Client` is for the general SDK, `genai.GenerativeModel` is for specific model interactions.
        # For `client.aio.live.connect`, we don't pre-initialize `GenerativeModel` this way.
        # The `genai.configure` or `genai.Client(api_key=...)` is what's needed for the `client.aio.live.connect` method.
        # Ensure genai is configured before calling client.aio.live.connect
        genai.configure(api_key=api_key, client_options={"api_endpoint": os.environ.get("GOOGLE_API_ENDPOINT")})


    except Exception as e:
        logger.error(f"Failed to initialize Google GenAI client: {e}")
        await send_to_client(websocket, {"type": "error", "data": {"message": "Server configuration error for AI service."}})
        return

    live_session = None # To be used by client.aio.live.connect

    try:
        connect_config = types.LiveConnectConfig(
            tools=[WEATHER_TOOL_SCHEMA],
            response_modalities=[types.ResponseModality.TEXT] # Model will primarily respond with text.
        )
        logger.info(f"Attempting to connect to live model: {MODEL_NAME} with config: {connect_config}")

        # The client.aio.live.connect itself is an async context manager
        # We need an actual `client` instance from `genai.Client()` to call `aio.live.connect`
        sdk_client = genai.Client() # Use the default configured client

        async with sdk_client.aio.live.connect(model=MODEL_NAME, config=connect_config) as session:
            live_session = session
            logger.info("Successfully connected to live session with model.")
            await send_to_client(websocket, {"type": "system", "data": {"message": "Connected to AI model."}})

            async for message_json in websocket:
                try:
                    client_msg = json.loads(message_json)
                    msg_type = client_msg.get("type")
                    logger.info(f"Received from client: type='{msg_type}'")

                    if msg_type == "audio":
                        audio_data_b64 = client_msg.get("data")
                        mime_type = client_msg.get("mime_type", "audio/webm")
                        if not audio_data_b64:
                            logger.warning("Audio message received without data.")
                            await send_to_client(websocket, {"type": "error", "data": {"message": "Empty audio data received."}})
                            continue

                        audio_bytes = base64.b64decode(audio_data_b64)
                        logger.info(f"Sending {len(audio_bytes)} bytes of {mime_type} audio to model.")

                        # Using send_client_content for a distinct user turn with audio.
                        content_parts = [types.Part(inline_data=types.Blob(data=audio_bytes, mime_type=mime_type))]
                        await session.send_client_content(
                            turns=[types.Content(role="user", parts=content_parts)],
                            turn_complete=True
                        )
                        logger.info("Sent audio as client_content to model, turn_complete=True.")

                    elif msg_type == "text":
                        text_input = client_msg.get("data")
                        if not text_input:
                            logger.warning("Text message received without data.")
                            await send_to_client(websocket, {"type": "error", "data": {"message": "Empty text data received."}})
                            continue

                        await session.send_client_content(
                            turns=[types.Content(role="user", parts=[types.Part(text=text_input)])],
                            turn_complete=True
                        )
                        logger.info(f"Sent text input: '{text_input}' to model.")

                    else:
                        logger.warning(f"Unknown message type from client: {msg_type}")
                        await send_to_client(websocket, {"type": "error", "data": {"message": f"Unknown message type: {msg_type}"}})
                        continue

                    # --- Receive model responses ---
                    await send_to_client(websocket, {"type": "model_turn_start"})
                    model_had_output = False
                    async for server_msg in session.receive():
                        model_had_output = True # Mark that we received something
                        logger.debug(f"Raw message from model: {server_msg}")

                        if server_msg.text:
                            logger.info(f"Model text response: {server_msg.text}")
                            await send_to_client(websocket, {"type": "text", "data": server_msg.text})

                        if server_msg.tool_call and server_msg.tool_call.function_calls:
                            logger.info(f"Model tool call: {server_msg.tool_call.function_calls}")
                            responses_to_model = []
                            for call in server_msg.tool_call.function_calls:
                                if call.name == "get_weather":
                                    location = call.args.get("location", "an unspecified location")
                                    # Simulate tool execution
                                    weather_data = {
                                        "temperature": "22C",
                                        "condition": "Partly Cloudy", # Changed for variety
                                        "city": location,
                                        "humidity": "60%"
                                    }
                                    logger.info(f"Executing tool 'get_weather' for location: {location}. Result: {weather_data}")

                                    await send_to_client(websocket, {"type": "tool_update", "tool_id": "weather_widget", "data": weather_data})

                                    responses_to_model.append(types.FunctionResponse(
                                        id=call.id,
                                        name=call.name,
                                        response={"result": f"The weather in {location} is {weather_data['condition']}, {weather_data['temperature']} with {weather_data['humidity']} humidity."}
                                    ))
                                else:
                                    logger.warning(f"Unknown tool call: {call.name}")
                                    responses_to_model.append(types.FunctionResponse(
                                        id=call.id,
                                        name=call.name,
                                        response={"error": f"Tool '{call.name}' is not implemented on this server."}
                                    ))

                            if responses_to_model:
                                await session.send_tool_response(function_responses=responses_to_model)
                                logger.info(f"Sent tool responses to model: {responses_to_model}")

                        if server_msg.server_content and server_msg.server_content.turn_complete:
                            logger.info("Model signaled turn complete.")
                            await send_to_client(websocket, {"type": "model_turn_end"})
                            break

                    if not model_had_output: # If model didn't send anything back (e.g. only ack)
                        logger.info("Model did not produce output for this turn, but turn is considered complete.")
                        await send_to_client(websocket, {"type": "model_turn_end"})


                except json.JSONDecodeError:
                    logger.error("Invalid JSON received from client.")
                    await send_to_client(websocket, {"type": "error", "data": {"message": "Invalid message format."}})
                except websockets.exceptions.ConnectionClosed:
                    logger.info("Client connection closed during message processing.")
                    break
                except Exception as e:
                    logger.error(f"Error processing client message or model response: {e}", exc_info=True)
                    await send_to_client(websocket, {"type": "error", "data": {"message": f"Server error: {str(e)}"}})
                    if isinstance(e, (genai.errors.PermissionDeniedError, genai.errors.AuthenticationError)):
                        logger.error("Authentication/Permission error with Google API. Stopping handler for this client.")
                        break

    except websockets.exceptions.ConnectionClosed:
        logger.info("Client connection closed.")
    except genai.errors.GoogleAPIError as e:
        logger.error(f"Google API Error during live session setup or operation: {e}", exc_info=True)
        await send_to_client(websocket, {"type": "error", "data": {"message": f"AI service error: {e}"}})
    except Exception as e:
        logger.error(f"An unexpected error occurred in the handler: {e}", exc_info=True)
        # Ensure client is notified if websocket is still open
        if websocket.open:
             await send_to_client(websocket, {"type": "error", "data": {"message": "An unexpected server error occurred."}})
    finally:
        # The `async with` statement handles session.close() automatically.
        # No need for explicit live_session.close() unless it was created outside `async with`.
        logger.info(f"Client {websocket.remote_address} disconnected. Live session closed if active.")

# --- Main Execution ---
async def main():
    api_key = os.environ.get("GOOGLE_API_KEY")
    if not api_key:
        logger.critical("CRITICAL: GOOGLE_API_KEY environment variable not set. Server cannot start.")
        return

    # Optional: Global configuration if not done per-client or if using non-Client based API calls elsewhere
    # genai.configure(api_key=api_key, client_options={"api_endpoint": os.environ.get("GOOGLE_API_ENDPOINT")})

    logger.info(f"Starting WebSocket server on {WEBSOCKET_HOST}:{WEBSOCKET_PORT}")
    logger.info(f"Using AI Model: {MODEL_NAME}")
    if os.environ.get("GOOGLE_API_ENDPOINT"):
        logger.info(f"Using Google API Endpoint: {os.environ.get('GOOGLE_API_ENDPOINT')}")


    async with websockets.serve(handler, WEBSOCKET_HOST, WEBSOCKET_PORT, max_size=1_000_000 * 5): # Increased max_size for audio
        await asyncio.Future()  # Run forever

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Server shutting down gracefully.")
    except Exception as e:
        logger.critical(f"Server failed to start or run: {e}", exc_info=True)
