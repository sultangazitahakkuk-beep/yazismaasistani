const DEFAULT_SETTINGS = {
  apiUrl: "",
  authUser: "",
  authPass: "",
  ust_baslik_1: "T.C.",
  ust_baslik_2: "",
  ust_baslik_3: "",
  sayi_oneki: "",
  imza_ad: "",
  imza_unvan: "",
  kapanis: "Arz ederim.",
};

let state = {
  selectedFile: null,
  analysis: null,
  draft: null,
  settings: { ...DEFAULT_SETTINGS },
};

const $ = (id) => document.getElementById(id);

function showStatus(msg, type = "info") {
  const bar = $("statusBar");
  bar.textContent = msg;
  bar.className = `status-bar ${type}`;
  bar.classList.remove("hidden");
}

function hideStatus() {
  $("statusBar").classList.add("hidden");
}

function goStep(stepNum) {
  [1, 2, 3].forEach((n) => {
    $(`step${n}`).classList.toggle("hidden", n !== stepNum);
    document.querySelector(`.step[data-step="${n}"]`).classList.toggle("active", n === stepNum);
  });
}

function getBaseUrl() {
  const url = (state.settings.apiUrl || "").trim().replace(/\/+$/, "");
  if (!url) {
    throw new Error("Önce sağ üstteki ⚙ Ayarlar bölümünden Render Backend URL adresini kaydedin.");
  }
  return url;
}

// Render ücretsiz planı uykudan uyanırken 30-60 sn sürebilir; bu yüzden 95 sn timeout + bilgilendirme.
async function fetchWithWakeup(url, options = {}, timeoutMs = 95000) {
  const controller = new AbortController();
  const timeoutTimer = setTimeout(() => controller.abort(), timeoutMs);
  const wakeTimer = setTimeout(() => {
    showStatus("Sunucu uyandırılıyor olabilir (Render ücretsiz plan), lütfen bekleyin...", "info");
  }, 4000);

  const headers = new Headers(options.headers || {});
  const user = (state.settings.authUser || "").trim();
  const pass = state.settings.authPass || "";
  if (user || pass) {
    const encoded = btoa(unescape(encodeURIComponent(`${user}:${pass}`)));
    headers.set("Authorization", `Basic ${encoded}`);
  }

  try {
    const res = await fetch(url, { ...options, headers, signal: controller.signal });
    return res;
  } finally {
    clearTimeout(timeoutTimer);
    clearTimeout(wakeTimer);
  }
}

async function loadSettings() {
  const data = await chrome.storage.local.get("ryaSettings");
  state.settings = { ...DEFAULT_SETTINGS, ...(data.ryaSettings || {}) };
  $("apiUrlInput").value = state.settings.apiUrl;
  $("authUserInput").value = state.settings.authUser || "";
  $("authPassInput").value = state.settings.authPass || "";
  $("ust1Input").value = state.settings.ust_baslik_1;
  $("ust2Input").value = state.settings.ust_baslik_2;
  $("ust3Input").value = state.settings.ust_baslik_3;
  $("sayiOnEkInput").value = state.settings.sayi_oneki;
  $("imzaAdInput").value = state.settings.imza_ad;
  $("imzaUnvanInput").value = state.settings.imza_unvan;
  $("kapanisInput").value = state.settings.kapanis;
}

async function saveSettings() {
  state.settings = {
    apiUrl: $("apiUrlInput").value.trim().replace(/\/+$/, ""),
    authUser: $("authUserInput").value.trim(),
    authPass: $("authPassInput").value,
    ust_baslik_1: $("ust1Input").value.trim(),
    ust_baslik_2: $("ust2Input").value.trim(),
    ust_baslik_3: $("ust3Input").value.trim(),
    sayi_oneki: $("sayiOnEkInput").value.trim(),
    imza_ad: $("imzaAdInput").value.trim(),
    imza_unvan: $("imzaUnvanInput").value.trim(),
    kapanis: $("kapanisInput").value,
  };
  await chrome.storage.local.set({ ryaSettings: state.settings });
  showStatus("Ayarlar kaydedildi.", "success");
}

function fillAnalysisForm(a) {
  $("aKurum").value = a.kurum_adi || "";
  $("aTarih").value = a.tarih || "";
  $("aSayi").value = a.sayi || "";
  $("aKonu").value = a.konu || "";
  $("aIlgi").value = a.ilgi || "";
  $("aSonTarih").value = a.son_tarih || "";
  $("aOzet").value = a.ozet || "";
  $("aTalepler").value = Array.isArray(a.talepler) ? a.talepler.join("\n") : "";
}

function readAnalysisFromForm() {
  const talepler = $("aTalepler")
    .value.split("\n")
    .map((s) => s.trim())
    .filter(Boolean);
  return {
    kurum_adi: $("aKurum").value.trim(),
    tarih: $("aTarih").value.trim(),
    sayi: $("aSayi").value.trim(),
    konu: $("aKonu").value.trim(),
    ilgi: $("aIlgi").value.trim(),
    son_tarih: $("aSonTarih").value.trim(),
    ozet: $("aOzet").value.trim(),
    talepler,
  };
}

function fillDraftForm(d) {
  $("dSayi").value = d.sayi || "";
  $("dTarih").value = d.tarih || "";
  $("dKonu").value = d.konu || "";
  $("dHitap").value = d.hitap || "";
  $("dIlgi").value = d.ilgi || "";
  $("dMetin").value = Array.isArray(d.paragraflar) ? d.paragraflar.join("\n\n") : "";
  $("dEk").value = d.ek || "";
  $("dDagitim").value = d.dagitim || "";

  const noteBox = $("checkNoteBox");
  if (d.kontrol_notu && d.kontrol_notu.trim()) {
    noteBox.textContent = `Kontrol Notu: ${d.kontrol_notu.trim()}`;
    noteBox.classList.remove("hidden");
  } else {
    noteBox.classList.add("hidden");
  }
}

function readDraftFromForm() {
  const base = state.draft || {};
  const paragraflar = $("dMetin")
    .value.split(/\n\s*\n/)
    .map((s) => s.trim())
    .filter(Boolean);

  return {
    ust_baslik_1: base.ust_baslik_1 || state.settings.ust_baslik_1 || "T.C.",
    ust_baslik_2: base.ust_baslik_2 || state.settings.ust_baslik_2 || "",
    ust_baslik_3: base.ust_baslik_3 || state.settings.ust_baslik_3 || "",
    sayi: $("dSayi").value.trim(),
    tarih: $("dTarih").value.trim(),
    konu: $("dKonu").value.trim(),
    hitap: $("dHitap").value.trim(),
    ilgi: $("dIlgi").value.trim(),
    paragraflar,
    imza_ad: base.imza_ad || state.settings.imza_ad || "",
    imza_unvan: base.imza_unvan || state.settings.imza_unvan || "",
    ek: $("dEk").value.trim(),
    dagitim: $("dDagitim").value.trim(),
  };
}

function setSelectedFile(file) {
  state.selectedFile = file;
  const badge = $("selectedFileName");
  if (file) {
    badge.textContent = `Seçildi: ${file.name}`;
    badge.classList.remove("hidden");
  } else {
    badge.classList.add("hidden");
  }
}

async function readFromActiveTab() {
  try {
    const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
    if (!tab?.id) throw new Error("Aktif sekme bulunamadı.");
    const results = await chrome.scripting.executeScript({
      target: { tabId: tab.id },
      func: () => {
        const selected = window.getSelection()?.toString()?.trim();
        if (selected && selected.length > 20) return selected;
        return document.body?.innerText || "";
      },
    });
    const text = (results?.[0]?.result || "").trim();
    if (!text) {
      showStatus("Sayfadan okunabilir metin bulunamadı.", "error");
      return;
    }
    $("rawTextInput").value = text.slice(0, 30000);
    setSelectedFile(null);
    showStatus("Açık sekmeden metin alındı.", "success");
  } catch (err) {
    showStatus(`Sayfa okunamadı: ${err.message}`, "error");
  }
}

async function handleAnalyze() {
  const btn = $("analyzeBtn");
  try {
    const baseUrl = getBaseUrl();
    const rawText = $("rawTextInput").value.trim();
    if (!state.selectedFile && !rawText) {
      showStatus("Lütfen bir dosya yükleyin veya metin girin.", "error");
      return;
    }

    btn.disabled = true;
    showStatus("Okuyucu Ajan evrağı analiz ediyor...", "info");

    const formData = new FormData();
    if (state.selectedFile) {
      formData.append("file", state.selectedFile);
    } else {
      formData.append("text", rawText);
    }

    const res = await fetchWithWakeup(`${baseUrl}/api/analyze`, {
      method: "POST",
      body: formData,
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || "Analiz hatası.");

    state.analysis = data.analysis;
    fillAnalysisForm(state.analysis);
    goStep(2);
    showStatus("Analiz tamamlandı. Bilgileri kontrol edip taslak üretebilirsin.", "success");
  } catch (err) {
    showStatus(err.message, "error");
  } finally {
    btn.disabled = false;
  }
}

async function handleDraft() {
  const btn = $("draftBtn");
  try {
    const baseUrl = getBaseUrl();
    state.analysis = readAnalysisFromForm();
    btn.disabled = true;
    showStatus("Yazıcı Ajan resmi cevap taslağını hazırlıyor...", "info");

    const res = await fetchWithWakeup(`${baseUrl}/api/draft`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        analysis: state.analysis,
        settings: state.settings,
        extra_instructions: $("extraInstructionInput").value.trim(),
      }),
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || "Taslak üretme hatası.");

    state.draft = data.draft;
    fillDraftForm(state.draft);
    goStep(3);
    showStatus("Taslak hazır! İstersen revize iste, istersen OK deyip indir.", "success");
  } catch (err) {
    showStatus(err.message, "error");
  } finally {
    btn.disabled = false;
  }
}

async function handleRevise() {
  const btn = $("reviseBtn");
  const note = $("revisionNoteInput").value.trim();
  if (!note) {
    showStatus("Önce düzeltme notunu yaz.", "error");
    return;
  }
  try {
    const baseUrl = getBaseUrl();
    state.draft = readDraftFromForm();
    btn.disabled = true;
    showStatus("Yazıcı Ajan düzeltmeni uyguluyor...", "info");

    const res = await fetchWithWakeup(`${baseUrl}/api/revise`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        analysis: state.analysis || {},
        current_draft: state.draft,
        revision_note: note,
        settings: state.settings,
      }),
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || "Revize hatası.");

    state.draft = data.draft;
    fillDraftForm(state.draft);
    $("revisionNoteInput").value = "";
    showStatus("Taslak notuna göre güncellendi.", "success");
  } catch (err) {
    showStatus(err.message, "error");
  } finally {
    btn.disabled = false;
  }
}

async function handleExportDocx() {
  const btn = $("approveDocxBtn");
  try {
    const baseUrl = getBaseUrl();
    const draft = readDraftFromForm();
    btn.disabled = true;
    showStatus("Word (.docx) dosyası hazırlanıyor...", "info");

    const res = await fetchWithWakeup(`${baseUrl}/api/export/docx`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        draft,
        filename: "resmi_yazi_taslagi.docx",
      }),
    });

    if (!res.ok) {
      const errData = await res.json().catch(() => ({}));
      throw new Error(errData.detail || "DOCX oluşturma hatası.");
    }

    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "resmi_yazi_taslagi.docx";
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
    showStatus("Onaylandı ve Word (.docx) indirildi.", "success");
  } catch (err) {
    showStatus(err.message, "error");
  } finally {
    btn.disabled = false;
  }
}

async function handleTestHealth() {
  try {
    const baseUrl = getBaseUrl();
    showStatus("Sunucu ve giriş bilgileri kontrol ediliyor...", "info");
    // Önce kaydedilmemişse ekrandaki güncel URL / kullanıcı / şifreyi al
    state.settings.apiUrl = $("apiUrlInput").value.trim().replace(/\/+$/, "");
    state.settings.authUser = $("authUserInput").value.trim();
    state.settings.authPass = $("authPassInput").value;

    const res = await fetchWithWakeup(`${baseUrl}/api/auth-check`);
    const data = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(data.detail || `Bağlantı hatası (${res.status})`);
    const keyStatus = data.gemini_configured ? "API key aktif" : "API key EKSİK!";
    showStatus(`Bağlantı ve giriş başarılı (${data.model} · ${keyStatus}).`, data.gemini_configured ? "success" : "error");
  } catch (err) {
    showStatus(`Bağlanılamadı: ${err.message}`, "error");
  }
}

// Event bindings
document.addEventListener("DOMContentLoaded", async () => {
  await loadSettings();

  $("toggleSettingsBtn").addEventListener("click", () => {
    $("settingsView").classList.toggle("hidden");
    $("mainView").classList.toggle("hidden");
  });
  $("closeSettingsBtn").addEventListener("click", () => {
    $("settingsView").classList.add("hidden");
    $("mainView").classList.remove("hidden");
  });
  $("saveSettingsBtn").addEventListener("click", saveSettings);
  $("testHealthBtn").addEventListener("click", handleTestHealth);

  document.querySelectorAll(".step").forEach((el) => {
    el.addEventListener("click", () => goStep(Number(el.dataset.step)));
  });

  const dropZone = $("dropZone");
  const fileInput = $("fileInput");
  dropZone.addEventListener("click", () => fileInput.click());
  fileInput.addEventListener("change", () => setSelectedFile(fileInput.files[0] || null));
  dropZone.addEventListener("dragover", (e) => {
    e.preventDefault();
    dropZone.classList.add("dragover");
  });
  dropZone.addEventListener("dragleave", () => dropZone.classList.remove("dragover"));
  dropZone.addEventListener("drop", (e) => {
    e.preventDefault();
    dropZone.classList.remove("dragover");
    if (e.dataTransfer.files?.length) setSelectedFile(e.dataTransfer.files[0]);
  });

  $("readPageBtn").addEventListener("click", readFromActiveTab);
  $("analyzeBtn").addEventListener("click", handleAnalyze);
  $("draftBtn").addEventListener("click", handleDraft);
  $("reviseBtn").addEventListener("click", handleRevise);
  $("approveDocxBtn").addEventListener("click", handleExportDocx);
  $("printPdfBtn").addEventListener("click", () => window.print());
  $("backTo1Btn").addEventListener("click", () => goStep(1));
  $("backTo2Btn").addEventListener("click", () => goStep(2));
});
