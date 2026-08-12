document.addEventListener('DOMContentLoaded', () => {
    const chatMessages = document.getElementById('chat-messages');
    const messageInput = document.getElementById('message-input');
    const sendButton = document.getElementById('send-button');

    // Función para añadir mensajes al chat
    function addMessage(sender, message, isUser = false, page = null, relatedQuestions = []) {
        const messageContainer = document.createElement('div');
        messageContainer.classList.add('message-container');
        
        if (isUser) {
            messageContainer.classList.add('user-message-container');
        } else {
            messageContainer.classList.add('bot-message-container');
        }

        const messageBubble = document.createElement('div');
        messageBubble.classList.add('message');
        
        if (isUser) {
            messageBubble.classList.add('user-message');
        } else {
            messageBubble.classList.add('bot-message');
        }

        const senderSpan = document.createElement('span');
        senderSpan.classList.add('sender-name');
        senderSpan.textContent = isUser ? 'Tú:' : 'Chatbot:';

        const messageText = document.createElement('p');
        messageText.innerHTML = message;

        messageBubble.appendChild(senderSpan);
        messageBubble.appendChild(messageText);

        if (page && page !== "N/A" && page !== "Inicio") {
            const pageSpan = document.createElement('span');
            pageSpan.classList.add('page-info');
            pageSpan.textContent = `Página: ${page}`;
            messageBubble.appendChild(pageSpan);
        }

        messageContainer.appendChild(messageBubble);
        chatMessages.appendChild(messageContainer);

        // Añadir preguntas relacionadas
        if (!isUser && relatedQuestions && relatedQuestions.length > 0) {
            const relatedContainer = document.createElement('div');
            relatedContainer.classList.add('related-questions-container');
            
            const title = document.createElement('p');
            title.textContent = '¿Te interesa saber sobre...?';
            relatedContainer.appendChild(title);
            
            relatedQuestions.forEach(question => {
                const button = document.createElement('button');
                button.classList.add('related-question-btn');
                button.textContent = question;
                
                button.addEventListener('click', () => {
                    // Limpiar la pregunta de emojis
                    const cleanQuestion = question.replace(/[^\w\s¿?¡!]/gi, '').trim();
                    sendMessage(cleanQuestion);
                });
                
                relatedContainer.appendChild(button);
            });
            
            messageContainer.appendChild(relatedContainer);
        }

        chatMessages.scrollTop = chatMessages.scrollHeight;
    }

    // Función para enviar mensajes
    async function sendMessage(message = null) {
        const userMessage = message || messageInput.value.trim();
        
        if (!userMessage) return;
        
        if (!message) {
            messageInput.value = '';
        }

        addMessage('Tú', userMessage, true);

        // Mostrar indicador de carga
        const loadingContainer = document.createElement('div');
        loadingContainer.classList.add('typing-indicator');
        loadingContainer.innerHTML = `
            <span></span>
            <span></span>
            <span></span>
            <span>El chatbot está pensando...</span>
        `;
        chatMessages.appendChild(loadingContainer);
        chatMessages.scrollTop = chatMessages.scrollHeight;

        try {
            const response = await fetch('/ask', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({ question: userMessage }),
            });

            const data = await response.json();
            loadingContainer.remove();

            if (response.ok) {
                addMessage('Chatbot', data.answer, false, data.page, data.related_questions);
            } else {
                addMessage('Chatbot', `Error: ${data.error || 'Algo salió mal.'}`, false);
            }
        } catch (error) {
            console.error('Error:', error);
            loadingContainer.remove();
            addMessage('Chatbot', 'Error de conexión. Intenta nuevamente.', false);
        }
    }

    // Event listeners
    sendButton.addEventListener('click', sendMessage);
    messageInput.addEventListener('keypress', (e) => {
        if (e.key === 'Enter') {
            sendMessage();
        }
    });

    // Cargar mensaje de bienvenida
    async function loadWelcomeMessage() {
        try {
            const response = await fetch('/welcome_message');
            const data = await response.json();
            
            if (response.ok) {
                addMessage('Chatbot', data.answer, false, data.page, data.related_questions);
            }
        } catch (error) {
            console.error('Error al cargar mensaje de bienvenida:', error);
            addMessage('Chatbot', '¡Hola! Soy tu asistente de redes. ¿En qué puedo ayudarte?', false);
        }
    }

    loadWelcomeMessage();
});