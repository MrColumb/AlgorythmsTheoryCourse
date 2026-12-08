(() => {
  const displayEl = document.getElementById("display");
  const expressionEl = document.getElementById("expression");
  const churchEl = document.getElementById("church");
  const statusEl = document.getElementById("status");
  const historyList = document.getElementById("historyList");
  const themeToggle = document.getElementById("themeToggle");
  const root = document.documentElement;

  if (!displayEl || !expressionEl || !churchEl || !statusEl) {
    console.error("Church Calculator: не найдены элементы интерфейса");
    return;
  }

  let firstOperand = null;
  let currentOp = null;
  let waitingForSecond = false;
  let justEvaluated = false;

  // Theme
  function setTheme(theme) {
    root.setAttribute("data-theme", theme);
    localStorage.setItem("church-theme", theme);
    if (themeToggle) {
      themeToggle.textContent = theme === "dark" ? "☀️ Светлая" : "🌙 Тёмная";
    }
  }

  const savedTheme = localStorage.getItem("church-theme") || "light";
  setTheme(savedTheme);

  if (themeToggle) {
    themeToggle.addEventListener("click", () => {
      const next = root.getAttribute("data-theme") === "dark" ? "light" : "dark";
      setTheme(next);
    });
  }

  // Buttons — делегирование на сетку (надёжнее, чем по одной кнопке)
  const grid = document.querySelector(".grid");
  if (grid) {
    grid.addEventListener("click", (e) => {
      const btn = e.target.closest("button[data-key]");
      if (!btn) return;
      e.preventDefault();
      onKey(btn.getAttribute("data-key"));
    });
  } else {
    document.querySelectorAll("button[data-key]").forEach((btn) => {
      btn.addEventListener("click", (e) => {
        e.preventDefault();
        onKey(btn.getAttribute("data-key"));
      });
    });
  }

  const refreshHist = document.getElementById("refreshHist");
  const clearHist = document.getElementById("clearHist");
  if (refreshHist) refreshHist.addEventListener("click", loadHistory);
  if (clearHist) {
    clearHist.addEventListener("click", async () => {
      if (!confirm("Очистить историю?")) return;
      try {
        await fetch("/api/history/clear", { method: "POST" });
        loadHistory();
      } catch (err) {
        statusEl.textContent = "Ошибка очистки: " + err.message;
      }
    });
  }

  const exportCsv = document.getElementById("exportCsv");
  if (exportCsv) {
    exportCsv.addEventListener("click", () => {
      window.location.href = "/api/history/export.csv";
    });
  }

  function onKey(key) {
    if (key == null) return;
    key = String(key);

    if (/^\d$/.test(key)) {
      if (justEvaluated || waitingForSecond || displayEl.textContent === "0") {
        displayEl.textContent = key;
        waitingForSecond = false;
        justEvaluated = false;
      } else {
        if (displayEl.textContent.length >= 6) {
          statusEl.textContent = "Слишком длинное число (макс. 6 цифр).";
          return;
        }
        displayEl.textContent += key;
      }
      updateChurchPreview();
      return;
    }

    if (key === "C") {
      displayEl.textContent = "0";
      expressionEl.textContent = "";
      churchEl.textContent = "Church: λf. λx. x";
      firstOperand = null;
      currentOp = null;
      waitingForSecond = false;
      justEvaluated = false;
      statusEl.textContent = "Очищено. Лимиты: деление/mod ≤ 200; степень b ≤ 12; ввод ≤ 1000.";
      return;
    }

    if (key === "⌫") {
      if (justEvaluated) {
        displayEl.textContent = "0";
        justEvaluated = false;
      } else {
        const cur = displayEl.textContent;
        displayEl.textContent = cur.length <= 1 ? "0" : cur.slice(0, -1);
      }
      updateChurchPreview();
      return;
    }

    if (["+", "-", "*", "/", "^", "mod"].includes(key)) {
      firstOperand = parseInt(displayEl.textContent, 10);
      currentOp = key;
      expressionEl.textContent = `${firstOperand} ${key === "*" ? "×" : key}`;
      waitingForSecond = true;
      justEvaluated = false;
      return;
    }

    if (key === "succ" || key === "pred") {
      // унарная операция — самостоятельное вычисление
      firstOperand = null;
      currentOp = null;
      waitingForSecond = false;
      doCalculate(parseInt(displayEl.textContent, 10), key, null);
      return;
    }

    if (key === "=") {
      if (firstOperand === null || currentOp === null) return;
      const b = parseInt(displayEl.textContent, 10);
      doCalculate(firstOperand, currentOp, b);
      firstOperand = null;
      currentOp = null;
      waitingForSecond = false;
      return;
    }

    if (key === "Info") {
      const n = parseInt(displayEl.textContent, 10);
      fetch(`/api/info/${n}`)
        .then((r) => r.json())
        .then((data) => {
          if (data.ok) {
            churchEl.textContent = `Church: ${data.church_lambda}`;
            const zeroTxt = data.is_zero ? "да" : "нет";
            statusEl.textContent = `Число ${n} → ${data.church_lambda} · ноль: ${zeroTxt}`;
          } else {
            statusEl.textContent = data.error || "Ошибка";
          }
        })
        .catch((err) => {
          statusEl.textContent = "Ошибка сети: " + err.message;
        });
      return;
    }
  }

  async function doCalculate(a, op, b) {
    statusEl.textContent = "Вычисление через Church-термы…";
    try {
      const res = await fetch("/api/calculate", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ a, op, b }),
      });
      const data = await res.json();
      if (!data.ok) {
        statusEl.textContent = data.error || "Ошибка";
        return;
      }
      displayEl.textContent = String(data.result);
      expressionEl.textContent = `${data.expression} =`;
      churchEl.textContent = `Church: ${data.church}`;
      let extra = "";
      if (data.remainder !== null && data.remainder !== undefined) {
        extra = ` · остаток: ${data.remainder}`;
      }
      statusEl.textContent = `Результат: ${data.result}${extra} · ${data.duration_ms} мс`;
      justEvaluated = true;
      firstOperand = null;
      currentOp = null;
      waitingForSecond = false;
      loadHistory();
    } catch (e) {
      statusEl.textContent = "Ошибка сети: " + e.message;
    }
  }

  function updateChurchPreview() {
    const n = parseInt(displayEl.textContent, 10);
    if (isNaN(n) || n < 0) return;
    fetch(`/api/info/${n}`)
      .then((r) => r.json())
      .then((data) => {
        if (data.ok) churchEl.textContent = `Church: ${data.church_lambda}`;
      })
      .catch(() => {});
  }

  async function loadHistory() {
    if (!historyList) return;
    try {
      const res = await fetch("/api/history?limit=20");
      const data = await res.json();
      if (!data.ok) return;
      historyList.innerHTML = data.items
        .map(
          (item) => `
        <div class="hist-item">
          <span class="hist-expr">${escapeHtml(item.expression)}</span>
          <span class="hist-result">= ${item.result}</span>
        </div>`
        )
        .join("");
    } catch (_) {}
  }

  function escapeHtml(s) {
    return String(s)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;");
  }

  // Клавиатура
  document.addEventListener("keydown", (e) => {
    if (e.target && (e.target.tagName === "INPUT" || e.target.tagName === "TEXTAREA")) {
      return;
    }
    const k = e.key;
    if (/^[0-9]$/.test(k)) {
      e.preventDefault();
      onKey(k);
      return;
    }
    const map = {
      "+": "+",
      "-": "-",
      "*": "*",
      "/": "/",
      "^": "^",
      "%": "mod",
      Enter: "=",
      "=": "=",
      Backspace: "⌫",
      Delete: "C",
      Escape: "C",
    };
    if (map[k]) {
      e.preventDefault();
      onKey(map[k]);
      return;
    }
    if (k === "s" || k === "S") {
      e.preventDefault();
      onKey("succ");
      return;
    }
    if (k === "p" || k === "P") {
      e.preventDefault();
      onKey("pred");
      return;
    }
    if (k === "i" || k === "I") {
      e.preventDefault();
      onKey("Info");
    }
  });

  loadHistory();
})();
