(function () {
  "use strict";

  const MAX_HISTORY = 20;
  const DB_NAME = "assignment6-university-lab";
  const DB_VERSION = 1;
  const STORE_NAME = "analyses";
  const STORAGE_PREFIX = "assignment6.lab.";
  const panelMeta = {
    realtime: ["กล้อง Realtime", "ดูผลจำแนกจาก webcam ของเครื่องที่รัน Flask แบบต่อเนื่อง"],
    image: ["Image Classification", "อัปโหลดภาพ ดู preview และเรียงผลตามคะแนนความมั่นใจ"],
    embedding: ["Embedding Vector", "แปลงข้อความเป็นเวกเตอร์ตัวเลขด้วย Universal Sentence Encoder"],
    compare: ["เปรียบเทียบคำหรือประโยค", "วัด cosine similarity ของข้อความสองชุด"],
    sentiment: ["แนวโน้มอารมณ์", "ประเมิน similarity กับ positive และ negative anchors"],
    history: ["ประวัติการใช้งาน", "เรียกดูผลการวิเคราะห์ที่เก็บไว้ใน browser เครื่องนี้"],
    system: ["สถานะระบบและโมเดล", "ตรวจสอบ Flask, โมเดลภาพ, โมเดลข้อความ และ webcam"]
  };

  const $ = (selector, root) => (root || document).querySelector(selector);
  const $$ = (selector, root) => Array.from((root || document).querySelectorAll(selector));
  let selectedFile = null;
  let previewUrl = null;
  let previewDataUrl = null;
  let dbPromise = null;

  function storageGet(key, fallback) {
    try {
      const value = window.localStorage.getItem(STORAGE_PREFIX + key);
      return value === null ? fallback : value;
    } catch (_error) {
      return fallback;
    }
  }

  function storageSet(key, value) {
    try {
      window.localStorage.setItem(STORAGE_PREFIX + key, String(value));
    } catch (_error) {
      // Private browsing or a disabled storage area should not break analysis.
    }
  }

  function setMessage(element, message, type) {
    if (!element) return;
    element.textContent = message || "";
    element.className = "form-message" + (type ? " " + type : "");
  }

  function setBusy(button, busy, busyText) {
    if (!button) return;
    if (busy) {
      button.dataset.originalText = button.textContent;
      button.textContent = busyText || "กำลังประมวลผล…";
      button.disabled = true;
    } else {
      button.textContent = button.dataset.originalText || button.textContent;
      button.disabled = false;
    }
  }

  async function requestJson(url, options) {
    const response = await fetch(url, options);
    let payload = {};
    try {
      payload = await response.json();
    } catch (_error) {
      payload = {};
    }
    if (!response.ok) {
      throw new Error(payload.error || "ระบบไม่สามารถประมวลผลคำขอได้");
    }
    return payload;
  }

  function openHistoryDb() {
    if (dbPromise) return dbPromise;
    if (!window.indexedDB) {
      return Promise.reject(new Error("browser นี้ไม่รองรับ IndexedDB"));
    }
    dbPromise = new Promise(function (resolve, reject) {
      const request = window.indexedDB.open(DB_NAME, DB_VERSION);
      request.onupgradeneeded = function () {
        const database = request.result;
        const store = database.objectStoreNames.contains(STORE_NAME)
          ? request.transaction.objectStore(STORE_NAME)
          : database.createObjectStore(STORE_NAME, { keyPath: "id" });
        if (!store.indexNames.contains("timestamp")) {
          store.createIndex("timestamp", "timestamp");
        }
      };
      request.onsuccess = function () { resolve(request.result); };
      request.onerror = function () { reject(request.error || new Error("เปิด IndexedDB ไม่สำเร็จ")); };
    });
    return dbPromise;
  }

  async function saveHistory(record) {
    const database = await openHistoryDb();
    await new Promise(function (resolve, reject) {
      const transaction = database.transaction(STORE_NAME, "readwrite");
      transaction.objectStore(STORE_NAME).put(record);
      transaction.oncomplete = resolve;
      transaction.onerror = function () { reject(transaction.error || new Error("บันทึกประวัติไม่สำเร็จ")); };
    });
    const records = await readHistory();
    if (records.length <= MAX_HISTORY) return;
    await new Promise(function (resolve, reject) {
      const transaction = database.transaction(STORE_NAME, "readwrite");
      const store = transaction.objectStore(STORE_NAME);
      records.slice(MAX_HISTORY).forEach(function (item) { store.delete(item.id); });
      transaction.oncomplete = resolve;
      transaction.onerror = function () { reject(transaction.error || new Error("ลบประวัติเก่าไม่สำเร็จ")); };
    });
  }

  async function readHistory() {
    const database = await openHistoryDb();
    return new Promise(function (resolve, reject) {
      const request = database.transaction(STORE_NAME, "readonly").objectStore(STORE_NAME).getAll();
      request.onsuccess = function () {
        resolve(request.result.sort(function (a, b) { return b.timestamp - a.timestamp; }));
      };
      request.onerror = function () { reject(request.error || new Error("อ่านประวัติไม่สำเร็จ")); };
    });
  }

  async function clearHistory() {
    if (!window.indexedDB) return;
    if (!window.confirm("ล้างประวัติการใช้งานทั้งหมดหรือไม่?")) return;
    if (dbPromise) {
      const database = await dbPromise;
      database.close();
    }
    dbPromise = null;
    await new Promise(function (resolve, reject) {
      const request = window.indexedDB.deleteDatabase(DB_NAME);
      request.onsuccess = resolve;
      request.onerror = function () { reject(request.error || new Error("ล้างประวัติไม่สำเร็จ")); };
      request.onblocked = resolve;
    });
    await renderHistory();
  }

  function formatTime(timestamp) {
    return new Intl.DateTimeFormat("th-TH", { dateStyle: "short", timeStyle: "short" }).format(new Date(timestamp));
  }

  function historyTitle(item) {
    if (item.type === "image") return "Image classification";
    if (item.type === "embedding") return "Embedding vector";
    if (item.type === "compare") return "Compare text";
    return "Sentiment tendency";
  }

  function historySummary(item) {
    if (item.type === "image") return (item.filename || "ภาพที่วิเคราะห์") + " · " + ((item.predictions || []).length || 0) + " predictions";
    if (item.type === "embedding") return (item.dimension || 0) + " dimensions · checksum " + Number(item.sum || 0).toFixed(4);
    if (item.type === "compare") return "similarity " + Number(item.percent || 0).toFixed(2) + "%";
    return (item.label || "unknown") + " · positive " + Number(item.positive || 0).toFixed(2);
  }

  async function renderHistory() {
    const list = $("#history-list");
    const empty = $("#history-empty");
    if (!list || !empty) return;
    let records = [];
    try {
      records = await readHistory();
    } catch (error) {
      empty.hidden = false;
      empty.querySelector("p").textContent = error.message;
    }
    $("#history-counter").textContent = "ประวัติ " + records.length + "/" + MAX_HISTORY;
    list.replaceChildren();
    if (!records.length) {
      empty.hidden = false;
      list.hidden = true;
      return;
    }
    empty.hidden = true;
    list.hidden = false;
    records.forEach(function (item) {
      const button = document.createElement("button");
      button.type = "button";
      button.className = "history-item";
      const image = document.createElement("img");
      image.alt = item.filename || "รายการวิเคราะห์";
      if (item.imageDataUrl) image.src = item.imageDataUrl;
      else image.alt = "รายการวิเคราะห์ข้อความ";
      const detail = document.createElement("span");
      const title = document.createElement("h3");
      title.textContent = historyTitle(item);
      const summary = document.createElement("p");
      summary.textContent = historySummary(item);
      detail.append(title, summary);
      const time = document.createElement("time");
      time.dateTime = new Date(item.timestamp).toISOString();
      time.textContent = formatTime(item.timestamp);
      button.append(image, detail, time);
      button.addEventListener("click", function () { restoreHistory(item); });
      list.append(button);
    });
  }

  function restoreHistory(item) {
    if (item.type === "image") {
      setPanel("image");
      if (item.imageDataUrl) $("#analysis-image").src = item.imageDataUrl;
      $("#analysis-image").alt = item.filename || "ภาพจากประวัติ";
      $("#result-filename").textContent = item.filename || "ภาพจากประวัติ";
      renderPredictions(item);
      return;
    }
    if (item.type === "embedding") {
      setPanel("embedding");
      $("#embedding-text").value = item.text || "";
      showEmbedding(item);
      return;
    }
    if (item.type === "compare") {
      setPanel("compare");
      $("#first-text").value = item.firstText || "";
      $("#second-text").value = item.secondText || "";
      showComparison(item);
      return;
    }
    setPanel("sentiment");
    $("#sentiment-text").value = item.text || "";
    showSentiment(item);
  }

  function setPanel(panel, persist) {
    if (!panelMeta[panel]) panel = "realtime";
    if (persist !== false) storageSet("active-panel", panel);
    $$('[data-panel-view]').forEach(function (view) { view.hidden = view.dataset.panelView !== panel; });
    $$('.nav-item[data-panel]').forEach(function (button) {
      const active = button.dataset.panel === panel;
      button.classList.toggle("is-active", active);
      if (active) button.setAttribute("aria-current", "page");
      else button.removeAttribute("aria-current");
    });
    const meta = panelMeta[panel];
    $("#panel-title").textContent = meta[0];
    $("#panel-description").textContent = meta[1];
    if (panel === "history") renderHistory();
  }

  function renderPredictions(payload) {
    const list = $("#prediction-list");
    if (!list) return;
    list.replaceChildren();
    (payload.predictions || []).forEach(function (prediction, index) {
      const score = Math.max(0, Math.min(100, Number(prediction.score || 0) * 100));
      const item = document.createElement("li");
      const heading = document.createElement("div");
      heading.className = "prediction-heading";
      const labelGroup = document.createElement("span");
      const rank = document.createElement("b");
      rank.textContent = String(index + 1).padStart(2, "0");
      const label = document.createElement("strong");
      label.textContent = prediction.label || "Unknown";
      labelGroup.append(rank, label);
      const value = document.createElement("em");
      value.textContent = score.toFixed(2) + "%";
      heading.append(labelGroup, value);
      const meter = document.createElement("div");
      meter.className = "confidence-meter";
      const fill = document.createElement("span");
      fill.style.width = score + "%";
      meter.append(fill);
      item.append(heading, meter);
      list.append(item);
    });
    $("#empty-state").hidden = true;
    $("#results").hidden = false;
  }

  function showEmbedding(payload) {
    $("#embedding-empty").hidden = true;
    $("#embedding-output").hidden = false;
    $("#embedding-dimension").textContent = String(payload.dimension || (payload.vector || []).length);
    $("#embedding-sum").textContent = Number(payload.sum || 0).toFixed(6);
    $("#embedding-vector").textContent = JSON.stringify(payload.vector || [], null, 2);
  }

  function showComparison(payload) {
    $("#compare-empty").hidden = true;
    $("#compare-output").hidden = false;
    const percent = Math.max(0, Math.min(100, Number(payload.percent || 0)));
    $("#similarity-percent").textContent = percent.toFixed(2) + "%";
    $("#similarity-meter").style.width = percent + "%";
  }

  function showSentiment(payload) {
    $("#sentiment-empty").hidden = true;
    $("#sentiment-output").hidden = false;
    const positive = Math.max(0, Number(payload.positive || 0));
    const negative = Math.max(0, Number(payload.negative || 0));
    const label = payload.label === "positive" ? "แนวโน้มเชิงบวก (Positive)" : "แนวโน้มเชิงลบ (Negative)";
    $("#sentiment-label").textContent = label;
    $("#sentiment-label").className = "sentiment-label " + (payload.label || "");
    $("#positive-score").textContent = (positive * 100).toFixed(2) + "%";
    $("#negative-score").textContent = (negative * 100).toFixed(2) + "%";
    $("#positive-meter").style.width = Math.min(100, positive * 100) + "%";
    $("#negative-meter").style.width = Math.min(100, negative * 100) + "%";
  }

  function fileToPreviewDataUrl(file) {
    return new Promise(function (resolve, reject) {
      const url = URL.createObjectURL(file);
      const image = new Image();
      image.onload = function () {
        const scale = Math.min(1, 1280 / Math.max(image.naturalWidth, image.naturalHeight));
        const canvas = document.createElement("canvas");
        canvas.width = Math.max(1, Math.round(image.naturalWidth * scale));
        canvas.height = Math.max(1, Math.round(image.naturalHeight * scale));
        canvas.getContext("2d").drawImage(image, 0, 0, canvas.width, canvas.height);
        canvas.toBlob(function (blob) {
          URL.revokeObjectURL(url);
          if (!blob) { reject(new Error("สร้าง preview ไม่สำเร็จ")); return; }
          const reader = new FileReader();
          reader.onload = function () { resolve(reader.result); };
          reader.onerror = function () { reject(reader.error || new Error("อ่าน preview ไม่สำเร็จ")); };
          reader.readAsDataURL(blob);
        }, "image/jpeg", .82);
      };
      image.onerror = function () { URL.revokeObjectURL(url); reject(new Error("ไฟล์ภาพอ่านไม่ได้")); };
      image.src = url;
    });
  }

  function resetImageSelection() {
    selectedFile = null;
    previewDataUrl = null;
    const input = $("#image-input");
    if (input) input.value = "";
    if (previewUrl) URL.revokeObjectURL(previewUrl);
    previewUrl = null;
    $("#image-preview").hidden = true;
    $("#drop-zone").hidden = false;
    $("#form-message").textContent = "";
  }

  function selectFile(file) {
    if (!file) return;
    const maxBytes = Number($("#classification-form").dataset.maxUploadBytes || 0);
    if (!/\.(jpe?g|png)$/i.test(file.name)) { setMessage($("#form-message"), "กรุณาเลือกไฟล์ JPG, JPEG หรือ PNG", "error"); return; }
    if (maxBytes && file.size > maxBytes) { setMessage($("#form-message"), "ไฟล์มีขนาดใหญ่เกินกว่าที่ระบบรองรับ", "error"); return; }
    selectedFile = file;
    if (previewUrl) URL.revokeObjectURL(previewUrl);
    previewUrl = URL.createObjectURL(file);
    $("#preview-image").src = previewUrl;
    $("#preview-name").textContent = file.name;
    $("#image-preview").hidden = false;
    $("#drop-zone").hidden = true;
    $("#empty-state").hidden = false;
    $("#results").hidden = true;
    setMessage($("#form-message"), "พร้อมวิเคราะห์", "success");
  }

  async function handleClassification(event) {
    event.preventDefault();
    if (!selectedFile) { setMessage($("#form-message"), "กรุณาเลือกรูปภาพก่อนวิเคราะห์", "error"); return; }
    const button = $("#submit-button");
    setBusy(button, true, "กำลังวิเคราะห์…");
    setMessage($("#form-message"), "กำลังส่งภาพให้ Flask วิเคราะห์…");
    try {
      const body = new FormData();
      body.append("image", selectedFile);
      body.append("max_results", $("#max-results").value);
      const payload = await requestJson("/classify", { method: "POST", body: body });
      $("#analysis-image").src = previewUrl;
      $("#analysis-image").alt = payload.filename || "ภาพที่วิเคราะห์";
      $("#result-filename").textContent = payload.filename || "ภาพที่วิเคราะห์";
      renderPredictions(payload);
      setPanel("image");
      setMessage($("#form-message"), "วิเคราะห์เสร็จแล้ว", "success");
      try { previewDataUrl = await fileToPreviewDataUrl(selectedFile); } catch (_error) { previewDataUrl = null; }
      await saveHistory({ id: "image-" + Date.now(), type: "image", timestamp: Date.now(), filename: payload.filename, imageDataUrl: previewDataUrl, predictions: payload.predictions || [] });
      await renderHistory();
    } catch (error) {
      setMessage($("#form-message"), error.message, "error");
    } finally {
      setBusy(button, false);
    }
  }

  async function handleEmbedding(event) {
    event.preventDefault();
    const form = event.currentTarget;
    const message = $("#embedding-message");
    const button = form.querySelector("button[type=submit]");
    setBusy(button, true, "กำลังสร้าง…");
    try {
      const payload = await requestJson(form.action, { method: "POST", body: new FormData(form) });
      showEmbedding(payload);
      setMessage(message, "สร้างเวกเตอร์เสร็จแล้ว", "success");
      await saveHistory({ id: "embedding-" + Date.now(), type: "embedding", timestamp: Date.now(), text: payload.text, dimension: payload.dimension, sum: payload.sum, vector: payload.vector });
      await renderHistory();
    } catch (error) { setMessage(message, error.message, "error"); }
    finally { setBusy(button, false); }
  }

  async function handleCompare(event) {
    event.preventDefault();
    const form = event.currentTarget;
    const message = $("#compare-message");
    const button = form.querySelector("button[type=submit]");
    setBusy(button, true, "กำลังเปรียบเทียบ…");
    try {
      const payload = await requestJson("/api/compare", { method: "POST", body: new FormData(form) });
      showComparison(payload);
      setMessage(message, "คำนวณเสร็จแล้ว", "success");
      await saveHistory({ id: "compare-" + Date.now(), type: "compare", timestamp: Date.now(), firstText: payload.first_text, secondText: payload.second_text, similarity: payload.similarity, percent: payload.percent });
      await renderHistory();
    } catch (error) { setMessage(message, error.message, "error"); }
    finally { setBusy(button, false); }
  }

  async function handleSentiment(event) {
    event.preventDefault();
    const form = event.currentTarget;
    const message = $("#sentiment-message");
    const button = form.querySelector("button[type=submit]");
    setBusy(button, true, "กำลังวิเคราะห์…");
    try {
      const payload = await requestJson("/api/sentiment", { method: "POST", body: new FormData(form) });
      showSentiment(payload);
      setMessage(message, "วิเคราะห์เสร็จแล้ว", "success");
      await saveHistory({ id: "sentiment-" + Date.now(), type: "sentiment", timestamp: Date.now(), text: payload.text, label: payload.label, positive: payload.positive, negative: payload.negative });
      await renderHistory();
    } catch (error) { setMessage(message, error.message, "error"); }
    finally { setBusy(button, false); }
  }

  function updateComponent(key, value) {
    const element = $("[data-component-status='" + key + "']");
    if (!element) return;
    const ok = value === "ok" || value === "active";
    element.classList.toggle("is-online", ok);
    element.classList.toggle("is-offline", value === "unavailable" || value === "error");
    const label = element.querySelector("strong");
    if (label) label.textContent = ok ? "พร้อม" : (value === "idle" ? "รอใช้งาน" : "ไม่พร้อม");
  }

  async function refreshHealth() {
    const global = $("#global-health");
    try {
      const payload = await requestJson("/health");
      const components = payload.components || {};
      global.classList.add("is-online");
      global.classList.remove("is-offline");
      $("[data-health-label]").textContent = "ระบบพร้อมใช้งาน";
      Object.keys(components).forEach(function (key) { updateComponent(key, components[key]); });
      if (payload.camera) updateComponent("camera", payload.camera);
      $("#health-json").textContent = JSON.stringify(payload, null, 2);
      renderSystemTable(payload);
    } catch (error) {
      global.classList.add("is-offline");
      global.classList.remove("is-online");
      $("[data-health-label]").textContent = "ตรวจสอบระบบไม่สำเร็จ";
      ["flask", "image_model", "text_model"].forEach(function (key) { updateComponent(key, "unavailable"); });
      $("#health-json").textContent = error.message;
    }
  }

  function renderSystemTable(payload) {
    const table = $("#system-table");
    if (!table) return;
    const components = payload.components || {};
    const names = { flask: "Flask server", image_model: "Image model", text_model: "Text model", camera: "Webcam" };
    table.replaceChildren();
    Object.keys(names).forEach(function (key) {
      const row = document.createElement("div");
      row.className = "system-row " + ((components[key] === "ok" || components[key] === "active") ? "is-ok" : (components[key] === "unavailable" ? "is-error" : ""));
      const name = document.createElement("span");
      name.textContent = names[key];
      const value = document.createElement("span");
      value.textContent = components[key] || payload[key] || "unknown";
      row.append(name, value);
      table.append(row);
    });
  }

  function bindPersistence() {
    const fields = [
      ["max-results", "max-results"], ["embedding-text", "embedding-text"],
      ["first-text", "first-text"], ["second-text", "second-text"], ["sentiment-text", "sentiment-text"]
    ];
    fields.forEach(function (pair) {
      const element = $("#" + pair[0]);
      if (!element) return;
      const saved = storageGet(pair[1], null);
      if (saved !== null) element.value = saved;
      element.addEventListener("input", function () { storageSet(pair[1], element.value); });
      element.addEventListener("change", function () { storageSet(pair[1], element.value); });
    });
  }

  function bindEvents() {
    $$('.nav-item[data-panel]').forEach(function (button) { button.addEventListener("click", function () { setPanel(button.dataset.panel); }); });
    const dropZone = $("#drop-zone");
    const input = $("#image-input");
    if (dropZone && input) {
      dropZone.addEventListener("click", function () { input.click(); });
      dropZone.addEventListener("keydown", function (event) { if (event.key === "Enter" || event.key === " ") { event.preventDefault(); input.click(); } });
      ["dragenter", "dragover"].forEach(function (name) { dropZone.addEventListener(name, function (event) { event.preventDefault(); dropZone.classList.add("is-dragging"); }); });
      ["dragleave", "drop"].forEach(function (name) { dropZone.addEventListener(name, function (event) { event.preventDefault(); dropZone.classList.remove("is-dragging"); }); });
      dropZone.addEventListener("drop", function (event) { selectFile(event.dataTransfer.files[0]); });
      input.addEventListener("change", function () { selectFile(input.files[0]); });
    }
    $("#remove-image").addEventListener("click", resetImageSelection);
    $("#classification-form").addEventListener("submit", handleClassification);
    $("#embedding-form").addEventListener("submit", handleEmbedding);
    $("#compare-form").addEventListener("submit", handleCompare);
    $("#sentiment-form").addEventListener("submit", handleSentiment);
    $("#clear-history").addEventListener("click", clearHistory);
    $("#clear-history-inline").addEventListener("click", clearHistory);
    $("#refresh-health").addEventListener("click", refreshHealth);
  }

  function initialize() {
    bindEvents();
    bindPersistence();
    const serverResult = $("#results") && !$("#results").hidden;
    setPanel(storageGet("active-panel", serverResult ? "image" : "realtime"), false);
    renderHistory();
    refreshHealth();
    window.setInterval(refreshHealth, 30000);
    window.addEventListener("beforeunload", function () { if (previewUrl) URL.revokeObjectURL(previewUrl); });
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", initialize);
  else initialize();
})();
