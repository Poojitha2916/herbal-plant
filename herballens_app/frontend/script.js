let currentPrediction = null;
let droppedFile = null;

// Global error handler to help diagnose "empty page" issues
window.onerror = function(message, source, lineno, colno, error) {
  console.error("GLOBAL ERROR:", message, "at", source, ":", lineno);
  // If the page is empty, showing an alert might help
  if (document.body.innerHTML.trim() === "" || document.querySelector('.app').children.length === 0) {
    alert("A critical error occurred: " + message);
  }
  return false;
};

const API_BASE = `http://${window.location.hostname || 'localhost'}:5000`;
console.log("DEBUG: API_BASE is", API_BASE);
let currentLanguage = 'en'; // Default language
let recognition = null;
let isRecording = false;

// --- DRAG AND DROP HANDLERS ---
function initDragAndDrop() {
  const dropBox = document.getElementById("dropBox");
  const fileInput = document.getElementById("imageInput");

  if (!dropBox || !fileInput) return;

  ["dragenter", "dragover", "dragleave", "drop"].forEach(eventName => {
    dropBox.addEventListener(eventName, preventDefaults, false);
  });

  function preventDefaults(e) {
    e.preventDefault();
    e.stopPropagation();
  }

  ["dragenter", "dragover"].forEach(eventName => {
    dropBox.addEventListener(eventName, () => {
      dropBox.classList.add("highlight");
    }, false);
  });

  ["dragleave", "drop"].forEach(eventName => {
    dropBox.addEventListener(eventName, () => {
      dropBox.classList.remove("highlight");
    }, false);
  });

  dropBox.addEventListener("drop", (e) => {
    const dt = e.dataTransfer;
    const files = dt.files;

    if (files.length > 0) {
      droppedFile = files[0];
      // Use DataTransfer to set files if supported
      try {
        fileInput.files = files;
      } catch (err) {
        console.warn("Could not set fileInput.files directly:", err);
      }
      // Trigger the preview function manually
      previewImage({ target: { files: files } });
    }
  }, false);
}

// Call initialization when script loads
document.addEventListener("DOMContentLoaded", () => {
  initDragAndDrop();
  setLanguage('en'); // Ensure initial name and UI are set
});

function previewImage(event) {
  const file = event.target.files[0];
  if (file) {
    droppedFile = file; // Sync with droppedFile
    console.log("Previewing file:", file.name, file.size, file.type);
    const reader = new FileReader();
    reader.onload = function(e) {
      document.getElementById("previewImg").src = e.target.result;
      document.getElementById("imagePreview").style.display = "block";
      document.getElementById("uploadPrompt").style.display = "none";
    };
    reader.readAsDataURL(file);
  }
}

// --- CAMERA SCANNING FUNCTIONALITY ---
let videoStream = null;

function switchMode(mode) {
  const uploadMode = document.getElementById("uploadMode");
  const scanMode = document.getElementById("scanMode");
  const btnUpload = document.getElementById("modeUpload");
  const btnScan = document.getElementById("modeScan");

  if (mode === 'upload') {
    uploadMode.classList.remove("hidden");
    scanMode.classList.add("hidden");
    btnUpload.classList.add("active");
    btnScan.classList.remove("active");
    stopCamera();
  } else {
    uploadMode.classList.add("hidden");
    scanMode.classList.remove("hidden");
    btnUpload.classList.remove("active");
    btnScan.classList.add("active");
  }
}

async function startCamera() {
  const video = document.getElementById("video");
  const startBtn = document.getElementById("startCamera");
  const captureBtn = document.getElementById("capturePhoto");
  const stopBtn = document.getElementById("stopCamera");
  const status = document.getElementById("cameraStatus");

  try {
    if (!window.isSecureContext) {
      showCameraError("Insecure Context detected. Chrome blocks camera on non-localhost HTTP sites. <br><br><b>Fix:</b> Use <code>http://localhost:5000</code> or follow the 'Unsafe Origins' guide.");
      return;
    }

    videoStream = await navigator.mediaDevices.getUserMedia({ 
      video: { facingMode: "environment" } 
    });
    video.srcObject = videoStream;
    
    startBtn.classList.add("hidden");
    captureBtn.classList.remove("hidden");
    stopBtn.classList.remove("hidden");
    status.textContent = "● Live";
    status.style.color = "#4caf50";
  } catch (err) {
    console.error("Error accessing camera:", err);
    showCameraError("Could not access camera. This usually happens because permissions are blocked or another app is using it.");
  }
}

function showCameraError(message) {
  const status = document.getElementById("cameraStatus");
  status.innerHTML = `<div class="camera-error-popup">
    <p>⚠️ ${message}</p>
    <button onclick="showPermissionGuide()" class="guide-btn">How to Fix This?</button>
  </div>`;
  status.style.color = "#ff5252";
}

function showPermissionGuide() {
  const currentOrigin = window.location.origin;
  const guideHtml = `
    <div id="permissionModal" class="modal">
      <div class="modal-content">
        <span class="close" onclick="closeModal()">&times;</span>
        <h2>🔓 Enable Camera for this IP</h2>
        <p>Chrome blocks camera access on <b>${currentOrigin}</b> because it is not an 'HTTPS' site.</p>
        
        <div class="guide-steps">
          <h3>Method 1: Use Localhost (Recommended)</h3>
          <p>If you are on the same computer as the server, use:</p>
          <code class="copy-code">http://localhost:5000</code>
          
          <h3>Method 2: Chrome Flags (For Mobile/Other PCs)</h3>
          <ol>
            <li>Open a new tab in Chrome and type: <br> <code>chrome://flags/#unsafely-treat-insecure-origin-as-secure</code></li>
            <li>Find <b>"Insecure origins treated as secure"</b>.</li>
            <li>Enter: <code>${currentOrigin}</code></li>
            <li>Change the dropdown from <b>Disabled</b> to <b>Enabled</b>.</li>
            <li>Click <b>Relaunch</b> at the bottom.</li>
          </ol>
        </div>
      </div>
    </div>
  `;
  document.body.insertAdjacentHTML('beforeend', guideHtml);
}

function closeModal() {
  const modal = document.getElementById("permissionModal");
  if (modal) modal.remove();
}

function stopCamera() {
  if (videoStream) {
    videoStream.getTracks().forEach(track => track.stop());
    videoStream = null;
  }
  
  const video = document.getElementById("video");
  video.srcObject = null;
  
  document.getElementById("startCamera").classList.remove("hidden");
  document.getElementById("capturePhoto").classList.add("hidden");
  document.getElementById("stopCamera").classList.add("hidden");
  document.getElementById("cameraStatus").textContent = "";
}

async function capturePhoto() {
  const video = document.getElementById("video");
  const canvas = document.getElementById("canvas");
  const context = canvas.getContext("2d");

  // Set canvas dimensions to match video
  canvas.width = video.videoWidth;
  canvas.height = video.videoHeight;

  // Draw current video frame to canvas
  context.drawImage(video, 0, 0, canvas.width, canvas.height);

  // Convert canvas to blob
  canvas.toBlob(async (blob) => {
    const file = new File([blob], "capture.jpg", { type: "image/jpeg" });
    
    // Create a preview URL for history
    const reader = new FileReader();
    reader.onload = async (e) => {
      const previewUrl = e.target.result;
      
      // Perform prediction
      await performPrediction(file, previewUrl);
    };
    reader.readAsDataURL(file);
  }, 'image/jpeg');
}

async function performPrediction(file, previewUrl) {
  console.log("DEBUG: Starting performPrediction for file:", file.name);
  const resultDiv = document.getElementById("result");
  if (!resultDiv) {
    console.error("DEBUG ERROR: result element not found in DOM!");
    alert("Critical UI Error: Result display area missing.");
    return;
  }
  
  resultDiv.classList.remove("hidden");
  resultDiv.innerHTML = `
    <div style="text-align: center; padding: 20px;">
      <div class="spinner"></div>
      <p>⏳ Analyzing plant image...</p>
    </div>
  `;

  const formData = new FormData();
  formData.append("image", file);

  try {
    console.log("DEBUG: Fetching from:", `${API_BASE}/predict`);
    
    // Compatibility for older browsers that don't support AbortSignal.timeout
    let signal = null;
    if (AbortSignal.timeout) {
      signal = AbortSignal.timeout(60000);
    }

    const res = await fetch(`${API_BASE}/predict`, {
      method: "POST",
      body: formData,
      signal: signal
    });

    console.log("DEBUG: Response received. Status:", res.status, res.statusText);
    if (!res.ok) {
      const errorText = await res.text();
      console.error("DEBUG ERROR: Server error response:", errorText);
      throw new Error(`Server error: ${res.status} ${res.statusText}`);
    }

    const data = await res.json();
    console.log("DEBUG: Prediction data received successfully:", data);
    
    if (!data) {
      console.error("DEBUG ERROR: Received null or undefined data from server");
      throw new Error("Empty response from server");
    }

    if (data.error) {
      console.error("DEBUG ERROR: Server returned logic error:", data.error);
      throw new Error(data.error);
    }

    currentPrediction = {
      ...data,
      image: previewUrl,
      timestamp: new Date().toLocaleString()
    };

    console.log("DEBUG: Calling renderResult(data)");
    renderResult(data);
    
    // If in scan mode, stop camera after successful prediction
    const scanMode = document.getElementById("scanMode");
    if (scanMode && !scanMode.classList.contains("hidden")) {
      stopCamera();
    }
  } catch (error) {
    console.error("DEBUG ERROR in performPrediction:", error);
    resultDiv.innerHTML = `
      <div style="color:red; padding: 20px; border: 1px solid red; border-radius: 8px;">
        <h3>Prediction Failed</h3>
        <p>${error.message}</p>
        <small>Please check if the backend server is running at ${API_BASE}</small>
      </div>
    `;
  }
}

async function predict() {
  const input = document.getElementById("imageInput");
  let file = input.files[0] || droppedFile;
  
  if (!file) {
    alert("Please upload an image");
    return;
  }
  
  const previewUrl = document.getElementById("previewImg").src;
  
  await performPrediction(file, previewUrl);
}

function renderResult(data) {
  console.log("DEBUG: renderResult called with data:", data);
  const resultDiv = document.getElementById("result");
  resultDiv.classList.remove("hidden");
  
  if (!data || data.error) {
    console.warn("DEBUG: renderResult received invalid data or error:", data);
    resultDiv.innerHTML = `<p style="color:red">Error: ${data?.error || 'Unknown error'}</p>`;
    return;
  }
  
  // Store speech data globally for safety with Hindi characters
  window.currentSpeechData = {
    en: {
      plant: data.plant || 'Unknown',
      description: data.details?.description || ''
    },
    te: {
      plant: data.plant_te || data.plant || 'Unknown',
      description: data.details_te?.description || data.details?.description || ''
    },
    hi: {
      plant: data.plant_hi || data.plant || 'Unknown',
      description: data.details_hi?.description || data.details?.description || ''
    }
  };
  console.log("DEBUG: window.currentSpeechData initialized:", window.currentSpeechData);
  
  // Choose language-specific data
  const isTe = currentLanguage === 'te';
  const isHi = currentLanguage === 'hi';
  
  let plantName = data.plant || 'Unknown Plant';
  let description = data.details?.description || 'No description available.';
  let scientificName = data.details?.scientific_name || 'N/A';
  let benefits = data.details?.benefits || [];
  
  if (isTe) {
    plantName = data.plant_te || plantName;
    description = data.details_te?.description || description;
    scientificName = data.details_te?.scientific_name || scientificName;
    benefits = data.details_te?.benefits || benefits;
  } else if (isHi) {
    plantName = data.plant_hi || plantName;
    description = data.details_hi?.description || description;
    scientificName = data.details_hi?.scientific_name || scientificName;
    benefits = data.details_hi?.benefits || benefits;
  }
  
  console.log("DEBUG: Rendering for language:", currentLanguage, { plantName, scientificName });

  const benefitsHtml = Array.isArray(benefits) 
    ? benefits.map(benefit => `<li>${benefit}</li>`).join('')
    : "<li>No benefits listed.</li>";

  // Labels for UI
  const labels = {
    en: { sci: "Scientific Name:", desc: "Description:", ben: "Medicinal Benefits:", hist: "⭐ Add to History", new: "📷 Upload New Image", del: "🗑️ Clear Result", match: "Match" },
    te: { sci: "శాస్త్రీయ నామం:", desc: "వివరణ:", ben: "ఔషధ ప్రయోజనాలు:", hist: "⭐ చరిత్రకు జోడించు", new: "📷 కొత్త చిత్రాన్ని అప్‌లోడ్ చేయండి", del: "🗑️ ఫలితాన్ని క్లియర్ చేయండి", match: "సరిపోలిక" },
    hi: { sci: "वैज्ञानिक नाम:", desc: "विवरण:", ben: "औषधीय लाभ:", hist: "⭐ इतिहास में जोड़ें", new: "📷 नई छवि अपलोड करें", del: "🗑️ परिणाम साफ करें", match: "मैच" }
  };

  const L = labels[currentLanguage] || labels.en;

  resultDiv.innerHTML = `
    <div class="result-header">
      <h2>🌿 ${plantName || 'Unknown'}</h2>
      <div class="result-header-right">
        <div class="voice-btn-container" id="resultVoiceBtns"></div>
        <span class="confidence-badge">${data.confidence || 0}% ${L.match}</span>
      </div>
    </div>
    
    <div class="result-body">
      
      <div class="info-group">
        <h3>${L.sci}</h3>
        <p class="scientific-name"><em>${scientificName || 'N/A'}</em></p>
      </div>
      
      <div class="info-group">
        <h3>${L.desc}</h3>
        <p class="description">${description || ''}</p>
      </div>
      
      <div class="benefits-section">
        <h3>${L.ben}</h3>
        <ul>
          ${benefitsHtml}
        </ul>
      </div>

      <div class="action-buttons">
        <button class="btn-history" onclick="addToHistory()">${L.hist}</button>
        <button class="btn-new" onclick="uploadNew()">${L.new}</button>
        <button class="btn-delete" onclick="deleteImage()">${L.del}</button>
      </div>
    </div>
  `;
  
  // Add voice buttons after HTML is rendered to avoid escaping issues with Hindi/Telugu
  const voiceBtnsContainer = document.getElementById('resultVoiceBtns');
  if (voiceBtnsContainer && window.currentSpeechData) {
    voiceBtnsContainer.innerHTML = '';
    
    // EN Button
    const btnEn = document.createElement('button');
    btnEn.className = 'voice-btn en';
    btnEn.textContent = 'EN 🔊';
    btnEn.onclick = () => toggleSpeech(window.currentSpeechData.en.plant + ' ' + window.currentSpeechData.en.description, btnEn, 'en-US');
    voiceBtnsContainer.appendChild(btnEn);
    
    // TE Button
    const btnTe = document.createElement('button');
    btnTe.className = 'voice-btn te';
    btnTe.textContent = 'TE 🔊';
    btnTe.onclick = () => toggleSpeech(window.currentSpeechData.te.plant + ' ' + window.currentSpeechData.te.description, btnTe, 'te-IN');
    voiceBtnsContainer.appendChild(btnTe);
    
    // HI Button
    const btnHi = document.createElement('button');
    btnHi.className = 'voice-btn hi';
    btnHi.textContent = 'HI 🔊';
    btnHi.onclick = () => toggleSpeech(window.currentSpeechData.hi.plant + ' ' + window.currentSpeechData.hi.description, btnHi, 'hi-IN');
    voiceBtnsContainer.appendChild(btnHi);
  }
  
  console.log("DEBUG: renderResult complete. resultDiv.innerHTML length:", resultDiv.innerHTML.length);
}

function deleteImage() {
  if (confirm("Clear current result and reset?")) {
    resetState();
  }
}

function uploadNew() {
  resetState();
  document.getElementById("imageInput").click();
}

function resetState() {
  document.getElementById("imageInput").value = "";
  droppedFile = null;
  document.getElementById("imagePreview").style.display = "none";
  document.getElementById("uploadPrompt").style.display = "block";
  document.getElementById("result").classList.add("hidden");
  currentPrediction = null;
}

function addToHistory() {
  if (!currentPrediction) return;

  const history = JSON.parse(localStorage.getItem("plantHistory") || "[]");
  
  // Check if this exact prediction (by timestamp or plant name) was just added
  const isDuplicate = history.some(item => 
    item.plant === currentPrediction.plant && 
    item.timestamp === currentPrediction.timestamp
  );

  if (isDuplicate) {
    alert("This discovery is already in your history!");
    return;
  }

  history.unshift(currentPrediction);
  localStorage.setItem("plantHistory", JSON.stringify(history));
  alert(`${currentPrediction.plant} added to history!`);
}

function showView(view) {
  const views = {
    identify: document.getElementById('identifyView'),
    history: document.getElementById('historyView')
  };
  
  // Update nav buttons active state
  document.querySelectorAll('.sidebar nav button').forEach(btn => btn.classList.remove('active'));
  
  // Hide all views first
  Object.values(views).forEach(el => {
    if (el) el.classList.add('hidden');
  });
  
  // Show requested view
  if (view === 'identify') {
    const navBtn = document.getElementById('navIdentify');
    if (navBtn) navBtn.classList.add('active');
    if (views.identify) views.identify.classList.remove('hidden');
  } else if (view === 'history') {
    const navBtn = document.getElementById('navHistory');
    if (navBtn) navBtn.classList.add('active');
    if (views.history) views.history.classList.remove('hidden');
    loadHistory();
  }
}

function loadHistory() {
  const historyList = document.getElementById("historyList");
  const history = JSON.parse(localStorage.getItem("plantHistory") || "[]");

  const isTe = currentLanguage === 'te';
  const isHi = currentLanguage === 'hi';

  if (history.length === 0) {
    historyList.innerHTML = `<p class="no-history">${isTe ? 'ఇంకా చరిత్ర లేదు. కొన్ని మొక్కలను గుర్తించండి!' : isHi ? 'अभी तक कोई इतिहास नहीं है। कुछ पौधों की पहचान करें!' : 'No history yet. Identify some plants!'}</p>`;
    return;
  }

  historyList.innerHTML = history.map((item, index) => {
    let displayName = item.plant;
    let displayDesc = item.details?.description || "";
    let displayScientific = item.details?.scientific_name || "";

    if (isTe) {
      displayName = item.plant_te || item.plant;
      displayDesc = item.details_te?.description || displayDesc;
      displayScientific = item.details_te?.scientific_name || displayScientific;
    } else if (isHi) {
      displayName = item.plant_hi || item.plant;
      displayDesc = item.details_hi?.description || displayDesc;
      displayScientific = item.details_hi?.scientific_name || displayScientific;
    }

    return `
      <div class="history-item card">
        <img src="${item.image}" alt="${displayName}">
        <div class="history-info">
          <h3>${displayName}</h3>
          <p class="scientific"><em>${displayScientific}</em></p>
          <p class="time">${item.timestamp}</p>
          <button class="btn-delete-small" onclick="deleteHistoryItem(${index})">${isTe ? 'తొలగించు' : isHi ? 'हटाएं' : 'Delete'}</button>
        </div>
      </div>
    `;
  }).join('');
}

function deleteHistoryItem(index) {
  const isTe = currentLanguage === 'te';
  const isHi = currentLanguage === 'hi';
  const confirmMsg = isTe ? "చరిత్ర నుండి ఈ అంశాన్ని తొలగించాలా?" : isHi ? "क्या इस आइटम को इतिहास से हटाना है?" : "Delete this item from history?";
  
  if (confirm(confirmMsg)) {
    const history = JSON.parse(localStorage.getItem("plantHistory") || "[]");
    history.splice(index, 1);
    localStorage.setItem("plantHistory", JSON.stringify(history));
    loadHistory();
  }
}

// --- VOICE INPUT FUNCTIONALITY ---

function initSpeechRecognition() {
  const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SpeechRecognition) {
    console.error("Speech recognition not supported in this browser.");
    return null;
  }

  const rec = new SpeechRecognition();
  rec.continuous = false;
  rec.interimResults = false;

  rec.onstart = () => {
    isRecording = true;
    const micBtn = document.getElementById("micBtn");
    micBtn.classList.add("recording");
    console.log("Voice recognition started");
  };

  rec.onresult = (event) => {
    const transcript = event.results[0][0].transcript;
    document.getElementById("chatInput").value = transcript;
    console.log("Voice result:", transcript);
    // Automatically send message after recognition
    setTimeout(() => {
      sendMessage();
    }, 500);
  };

  rec.onerror = (event) => {
    console.error("Speech recognition error:", event.error);
    stopRecording();
  };

  rec.onend = () => {
    stopRecording();
  };

  return rec;
}

function stopRecording() {
  isRecording = false;
  const micBtn = document.getElementById("micBtn");
  if (micBtn) micBtn.classList.remove("recording");
  if (recognition) recognition.stop();
  console.log("Voice recognition stopped");
}

function toggleVoiceInput() {
  if (isRecording) {
    stopRecording();
    return;
  }

  if (!recognition) {
    recognition = initSpeechRecognition();
  }

  if (!recognition) {
    alert("Speech recognition is not supported in your browser. Please try Chrome.");
    return;
  }

  // Set language based on current selection
  const langMap = {
    'en': 'en-US',
    'te': 'te-IN',
    'hi': 'hi-IN'
  };
  
  let selectedLang = langMap[currentLanguage] || 'en-US';
  
  // Try to use more specific language codes if possible
  if (currentLanguage === 'te') selectedLang = 'te-IN';
  if (currentLanguage === 'hi') selectedLang = 'hi-IN';
  
  recognition.lang = selectedLang;
  console.log("Starting voice recognition with lang:", recognition.lang);
  try {
    recognition.start();
  } catch (err) {
    console.error("Failed to start recognition:", err);
    stopRecording();
  }
}

function setLanguage(lang) {
  try {
    console.log("Switching language to:", lang);
    currentLanguage = lang;
    
    // Update UI buttons
    const btnEn = document.getElementById('langEn');
    const btnTe = document.getElementById('langTe');
    const btnHi = document.getElementById('langHi');
    
    if (btnEn) btnEn.classList.toggle('active', lang === 'en');
    if (btnTe) btnTe.classList.toggle('active', lang === 'te');
    if (btnHi) btnHi.classList.toggle('active', lang === 'hi');
    
    // Update main UI text based on language
    const uiTexts = {
    en: {
      title: "Discover the nature around you.",
      subtitle: "Identify herbal plants instantly with our AI-powered vision.",
      dropBox: "Drop your plant image here",
      browse: "or click to browse (JPG, PNG)",
      identifyBtn: "Identify Plant",
      historyTitle: "Your Identification History",
      historySubtitle: "Review your past plant discoveries.",
      clearHistory: "Clear All History",
      navIdentify: "🔍 Identify",
      navHistory: "📜 History",
      logo: "GreenMed AI",
      chatTitle: "💬 GreenMed AI Assistant",
      factTitle: "Did you know?",
      factBody: "There are over 390,000 plant species known to science.",
      modeUpload: "📷 Upload",
      modeScan: "🔍 Live Scan",
      startCamera: "🎥 Start Camera",
      capturePhoto: "📸 Capture & Identify",
      stopCamera: "✖ Stop"
    },
    te: {
      title: "మీ చుట్టూ ఉన్న ప్రకృతిని కనుగొనండి.",
      subtitle: "మా AI-ఆధారిత విజన్‌తో మూలికా మొక్కలను తక్షణమే గుర్తించండి.",
      dropBox: "మీ మొక్క చిత్రాన్ని ఇక్కడ వేయండి",
      browse: "లేదా బ్రౌజ్ చేయడానికి క్లిక్ చేయండి (JPG, PNG)",
      identifyBtn: "మొక్కను గుర్తించండి",
      historyTitle: "మీ గుర్తింపు చరిత్ర",
      historySubtitle: "మీ గత మొక్కల ఆవిష్కరణలను సమీక్షించండి.",
      clearHistory: "మొత్తం చరిత్రను క్లియర్ చేయండి",
      navIdentify: "🔍 గుర్తించండి",
      navHistory: "📜 చరిత్ర",
      logo: "గ్రీన్ మెడ్ AI",
      chatTitle: "💬 గ్రీన్ మెడ్ AI అసిస్టెంట్",
      factTitle: "మీకు తెలుసా?",
      factBody: "శాస్త్రవేత్తలకు తెలిసిన మొక్కల జాతులు 3,90,000 కంటే ఎక్కువ ఉన్నాయి.",
      modeUpload: "📷 అప్‌లోడ్",
      modeScan: "🔍 లైవ్ స్కాన్",
      startCamera: "🎥 కెమెరాను ప్రారంభించండి",
      capturePhoto: "📸 క్యాప్చర్ & గుర్తించండి",
      stopCamera: "✖ ఆపు"
    },
    hi: {
      title: "अपने आसपास की प्रकृति की खोज करें।",
      subtitle: "हमारी AI-संचालित दृष्टि से हर्बल पौधों को तुरंत पहचानें।",
      dropBox: "अपने पौधे की छवि यहाँ छोड़ें",
      browse: "या ब्राउज़ करने के लिए क्लिक करें (JPG, PNG)",
      identifyBtn: "पौधे की पहचान करें",
      historyTitle: "आपका पहचान इतिहास",
      historySubtitle: "अपनी पिछली पौधों की खोजों की समीक्षा करें।",
      clearHistory: "सारा इतिहास साफ़ करें",
      navIdentify: "🔍 पहचानें",
      navHistory: "📜 इतिहास",
      logo: "ग्रीनमेड AI",
      chatTitle: "💬 ग्रीनमेड AI सहायक",
      factTitle: "क्या आप जानते हैं?",
      factBody: "विज्ञान के लिए ज्ञात पौधों की 3,90,000 से अधिक प्रजातियां हैं।",
      modeUpload: "📷 अपलोड",
      modeScan: "🔍 लाइव स्कैन",
      startCamera: "🎥 कैमरा शुरू करें",
      capturePhoto: "📸 कैप्चर और पहचानें",
      stopCamera: "✖ रोकें"
    }
  };

  console.log("DEBUG: Setting language to", lang);
  const UI = uiTexts[lang] || uiTexts.en;
  
  // Update sidebar elements
  const logoSpan = document.querySelector('.logo span');
  if (logoSpan) logoSpan.textContent = UI.logo;
  
  const chatTitle = document.querySelector('.chat-title');
  if (chatTitle) chatTitle.textContent = UI.chatTitle;
  
  const factStrong = document.querySelector('.fact strong');
  if (factStrong) factStrong.textContent = UI.factTitle;
  
  const factP = document.querySelector('.fact p');
  if (factP) factP.textContent = UI.factBody;

  // Update main view elements
  const h1 = document.querySelector('#identifyView h1');
  if (h1) h1.textContent = UI.title;
  
  const subtitle = document.querySelector('#identifyView .subtitle');
  if (subtitle) subtitle.textContent = UI.subtitle;
  
  const uploadPromptSpan = document.querySelector('#uploadPrompt span');
  if (uploadPromptSpan) uploadPromptSpan.textContent = UI.dropBox;
  
  const uploadPromptSmall = document.querySelector('#uploadPrompt small');
  if (uploadPromptSmall) uploadPromptSmall.textContent = UI.browse;
  
  const identifyBtn = document.querySelector('.identify-btn');
  if (identifyBtn) identifyBtn.textContent = UI.identifyBtn;
  
  const historyH1 = document.querySelector('#historyView h1');
  if (historyH1) historyH1.textContent = UI.historyTitle;
  
  const historySubtitle = document.querySelector('#historyView .subtitle');
  if (historySubtitle) historySubtitle.textContent = UI.historySubtitle;
  
  const clearBtn = document.querySelector('.clear-history-btn');
  if (clearBtn) clearBtn.textContent = UI.clearHistory;
  
  const navIdentify = document.getElementById('navIdentify');
  if (navIdentify) navIdentify.textContent = UI.navIdentify;
  
  const navHistory = document.getElementById('navHistory');
  if (navHistory) navHistory.textContent = UI.navHistory;

  const modeUpload = document.getElementById('modeUpload');
  if (modeUpload) modeUpload.textContent = UI.modeUpload;

  const modeScan = document.getElementById('modeScan');
  if (modeScan) modeScan.textContent = UI.modeScan;

  const startCamBtn = document.getElementById('startCamera');
  if (startCamBtn) startCamBtn.textContent = UI.startCamera;

  const captureBtn = document.getElementById('capturePhoto');
  if (captureBtn) captureBtn.textContent = UI.capturePhoto;

  const stopCamBtn = document.getElementById('stopCamera');
  if (stopCamBtn) stopCamBtn.textContent = UI.stopCamera;

  // Update placeholder based on language
  const input = document.getElementById("chatInput");
  if (lang === 'te') {
    input.placeholder = "సందేశాన్ని టైప్ చేయండి...";
  } else if (lang === 'hi') {
    input.placeholder = "अपना संदेश टाइप करें...";
  } else {
    input.placeholder = "Type your message...";
  }
  
  // Update all existing bot messages to the selected language
  const messages = document.querySelectorAll('.message.bot');
  messages.forEach(msg => {
    const wrapper = msg.closest('.message-wrapper');
    const enText = wrapper.getAttribute('data-en');
    const teText = wrapper.getAttribute('data-te');
    const hiText = wrapper.getAttribute('data-hi');
    
    let textToDisplay = enText;
    if (lang === 'te' && teText) textToDisplay = teText;
    else if (lang === 'hi' && hiText) textToDisplay = hiText;
    
    if (textToDisplay) {
      let formattedText = textToDisplay
        .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
        .replace(/\n/g, '<br>');
      msg.innerHTML = formattedText;
      
      // Ensure voice buttons exist
      let btnContainer = wrapper.querySelector('.voice-btn-container');
      if (!btnContainer) {
        btnContainer = document.createElement("div");
        btnContainer.className = "voice-btn-container";
        wrapper.appendChild(btnContainer);
      }
      
      // Refresh voice buttons to ensure they have correct text and handlers
      btnContainer.innerHTML = '';
      
      // EN Button
      const btnEn = document.createElement("button");
      btnEn.className = "voice-btn en";
      btnEn.innerHTML = "EN 🔊";
      btnEn.onclick = () => toggleSpeech(enText, btnEn, "en-US");
      btnContainer.appendChild(btnEn);
      
      // TE Button
      if (teText) {
        const btnTe = document.createElement("button");
        btnTe.className = "voice-btn te";
        btnTe.innerHTML = "TE 🔊";
        btnTe.onclick = () => toggleSpeech(teText, btnTe, "te-IN");
        btnContainer.appendChild(btnTe);
      }
      
      // HI Button
      if (hiText) {
        const btnHi = document.createElement("button");
        btnHi.className = "voice-btn hi";
        btnHi.innerHTML = "HI 🔊";
        btnHi.onclick = () => toggleSpeech(hiText, btnHi, "hi-IN");
        btnContainer.appendChild(btnHi);
      }
    }
  });

  // Also refresh the identification result if it's visible
  const resultDiv = document.getElementById("result");
  if (!resultDiv.classList.contains("hidden") && currentPrediction) {
    renderResult(currentPrediction);
  }
  } catch (err) {
    console.error("Error in setLanguage:", err);
  }
}

function toggleChat() {
  const chatbot = document.getElementById("chatbot");
  const appContainer = document.querySelector(".app");
  
  chatbot.classList.toggle("minimized");
  
  if (chatbot.classList.contains("minimized")) {
    appContainer.classList.remove("chat-open");
  } else {
    appContainer.classList.add("chat-open");
  }
}

function handleChatKey(event) {
  if (event.key === "Enter") {
    sendMessage();
  }
}

async function sendMessage() {
  const input = document.getElementById("chatInput");
  const text = input.value.trim();
  if (!text) return;

  console.log("DEBUG: Sending chat message:", text);
  // Add user message
  addMessage(text, "user");
  input.value = "";

  // Show typing indicator
  const typingId = "typing-" + Date.now();
  const thinking = {
    en: "Thinking...",
    te: "ఆలోచిస్తున్నాను...",
    hi: "सोच रहा हूँ..."
  };
  addMessage(thinking.en, "bot", typingId, thinking.te, thinking.hi);

  try {
    console.log("DEBUG: Fetching bot response from:", `${API_BASE}/chat`);
    const data = await getBotResponse(text);
    console.log("DEBUG: Bot response received:", data);
    
    // Remove typing indicator and add bot response
    const typingEl = document.getElementById(typingId);
    if (typingEl) {
      console.log("DEBUG: Removing typing indicator:", typingId);
      typingEl.remove();
    } else {
      console.warn("DEBUG: Typing indicator not found when trying to remove:", typingId);
    }
    
    if (!data || (!data.response && !data.error)) {
       console.error("DEBUG ERROR: Invalid bot response data:", data);
       addMessage("I received an empty response. Please try again.", "bot");
       return;
    }

    // Add bot message with multiple languages for voice
    addMessage(data.response, "bot", null, data.response_te, data.response_hi);
  } catch (error) {
    console.error("DEBUG ERROR in sendMessage:", error);
    const typingEl = document.getElementById(typingId);
    if (typingEl) typingEl.remove();
    addMessage(`Error: ${error.message}. Please check if the backend is running.`, "bot");
  }
}

function addMessage(text, sender, id = null, textTe = null, textHi = null) {
  console.log(`Adding message from ${sender}:`, text.substring(0, 30) + "...");
  const messagesDiv = document.getElementById("chatMessages");
  if (!messagesDiv) {
    console.error("Critical Error: chatMessages element not found!");
    return;
  }
  const msgWrapper = document.createElement("div");
  msgWrapper.className = `message-wrapper ${sender}`;
  if (id) msgWrapper.id = id;
  
  // Store all languages for switching later
  if (sender === "bot") {
    msgWrapper.setAttribute('data-en', text);
    if (textTe) msgWrapper.setAttribute('data-te', textTe);
    if (textHi) msgWrapper.setAttribute('data-hi', textHi);
  }

  const msgEl = document.createElement("div");
  msgEl.className = `message ${sender}`;
  
  // Decide which text to show initially
  let initialText = text;
  if (sender === "bot") {
    if (currentLanguage === 'te' && textTe) initialText = textTe;
    else if (currentLanguage === 'hi' && textHi) initialText = textHi;
  }
  
  if (!initialText || initialText.trim() === "") {
    console.warn("DEBUG: Empty message text detected for sender:", sender);
    initialText = "...";
  }
  
  // Basic markdown to HTML conversion for bold and newlines
  let formattedText = initialText
    .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
    .replace(/\n/g, '<br>');
    
  msgEl.innerHTML = formattedText;
  msgWrapper.appendChild(msgEl);

  // Add speaker buttons only for bot messages (and not for typing indicator)
  if (sender === "bot" && !id) {
    const btnContainer = document.createElement("div");
    btnContainer.className = "voice-btn-container";

    // English Voice Button
    const speakBtnEn = document.createElement("button");
    speakBtnEn.className = "voice-btn en";
    speakBtnEn.innerHTML = "EN 🔊";
    speakBtnEn.title = "Listen in English";
    speakBtnEn.onclick = () => toggleSpeech(text, speakBtnEn, "en-US");
    btnContainer.appendChild(speakBtnEn);

    // Telugu Voice Button
    if (textTe) {
      const speakBtnTe = document.createElement("button");
      speakBtnTe.className = "voice-btn te";
      speakBtnTe.innerHTML = "TE 🔊";
      speakBtnTe.title = "Listen in Telugu";
      speakBtnTe.onclick = () => toggleSpeech(textTe, speakBtnTe, "te-IN");
      btnContainer.appendChild(speakBtnTe);
    }

    // Hindi Voice Button
    if (textHi) {
      const speakBtnHi = document.createElement("button");
      speakBtnHi.className = "voice-btn hi";
      speakBtnHi.innerHTML = "HI 🔊";
      speakBtnHi.title = "Listen in Hindi";
      speakBtnHi.onclick = () => toggleSpeech(textHi, speakBtnHi, "hi-IN");
      btnContainer.appendChild(speakBtnHi);
    }

    msgWrapper.appendChild(btnContainer);
  }

  messagesDiv.appendChild(msgWrapper);
  messagesDiv.scrollTop = messagesDiv.scrollHeight;
}

let currentButton = null;

/**
 * Updates the voice button UI state
 * @param {HTMLElement} button 
 * @param {string} state - 'idle' or 'playing'
 */
function updateVoiceButton(button, state) {
  if (!button) return;
  
  // Determine label based on class to be safe
  let label = "EN";
  if (button.classList.contains('te')) label = "TE";
  else if (button.classList.contains('hi')) label = "HI";
  
  // Use textContent for label and then append the single speaker icon
  // This ensures no other icons or HTML can sneak in
  button.textContent = label + " ";
  const icon = document.createElement('span');
  icon.textContent = "🔊";
  button.appendChild(icon);
  
  if (state === 'playing') {
    button.classList.add('speaking');
    button.style.backgroundColor = "#e8f5e9";
    button.style.borderColor = "#2e7d32";
  } else {
    button.classList.remove('speaking');
    button.style.backgroundColor = "";
    button.style.borderColor = "";
  }
}

function toggleSpeech(text, button, lang = "en-US") {
  if (!('speechSynthesis' in window)) {
    alert("Sorry, your browser does not support text-to-speech.");
    return;
  }
  const synth = window.speechSynthesis;

  // If clicking the same button that is already playing, 
  // we will restart it from the beginning as requested
  synth.cancel();
  
  // Reset previous button if it exists
  if (currentButton && currentButton !== button) {
    updateVoiceButton(currentButton, 'idle');
  }
  
  currentButton = button;

  // Clean the text for speech - remove markdown, emojis, etc.
  let cleanText = text
    .replace(/\*\*/g, "")
    .replace(/🌿/g, "")
    .replace(/_/g, " ")
    .replace(/<br>/g, " ")
    .replace(/<strong>/g, "")
    .replace(/<\/strong>/g, "")
    .replace(/[#*`]/g, "")
    .replace(/\s+/g, " ")
    .trim();

  const utterance = new SpeechSynthesisUtterance(cleanText);
  utterance.lang = lang;
  utterance.rate = 0.9;
  utterance.pitch = 1.0;
  utterance.volume = 1.0;
  
  utterance.onstart = () => {
    updateVoiceButton(button, 'playing');
  };

  utterance.onend = () => {
    updateVoiceButton(button, 'idle');
    if (currentButton === button) currentButton = null;
  };

  utterance.onerror = (event) => {
    console.error("SpeechSynthesisUtterance error:", event);
    updateVoiceButton(button, 'idle');
    if (currentButton === button) currentButton = null;
    synth.cancel();
  };

  const speakWithVoice = () => {
    const voices = synth.getVoices();
    let selectedVoice = null;

    if (lang.startsWith("te")) {
      selectedVoice = voices.find(v => 
        v.lang.startsWith("te") || v.name.toLowerCase().includes("telugu")
      );
    } else if (lang.startsWith("hi")) {
      selectedVoice = voices.find(v => 
        v.lang.startsWith("hi") || v.name.toLowerCase().includes("hindi")
      );
    } else {
      selectedVoice = voices.find(v => 
        (v.name.includes("Female") || v.name.includes("Zira") || v.name.includes("Samantha")) && 
        v.lang.startsWith("en")
      );
      if (!selectedVoice) selectedVoice = voices.find(v => v.lang.startsWith("en"));
    }
    
    if (selectedVoice) {
      utterance.voice = selectedVoice;
      utterance.lang = selectedVoice.lang;
    }

    // Ensure we are cancelled before speaking
    synth.cancel();
    setTimeout(() => {
      synth.speak(utterance);
    }, 50);
  };

  if (synth.getVoices().length > 0) {
    speakWithVoice();
  } else {
    const voicesChangedHandler = () => {
      speakWithVoice();
      synth.removeEventListener('voiceschanged', voicesChangedHandler);
    };
    synth.addEventListener('voiceschanged', voicesChangedHandler);
  }
}

async function getBotResponse(query) {
  try {
    console.log("DEBUG: getBotResponse called with query:", query);
    const res = await fetch(`${API_BASE}/chat`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json"
      },
      body: JSON.stringify({ query: query })
    });

    console.log("DEBUG: getBotResponse fetch status:", res.status);
    if (!res.ok) {
      const errorText = await res.text();
      console.error("DEBUG ERROR: Chat server returned error status:", res.status, errorText);
      throw new Error(`Chat server error: ${res.status}`);
    }
    
    const data = await res.json();
    console.log("DEBUG: getBotResponse json data:", data);
    return data;
  } catch (error) {
    console.error("DEBUG ERROR in getBotResponse:", error);
    return {
      response: "I'm having trouble connecting to my knowledge base, but I'm here to help!",
      response_te: "క్షమించండి, సర్వర్‌తో కనెక్ట్ కావడంలో సమస్య ఉంది.",
      response_hi: "क्षमा करें, सर्वर से जुड़ने में समस्या हो रही है।"
    };
  }
}

function clearHistory() {
  if (confirm("Clear all history?")) {
    localStorage.removeItem("plantHistory");
    loadHistory();
  }
}
