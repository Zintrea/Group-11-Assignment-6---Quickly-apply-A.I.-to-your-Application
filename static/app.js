const form = document.querySelector("#classification-form");
const fileInput = document.querySelector("#image-input");
const dropZone = document.querySelector("#drop-zone");
const preview = document.querySelector("#image-preview");
const previewImage = document.querySelector("#preview-image");
const previewName = document.querySelector("#preview-name");
const removeImageButton = document.querySelector("#remove-image");
const submitButton = document.querySelector("#submit-button");
const maxResults = document.querySelector("#max-results");
const formMessage = document.querySelector("#form-message");
const emptyState = document.querySelector("#empty-state");
const results = document.querySelector("#results");
const resultFilename = document.querySelector("#result-filename");
const predictionList = document.querySelector("#prediction-list");
const healthStatus = document.querySelector("#health-status");

const allowedExtensions = /\.(jpe?g|png)$/i;
const maxUploadBytes = Number(form.dataset.maxUploadBytes);
let selectedFile = null;
let previewUrl = null;

function setMessage(message = "", type = "") {
  formMessage.textContent = message;
  formMessage.className = `form-message ${type}`.trim();
}

function clearPreviewUrl() {
  if (previewUrl) {
    URL.revokeObjectURL(previewUrl);
    previewUrl = null;
  }
}

function clearResults() {
  predictionList.replaceChildren();
  resultFilename.textContent = "";
  results.hidden = true;
  emptyState.hidden = false;
}

function resetSelection() {
  selectedFile = null;
  fileInput.value = "";
  clearPreviewUrl();
  preview.hidden = true;
  dropZone.hidden = false;
  clearResults();
  setMessage();
}

function selectFile(file) {
  if (!file) {
    return;
  }
  if (!allowedExtensions.test(file.name)) {
    setMessage("กรุณาเลือกไฟล์ JPG, JPEG หรือ PNG", "error");
    return;
  }
  if (file.size > maxUploadBytes) {
    setMessage("ไฟล์มีขนาดใหญ่เกินกว่าที่ระบบรองรับ", "error");
    return;
  }

  selectedFile = file;
  clearPreviewUrl();
  previewUrl = URL.createObjectURL(file);
  previewImage.src = previewUrl;
  previewName.textContent = file.name;
  dropZone.hidden = true;
  preview.hidden = false;
  clearResults();
  setMessage("พร้อมวิเคราะห์", "success");
}

function renderPredictions(payload) {
  predictionList.replaceChildren();
  resultFilename.textContent = payload.filename;

  payload.predictions.forEach((prediction, index) => {
    const item = document.createElement("li");
    const confidence = Math.max(0, Math.min(100, prediction.score * 100));

    const heading = document.createElement("div");
    heading.className = "prediction-heading";

    const rankAndLabel = document.createElement("div");
    const rank = document.createElement("span");
    rank.className = "rank";
    rank.textContent = String(index + 1).padStart(2, "0");
    const label = document.createElement("strong");
    label.textContent = prediction.label;
    rankAndLabel.append(rank, label);

    const score = document.createElement("span");
    score.className = "score";
    score.textContent = `${confidence.toFixed(2)}%`;
    heading.append(rankAndLabel, score);

    const meter = document.createElement("div");
    meter.className = "confidence-meter";
    meter.setAttribute("aria-label", `คะแนนความมั่นใจ ${confidence.toFixed(2)} เปอร์เซ็นต์`);
    const fill = document.createElement("span");
    fill.style.width = `${confidence}%`;
    meter.append(fill);

    item.append(heading, meter);
    predictionList.append(item);
  });

  emptyState.hidden = true;
  results.hidden = false;
}

dropZone.addEventListener("click", () => fileInput.click());
dropZone.addEventListener("keydown", (event) => {
  if (event.key === "Enter" || event.key === " ") {
    event.preventDefault();
    fileInput.click();
  }
});

["dragenter", "dragover"].forEach((eventName) => {
  dropZone.addEventListener(eventName, (event) => {
    event.preventDefault();
    dropZone.classList.add("is-dragging");
  });
});

["dragleave", "drop"].forEach((eventName) => {
  dropZone.addEventListener(eventName, (event) => {
    event.preventDefault();
    dropZone.classList.remove("is-dragging");
  });
});

dropZone.addEventListener("drop", (event) => {
  selectFile(event.dataTransfer.files[0]);
});
fileInput.addEventListener("change", () => selectFile(fileInput.files[0]));
removeImageButton.addEventListener("click", resetSelection);

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  if (!selectedFile) {
    setMessage("กรุณาเลือกรูปภาพก่อนวิเคราะห์", "error");
    return;
  }

  const body = new FormData();
  body.append("image", selectedFile);
  body.append("max_results", maxResults.value);

  submitButton.disabled = true;
  submitButton.classList.add("is-loading");
  setMessage("AI กำลังวิเคราะห์รูปภาพ…");

  try {
    const response = await fetch("/classify", { method: "POST", body });
    const payload = await response.json();
    if (!response.ok) {
      throw new Error(payload.error || "ไม่สามารถวิเคราะห์รูปภาพได้");
    }
    renderPredictions(payload);
    setMessage("วิเคราะห์เสร็จแล้ว", "success");
  } catch (error) {
    setMessage(error.message || "เกิดข้อผิดพลาด กรุณาลองใหม่", "error");
  } finally {
    submitButton.disabled = false;
    submitButton.classList.remove("is-loading");
  }
});

async function updateHealth() {
  try {
    const response = await fetch("/health");
    const payload = await response.json();
    if (!response.ok || !payload.model_available) {
      throw new Error();
    }
    healthStatus.classList.add("is-online");
    healthStatus.querySelector("span:last-child").textContent = "โมเดลพร้อมใช้งาน";
  } catch (_error) {
    healthStatus.classList.add("is-offline");
    healthStatus.querySelector("span:last-child").textContent = "โมเดลไม่พร้อมใช้งาน";
  }
}

window.addEventListener("beforeunload", clearPreviewUrl);
updateHealth();
