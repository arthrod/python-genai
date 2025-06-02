# Realtime Conversation with Tools AI

This application demonstrates a realtime audio conversation system that interacts with a Google Generative AI model. It features press-to-talk audio input and showcases the model's ability to use tools (e.g., a simulated weather tool).

## Features

*   **Realtime Audio Input:** Use the "Press and Hold to Talk" button to speak to the AI.
*   **Multi-Turn Conversation:** Engage in back-and-forth dialogue with the AI.
*   **AI Tool Integration:** The AI can use predefined tools to fetch information. A sample weather tool is included.
*   **Web-Based Interface:** Simple HTML/JavaScript frontend for interaction.

## Prerequisites

*   **Python 3.7+**
*   **Modern Web Browser:** Google Chrome, Mozilla Firefox, or Microsoft Edge.
*   **Google Generative AI API Key:** You need a valid API key with access to Gemini models that support function calling (and preferably "live" features for best results with the server's intended design). Obtain one from [Google AI Studio](https://aistudio.google.com/app/apikey).

## Setup

1.  **Get the Files:**
    Ensure you have `index.html`, `script.js`, and `server.py` in the same project directory.

2.  **Create a Python Virtual Environment (Recommended):**
    Open your terminal or command prompt in the project directory:
    ```bash
    python -m venv .venv
    ```
    Activate the environment:
    *   On macOS and Linux:
        ```bash
        source .venv/bin/activate
        ```
    *   On Windows (Command Prompt):
        ```cmd
        .venv\Scripts\activate.bat
        ```
    *   On Windows (PowerShell):
        ```powershell
        .venv\Scripts\Activate.ps1
        ```

3.  **Install Python Dependencies:**
    With your virtual environment activated, install the required libraries:
    ```bash
    pip install google-generativeai websockets
    ```

4.  **Set Environment Variables:**
    You need to configure your API key for the application to access Google's AI services.

    *   **`GOOGLE_API_KEY` (Required):**
        Replace `"YOUR_API_KEY_HERE"` with your actual Google API key.
        *   Linux/macOS (bash/zsh):
            ```bash
            export GOOGLE_API_KEY="YOUR_API_KEY_HERE"
            ```
        *   Windows (Command Prompt):
            ```cmd
            set GOOGLE_API_KEY=YOUR_API_KEY_HERE
            ```
        *   Windows (PowerShell):
            ```powershell
            $env:GOOGLE_API_KEY="YOUR_API_KEY_HERE"
            ```
        *(You might want to add this to your shell's profile file, like `.bashrc` or `.zshrc`, for persistence across sessions.)*

    *   **`GOOGLE_GENAI_MODEL` / `GOOGLE_GENAI_LIVE_MODEL` (Optional):**
        The server defaults to `models/gemini-1.5-flash-latest` or a model specified by `GOOGLE_GENAI_LIVE_MODEL`. If you wish to use a specific "live" model (e.g., `models/gemini-2.0-flash-live-001`) or another compatible model, set the appropriate environment variable:
        ```bash
        # Example for a live model
        export GOOGLE_GENAI_LIVE_MODEL="models/gemini-2.0-flash-live-001"
        # Or for a general model override
        export GOOGLE_GENAI_MODEL="your-custom-model-name"
        ```

## Running the Application

1.  **Start the WebSocket Server:**
    *   Open your terminal/command prompt.
    *   Navigate to the project directory (where `server.py` is located).
    *   Ensure your virtual environment is activated.
    *   Run the server script:
        ```bash
        python server.py
        ```
    *   You should see log output indicating the server is running, for example:
        `INFO:__main__:Starting WebSocket server on localhost:8765`
        `INFO:__main__:Using AI Model: models/gemini-1.5-flash-latest` (or your specified model)

2.  **Open the Web Interface:**
    *   Locate the `index.html` file in your project directory.
    *   Open this file directly in your modern web browser (e.g., by double-clicking it, or using your browser's "File > Open File..." menu).

## How to Use

1.  **Connection:** Once `index.html` is loaded in your browser, it will attempt to connect to the WebSocket server.
    *   The webpage should display "System: Connected to server." and "System: Connected to AI model."
    *   The browser's developer console (F12) should show "WebSocket connection established."
2.  **Speak:** Press and hold the "Press and Hold to Talk" button. Your browser may ask for microphone permission; please grant it.
3.  **Send Audio:** Release the button. Your recorded audio will be sent to the AI model for processing.
4.  **Interact:** The AI's response (text and any tool-related information) will be displayed in the conversation area and the tool display area on the webpage. Continue the conversation by repeating the press-to-talk process.

Refer to `TESTING_INSTRUCTIONS.MD` for more detailed testing steps and troubleshooting.
