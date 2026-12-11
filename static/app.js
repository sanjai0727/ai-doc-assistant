const apiKeyInput = document.getElementById("apiKey");
const modelSelect = document.getElementById("model");
const promptInput = document.getElementById("prompt");
const generateBtn = document.getElementById("generateBtn");
const downloadBtn = document.getElementById("downloadBtn");
const previewEl = document.getElementById("preview");
const statusEl = document.getElementById("statusMsg");

const STORAGE_KEY = "groq_api_key";
let currentMarkdown = "";

// Restore saved Groq API key from localStorage
const savedKey = localStorage.getItem(STORAGE_KEY);
if (savedKey) {
  apiKeyInput.value = savedKey;
}

apiKeyInput.addEventListener("input", () => {
  localStorage.setItem(STORAGE_KEY, apiKeyInput.value.trim());
});

function setStatus(message, type = "") {
  statusEl.textContent = message;
  statusEl.className = type ? `status-msg ${type}` : "status-msg";
}

async function generateDocument() {
  const prompt = promptInput.value.trim();
  const apiKey = apiKeyInput.value.trim();
  const model = modelSelect.value;

  if (!prompt) {
    setStatus("Please enter a prompt first.", "error");
    return;
  }

  generateBtn.disabled = true;
  downloadBtn.disabled = true;
  setStatus("Generating document...");

  try {
    const response = await fetch("/generate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ prompt, api_key: apiKey, model }),
    });

    const data = await response.json();
    if (!response.ok) {
      throw new Error(data.error || `Request failed (${response.status})`);
    }

    currentMarkdown = data.markdown || "";
    previewEl.classList.remove("empty");
    previewEl.innerHTML = data.html || "";
    downloadBtn.disabled = !currentMarkdown;
    setStatus("Document generated successfully.", "success");
  } catch (err) {
    setStatus(err.message, "error");
  } finally {
    generateBtn.disabled = false;
  }
}

async function downloadDocx() {
  if (!currentMarkdown) return;

  downloadBtn.disabled = true;
  setStatus("Preparing .docx download...");

  try {
    const response = await fetch("/download", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ markdown: currentMarkdown }),
    });

    if (!response.ok) {
      const errData = await response.json().catch(() => ({}));
      throw new Error(errData.error || "Failed to generate .docx file.");
    }

    const blob = await response.blob();
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = "ai-document.docx";
    document.body.appendChild(link);
    link.click();
    link.remove();
    URL.revokeObjectURL(url);
    setStatus("Downloaded ai-document.docx.", "success");
  } catch (err) {
    setStatus(err.message, "error");
  } finally {
    downloadBtn.disabled = false;
  }
}

generateBtn.addEventListener("click", generateDocument);
downloadBtn.addEventListener("click", downloadDocx);

promptInput.addEventListener("keydown", (event) => {
  if (event.ctrlKey && event.key === "Enter") {
    event.preventDefault();
    generateDocument();
  }
});
