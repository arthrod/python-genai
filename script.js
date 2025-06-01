document.addEventListener('DOMContentLoaded', () => {
    const conversationArea = document.getElementById('conversation_area');
    const pressToTalkButton = document.getElementById('press_to_talk_button');
    const toolDisplayArea = document.getElementById('tool_display_area');

    let socket;
    let mediaRecorder;
    let audioChunks = [];

    function connectWebSocket() {
        // Placeholder URL
        socket = new WebSocket('ws://localhost:8765');

        socket.onopen = () => {
            console.log('WebSocket connection established.');
            appendMessage('System', 'Connected to server.');
        };

        socket.onmessage = (event) => {
            console.log('Message from server: ', event.data);
            try {
                const message = JSON.parse(event.data);
                handleServerMessage(message);
            } catch (error) {
                console.error('Error parsing server message:', error);
                appendMessage('System', 'Error processing server message.');
            }
        };

        socket.onerror = (error) => {
            console.error('WebSocket error: ', error);
            appendMessage('System', 'WebSocket connection error.');
        };

        socket.onclose = () => {
            console.log('WebSocket connection closed.');
            appendMessage('System', 'Disconnected from server.');
        };
    }

    function appendMessage(sender, text) {
        const messageElement = document.createElement('div');
        messageElement.classList.add('message');
        if (sender === 'User') {
            messageElement.classList.add('user-message');
        } else if (sender === 'Model') {
            messageElement.classList.add('model-message');
        }
        messageElement.textContent = `${sender}: ${text}`;
        conversationArea.appendChild(messageElement);
        conversationArea.scrollTop = conversationArea.scrollHeight; // Scroll to bottom
    }

    function handleServerMessage(message) {
        if (message.type === 'text') {
            appendMessage('Model', message.data);
        } else if (message.type === 'tool_update') {
            // Example: message.tool_id = 'weather_widget', message.data = { temperature: '25C', condition: 'Sunny' }
            let toolElement = document.getElementById(message.tool_id);
            if (!toolElement) {
                toolElement = document.createElement('div');
                toolElement.id = message.tool_id;
                toolElement.classList.add('tool-widget'); // For styling
                const titleElement = document.createElement('h4');
                titleElement.textContent = message.tool_id.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase()); // Format title
                toolElement.appendChild(titleElement);
                toolDisplayArea.appendChild(toolElement);
            }

            let dataContainer = toolElement.querySelector('.data-container');
            if (!dataContainer) {
                dataContainer = document.createElement('div');
                dataContainer.classList.add('data-container');
                toolElement.appendChild(dataContainer);
            }
            dataContainer.innerHTML = ''; // Clear previous data

            for (const key in message.data) {
                const item = document.createElement('p');
                item.textContent = `${key.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase())}: ${message.data[key]}`; // Format key
                dataContainer.appendChild(item);
            }
            appendMessage('System', `Tool updated: ${message.tool_id}`);
        } else if (message.type === 'model_turn_start') {
            appendMessage('System', 'Model is thinking...');
            // Could add visual indicator for model thinking
        } else if (message.type === 'model_turn_end') {
            // Could remove visual indicator for model thinking
            appendMessage('System', 'Model processing complete.');
        }
    }

    pressToTalkButton.addEventListener('mousedown', async () => {
        if (!mediaRecorder || mediaRecorder.state === 'inactive') {
            try {
                const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
                mediaRecorder = new MediaRecorder(stream, { mimeType: 'audio/webm' }); // Specify MIME type for broader compatibility
                audioChunks = [];

                mediaRecorder.ondataavailable = (event) => {
                    audioChunks.push(event.data);
                };

                mediaRecorder.onstop = () => {
                    const audioBlob = new Blob(audioChunks, { type: mediaRecorder.mimeType });
                    // Convert Blob to Base64 to send as JSON
                    const reader = new FileReader();
                    reader.onloadend = () => {
                        const base64Audio = reader.result.split(',')[1];
                        if (socket && socket.readyState === WebSocket.OPEN) {
                            socket.send(JSON.stringify({ type: 'audio', data: base64Audio, mime_type: audioBlob.type }));
                            appendMessage('User', '[Audio Sent]');
                        } else {
                            appendMessage('System', 'WebSocket not connected. Cannot send audio.');
                        }
                    };
                    reader.readAsDataURL(audioBlob);

                    // Stop all tracks in the stream to release the microphone
                    stream.getTracks().forEach(track => track.stop());
                };

                mediaRecorder.start();
                pressToTalkButton.textContent = 'Recording...';
                pressToTalkButton.style.backgroundColor = '#ff8888'; // Example style change
            } catch (error) {
                console.error('Error accessing microphone:', error);
                appendMessage('System', `Error accessing microphone: ${error.message}. Please grant permission.`);
            }
        }
    });

    pressToTalkButton.addEventListener('mouseup', () => {
        if (mediaRecorder && mediaRecorder.state === 'recording') {
            mediaRecorder.stop();
            pressToTalkButton.textContent = 'Press and Hold to Talk';
            pressToTalkButton.style.backgroundColor = ''; // Revert style
        }
    });

    // Initialize WebSocket connection when the page loads
    connectWebSocket();
});
