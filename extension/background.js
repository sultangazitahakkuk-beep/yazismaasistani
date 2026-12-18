// Eklenti ikonuna tıklandığında yan paneli (Side Panel) açar.
chrome.runtime.onInstalled.addListener(() => {
  chrome.sidePanel
    .setPanelBehavior({ openPanelOnActionClick: true })
    .catch((err) => console.error("Side panel ayarı hatası:", err));
});
