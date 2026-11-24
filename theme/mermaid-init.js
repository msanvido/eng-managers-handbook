(function () {
  var blocks = document.querySelectorAll("pre > code.language-mermaid");
  if (!blocks.length) return;

  blocks.forEach(function (code) {
    var pre = code.parentElement;
    var container = document.createElement("div");
    container.className = "mermaid";
    container.textContent = code.textContent;
    pre.parentNode.replaceChild(container, pre);
  });

  var script = document.createElement("script");
  script.src = "https://cdn.jsdelivr.net/npm/mermaid@10/dist/mermaid.min.js";
  script.onload = function () {
    window.mermaid.initialize({
      startOnLoad: false,
      theme: "base",
      themeVariables: {
        fontFamily: "-apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Inter, sans-serif",
        fontSize: "14px",
        primaryColor: "#eef2ff",
        primaryTextColor: "#0f172a",
        primaryBorderColor: "#6366f1",
        secondaryColor: "#f0fdfa",
        secondaryTextColor: "#0f172a",
        secondaryBorderColor: "#14b8a6",
        tertiaryColor: "#fffbeb",
        tertiaryTextColor: "#0f172a",
        tertiaryBorderColor: "#f59e0b",
        lineColor: "#64748b",
        textColor: "#1e293b",
        mainBkg: "#f8fafc",
        nodeBorder: "#6366f1",
        clusterBkg: "#f8fafc",
        clusterBorder: "#cbd5e1",
        edgeLabelBackground: "#ffffff"
      },
      flowchart: {
        curve: "basis",
        padding: 16,
        nodeSpacing: 40,
        rankSpacing: 50,
        htmlLabels: true
      }
    });
    window.mermaid.run();
  };
  document.head.appendChild(script);
})();
