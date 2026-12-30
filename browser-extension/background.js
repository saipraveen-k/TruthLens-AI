// The right-click menu. The popup does the checking.
chrome.runtime.onInstalled.addListener(() => {
  chrome.contextMenus.create({ id: 'check-selection', title: 'Check this text with TruthLens', contexts: ['selection'] });
});

chrome.contextMenus.onClicked.addListener(async (info) => {
  await chrome.storage.session.set({ selection: info.selectionText });
  chrome.windows.create({ url: 'popup.html?selection', type: 'popup', width: 420, height: 640 });
});
