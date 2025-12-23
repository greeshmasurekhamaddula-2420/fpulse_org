const API_URL = "https://fpulse.onrender.com/check-text";
// const API_URL = "http://127.0.0.1:8000/check-text"; // Localhost for testing

async function checkNews() {
    const inputField = document.getElementById("newsInput");
    const resultContainer = document.getElementById("result");
    const btn = document.getElementById("checkBtn");
    const btnText = btn.querySelector(".btn-text");
    const btnIcon = btn.querySelector(".btn-icon");

    const text = inputField.value.trim();

    if (!text) {
        inputField.focus();
        inputField.style.borderColor = "#ef4444";
        setTimeout(() => inputField.style.borderColor = "", 1500);
        return;
    }

    // Set Loading State
    btn.disabled = true;
    btnText.textContent = "Analyzing...";
    btnIcon.innerHTML = '<div class="spinner"></div>';
    resultContainer.classList.add("hidden");
    resultContainer.classList.remove("show");

    try {
        const response = await fetch(API_URL, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ text: text })
        });

        if (!response.ok) throw new Error("Server Error");

        const data = await response.json();
        renderResult(data);

    } catch (error) {
        console.error("Error:", error);
        resultContainer.innerHTML = `<p style="color: var(--danger)">⚠️ Error connecting to analysis server. Please ensure backend is running.</p>`;
        resultContainer.classList.remove("hidden");
        resultContainer.classList.add("show");
    } finally {
        // Reset Button
        btn.disabled = false;
        btnText.textContent = "Check Authenticity";
        btnIcon.innerHTML = `<i class="fa-solid fa-magnifying-glass-chart"></i>`;
    }
}

function renderResult(data) {
    const resultContainer = document.getElementById("result");

    // map status to css class
    let statusClass = "status-unverified";
    let statusIcon = "fa-circle-question";

    const statusLower = data.status.toLowerCase();

    if (statusLower.includes("true") || statusLower.includes("verified")) {
        statusClass = "status-true";
        statusIcon = "fa-circle-check";
    } else if (statusLower.includes("fake") || statusLower.includes("false")) {
        statusClass = "status-false";
        statusIcon = "fa-circle-xmark";
    } else if (statusLower.includes("misleading") || statusLower.includes("suspicious")) {
        statusClass = "status-misleading";
        statusIcon = "fa-triangle-exclamation";
    }

    // Format fallacies
    const fallaciesHtml = data.fallacies && data.fallacies.length > 0
        ? data.fallacies.map(f => `<span class="fallacy-tag">${f}</span>`).join(" ")
        : "<span style='color: var(--text-secondary); font-size: 0.8rem;'>None Detected</span>";

    const html = `
        <div class="result-header">
            <span class="status-badge ${statusClass}">
                <i class="fa-solid ${statusIcon}"></i> ${data.status}
            </span>
            <span class="confidence-meter">
                <i class="fa-solid fa-chart-pie"></i> ${data.confidence}% Confidence
            </span>
        </div>
        
        <div class="analysis-grid">
            <div class="analysis-item">
                <span class="analysis-label">Bias</span>
                <span class="analysis-value">${data.bias || "Unknown"}</span>
            </div>
            <div class="analysis-item">
                <span class="analysis-label">Sentiment</span>
                <span class="analysis-value">${data.sentiment || "Unknown"}</span>
            </div>
        </div>

        <div style="margin-bottom: 15px;">
             <span class="analysis-label">Logical Fallacies:</span><br>
             ${fallaciesHtml}
        </div>

        <p class="result-text">
            ${data.explanation || "Analysis complete. See source for details."}
        </p>

        <div class="result-footer">
            <a href="${data.source_url}" target="_blank" class="source-link">
                <i class="fa-solid fa-arrow-up-right-from-square"></i> Read Source (${data.source})
            </a>
        </div>
    `;

    resultContainer.innerHTML = html;
    resultContainer.classList.remove("hidden");
    // Trigger reflow for animation
    void resultContainer.offsetWidth;
    resultContainer.classList.add("show");
}
