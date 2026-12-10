(function () {
  "use strict";

  var TAGGED_TITLE = /^(.*\S) \((BETA|EXPERT)\)$/;
  var lastSeen = null;

  function soleTextNode(element) {
    var node = element.firstChild;
    return node && node === element.lastChild && node.nodeType === Node.TEXT_NODE
      ? node
      : null;
  }

  function rewritten(records, node) {
    for (var i = 0; i < records.length; i++) {
      if (records[i].target === node) return true;
    }
    return false;
  }

  function showTitleTag(records, observer) {
    var title = document.getElementById("page-title");
    var text = title && soleTextNode(title);
    if (!text) {
      lastSeen = null;
      return;
    }
    if (text === lastSeen && !rewritten(records, text)) return;

    var tagged = TAGGED_TITLE.exec(text.nodeValue);
    if (tagged) {
      text.nodeValue = tagged[1];
      title.setAttribute("data-extole-tag", tagged[2]);
      observer.takeRecords();
    } else {
      title.removeAttribute("data-extole-tag");
    }
    lastSeen = text;
  }

  var observer = new MutationObserver(showTitleTag);
  showTitleTag([], observer);
  observer.observe(document.documentElement, {
    childList: true,
    subtree: true,
    characterData: true,
  });
})();
