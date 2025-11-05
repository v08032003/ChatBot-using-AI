// static/script.js

document.addEventListener("DOMContentLoaded", () => {
  const chatForm = document.querySelector(".chat-form");
  const chatBox = document.querySelector(".chat-box");
  const messageInput = chatForm ? chatForm.querySelector("input[name='message']") : null;

  if (chatForm) {
    chatForm.addEventListener("submit", () => {
      // Automatically scroll to bottom when user sends message
      setTimeout(() => {
        chatBox.scrollTop = chatBox.scrollHeight;
      }, 300);

      // Clear the input box after sending
      if (messageInput) messageInput.value = "";
    });
  }

  // Optional: show typing indicator (cosmetic only)
  const typingIndicator = document.createElement("div");
  typingIndicator.classList.add("typing-indicator");
  typingIndicator.textContent = "Chatbot is thinking...";
  typingIndicator.style.display = "none";
  chatBox.appendChild(typingIndicator);

  if (chatForm) {
    chatForm.addEventListener("submit", () => {
      typingIndicator.style.display = "block";
      setTimeout(() => {
        typingIndicator.style.display = "none";
      }, 2000); // Hide after 2 seconds
    });
  }
});
