# Testing Instructions: Realtime Conversation with Tools App

This document provides step-by-step instructions to set up and test the Realtime Conversation with Tools application.

## 1. Prerequisites

Before you begin, ensure you have the following:

*   **Python 3.7+:** Download from [python.org](https://www.python.org/downloads/).
*   **Python Libraries:**
    *   It's highly recommended to use a Python virtual environment.
        ```bash
        # Create a virtual environment (e.g., in the project directory)
        python -m venv .venv
        # Activate it
        # On macOS and Linux:
        source .venv/bin/activate
        # On Windows (Command Prompt):
        # .venv\Scripts\activate.bat
        # On Windows (PowerShell):
        # .venv\Scripts\Activate.ps1
        ```
    *   Install the necessary libraries:
        ```bash
        pip install google-generativeai websockets asyncio
        ```
        *(Note: `asyncio` is part of the standard library since Python 3.4. `aiohttp` is a common async HTTP client that `google-generativeai` might use for certain operations, but `websockets` is the primary one for this server.)*
*   **Modern Web Browser:** Google Chrome, Mozilla Firefox, or Microsoft Edge are recommended.
*   **Google API Key:**
    *   You need a Google API key with access to the Gemini API (specifically models that support function calling and potentially "live" features if you are using a live model). You can get one from [Google AI Studio](https://aistudio.google.com/app/apikey).
    *   Set the `GOOGLE_API_KEY` environment variable:
        *   **Linux/macOS (bash/zsh):**
            ```bash
            export GOOGLE_API_KEY="YOUR_API_KEY_HERE"
            ```
            (Add this to your `~/.bashrc`, `~/.zshrc`, or current session)
        *   **Windows (Command Prompt):**
            ```cmd
            set GOOGLE_API_KEY=YOUR_API_KEY_HERE
            ```
        *   **Windows (PowerShell):**
            ```powershell
            $env:GOOGLE_API_KEY="YOUR_API_KEY_HERE"
            ```
*   **Optional: Google GenAI Model Name (`GOOGLE_GENAI_MODEL`):**
    *   The `server.py` defaults to `models/gemini-1.5-flash-latest` or a model specified by `GOOGLE_GENAI_LIVE_MODEL`. If you want to use a different compatible model, you can set the `GOOGLE_GENAI_MODEL` environment variable similarly to the API key.
    *   For true "live" interactive features (like interim results, though not fully implemented in this version), a model like `models/gemini-2.0-flash-live-001` (Google AI) or its Vertex AI equivalent would be needed. The current example primarily uses buffered audio and function calling.

## 2. Running the Application

1.  **Start the Python WebSocket Server:**
    *   Open your terminal or command prompt.
    *   Navigate to the directory where `server.py` is located.
    *   Ensure your virtual environment (if created) is activated.
    *   Run the server:
        ```bash
        python server.py
        ```
    *   You should see log messages indicating the server has started, e.g., `INFO:__main__:Starting WebSocket server on localhost:8765`.

2.  **Open the Web Interface:**
    *   Locate the `index.html` file in your project directory.
    *   Open it directly in your web browser (e.g., right-click the file and choose "Open with" your preferred browser, or use File > Open File in the browser menu).

## 3. Testing Steps & Expected Outcomes

### 3.1. Initial Connection

*   **Browser:**
    *   Open the browser's developer console (usually by pressing `F12` and going to the "Console" tab).
    *   **Expected:** You should see a message like `WebSocket connection established.`
*   **Server Terminal:**
    *   **Expected:** You should see messages like:
        *   `INFO:websockets.server:client connected` (or similar from `websockets` library)
        *   `INFO:__main__:Client connected from ...`
        *   `INFO:__main__:Attempting to connect to live model...`
        *   `INFO:__main__:Successfully connected to live session with model.`
*   **Webpage (`index.html`):**
    *   **Expected:** The conversation area should display:
        *   `System: Connected to server.`
        *   `System: Connected to AI model.` (This message might vary slightly based on `server.py`'s `send_to_client` calls for system messages)

### 3.2. Audio Input (Press-to-Talk)

1.  **Action:** Press and hold the "Press and Hold to Talk" button on the webpage.
2.  Your browser might ask for microphone permission. Please **Allow** it.
3.  **Action:** While holding the button, speak a short phrase, for example: `"Hello, what's the weather like in London?"`
4.  **Action:** Release the button.

*   **Expected Outcomes:**
    *   **Button:** The button text should change to "Recording..." while pressed and revert to "Press and Hold to Talk" upon release. Its background color might also change.
    *   **Browser Console:** Logs related to audio recording (`MediaRecorder`), data availability, and WebSocket sending (e.g., `Message from server: ...` if server acknowledges).
    *   **Server Terminal:**
        *   `INFO:__main__:Received from client: type='audio'`
        *   `INFO:__main__:Sending X bytes of audio/webm audio to model.` (X will be the size of the audio data)
        *   `INFO:__main__:Sent audio as client_content to model, turn_complete=True.`
    *   **Webpage Conversation Area:**
        *   `User: [Audio Sent]`

### 3.3. Model Text Response

*   **Expected Outcomes (following the audio input):**
    *   **Webpage Conversation Area:**
        *   `System: Model is thinking...` (or similar, appears when server sends `model_turn_start`)
    *   **Server Terminal:**
        *   `DEBUG:google.generativeai._client:Making http request...` (or similar, if debug logging for genai is enabled)
        *   `INFO:__main__:Raw message from model: ...` (shows the structure of the message from the AI)
        *   `INFO:__main__:Model text response: [Actual text response from the AI]`
    *   **Webpage Conversation Area:**
        *   `Model: [Actual text response from the AI, e.g., "Hello! I can help you with that." or similar]`
        *   `System: Model processing complete.` (or similar, appears when server sends `model_turn_end`)

### 3.4. Tool Use (Weather Example)

*   If your spoken phrase was something like `"What's the weather in Paris?"` that should trigger the `get_weather` tool.
*   **Expected Outcomes:**
    *   **Server Terminal:**
        *   `INFO:__main__:Model tool call: [Details of the function call request from the model]`
        *   `INFO:__main__:Executing tool 'get_weather' for location: Paris. Result: {'temperature': '22C', ...}`
        *   `INFO:__main__:Sent tool responses to model: [Details of the response sent back to the model]`
        *   Subsequently, more logs about the model's final text response incorporating the tool result.
    *   **Webpage `tool_display_area`:**
        ```
        TOOL DISPLAY AREA
        Weather Widget (or similar title)
        City: Paris
        Condition: Partly Cloudy (or as simulated)
        Temperature: 22C
        Humidity: 60%
        ```
        *(The exact formatting depends on `script.js` and the data from `server.py`)*
    *   **Webpage Conversation Area:**
        *   `System: Tool updated: weather_widget`
        *   `Model: The weather in Paris is Partly Cloudy, 22C with 60% humidity.` (or a similar message from the AI, incorporating the tool's information)

### 3.5. Multi-Turn Conversation

1.  **Action:** After the model responds, press and hold the button again and ask a follow-up question (e.g., "Thanks! And what about Berlin?").
*   **Expected Outcomes:**
    *   The conversation continues, with your new audio input being processed and the model providing a relevant response. The `conversation_area` should append new messages. If you ask about weather in another city, the `tool_display_area` should update.

### 3.6. Error Handling (Optional Tests)

*   **Server Disconnection:**
    1.  While the application is running and connected, stop the `python server.py` script in your terminal (e.g., using `Ctrl+C`).
    2.  **Expected:** The webpage should show a message like `System: Disconnected from server.` or `System: WebSocket connection error.`
*   **Microphone Permission Denied:**
    1.  If you haven't already, revoke microphone permission for the site in your browser settings.
    2.  Try to press and hold the "Press and Hold to Talk" button.
    3.  **Expected:** The webpage should show an error message like `System: Error accessing microphone. Please grant permission.` or similar.

## 4. Troubleshooting Tips

*   **Check Server Console:** Look for any error messages or tracebacks in the terminal where `server.py` is running.
*   **Check Browser Developer Console:** Open with `F12` (or `Cmd+Opt+J` on Mac) and look for errors in the "Console" tab. Also check the "Network" tab to inspect WebSocket traffic.
*   **`GOOGLE_API_KEY`:**
    *   Ensure it's correctly set as an environment variable.
    *   Verify the key is valid and has the necessary Gemini API permissions.
    *   If you recently created the key, it might take a few minutes to become active.
*   **Model Name:**
    *   Ensure the `MODEL_NAME` in `server.py` (or set via `GOOGLE_GENAI_MODEL` / `GOOGLE_GENAI_LIVE_MODEL` environment variables) is accurate and accessible by your API key. Some models are region-specific or require specific API versions/access.
*   **Firewall/Proxy:** If you are on a corporate network, a firewall or proxy might be interfering with the WebSocket connection or calls to the Google API.
*   **Activate Virtual Environment:** If you created a virtual environment, make sure it's activated before running `pip install` and `python server.py`.

Good luck with your testing!
