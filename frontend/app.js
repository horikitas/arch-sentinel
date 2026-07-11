const form = document.getElementById("review-form");
const diagramText = document.getElementById("diagram-text");
const contextInput = document.getElementById("context");
const imageInput = document.getElementById("diagram-image");
const uploadLabel = document.getElementById("upload-label");
const imagePreview = document.getElementById("image-preview");
const reviewType = document.getElementById("review-type");
const reviewDepth = document.getElementById("review-depth");
const useLlmValidator = document.getElementById("use-llm-validator");
const submitBtn = document.getElementById("submit-btn");
const clearBtn = document.getElementById("clear-btn");
const statusEl = document.getElementById("status");
const resultsBody = document.getElementById("results-body");
const uploadZone = document.querySelector(".upload");

let selectedImage = null;

function setStatus(message) {
  statusEl.textContent = message;
}

function fileToBase64(file) {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => {
      const result = String(reader.result || "");
      const comma = result.indexOf(",");
      resolve(comma >= 0 ? result.slice(comma + 1) : result);
    };
    reader.onerror = () => reject(new Error("Failed to read image file."));
    reader.readAsDataURL(file);
  });
}

function showImagePreview(file) {
  const url = URL.createObjectURL(file);
  imagePreview.innerHTML = `<img src="${url}" alt="Selected architecture diagram" />`;
  imagePreview.classList.remove("hidden");
  uploadLabel.textContent = file.name;
}

function clearImage() {
  selectedImage = null;
  imageInput.value = "";
  imagePreview.classList.add("hidden");
  imagePreview.innerHTML = "";
  uploadLabel.textContent = "Choose an image or drop it here";
}

async function handleImageFile(file) {
  if (!file) {
    clearImage();
    return;
  }
  if (!file.type.startsWith("image/")) {
    setStatus("Please choose an image file.");
    return;
  }
  selectedImage = {
    base64: await fileToBase64(file),
    mediaType: file.type || "image/png",
    name: file.name,
  };
  showImagePreview(file);
}

imageInput.addEventListener("change", async (event) => {
  const file = event.target.files?.[0];
  await handleImageFile(file);
});

["dragenter", "dragover"].forEach((eventName) => {
  uploadZone.addEventListener(eventName, (event) => {
    event.preventDefault();
    uploadZone.classList.add("dragover");
  });
});

["dragleave", "drop"].forEach((eventName) => {
  uploadZone.addEventListener(eventName, (event) => {
    event.preventDefault();
    uploadZone.classList.remove("dragover");
  });
});

uploadZone.addEventListener("drop", async (event) => {
  const file = event.dataTransfer?.files?.[0];
  await handleImageFile(file);
});

clearBtn.addEventListener("click", () => {
  form.reset();
  clearImage();
  resultsBody.innerHTML =
    '<p class="empty">Submit a diagram to see scores, findings, and recommendations.</p>';
  setStatus("Waiting for a review.");
});

function escapeHtml(value) {
  return String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

function renderFindings(findings) {
  if (!findings?.length) {
    return `<p class="empty">No findings returned.</p>`;
  }

  return `
    <div class="findings">
      ${findings
        .map(
          (finding) => `
        <article class="finding">
          <div class="finding-top">
            <span class="badge ${escapeHtml(finding.severity)}">${escapeHtml(finding.severity)}</span>
            <span class="chip">${escapeHtml(finding.category)}</span>
          </div>
          <h3>${escapeHtml(finding.issue)}</h3>
          <p><strong>Impact:</strong> ${escapeHtml(finding.impact)}</p>
          <p><strong>Recommendation:</strong> ${escapeHtml(finding.recommendation)}</p>
        </article>
      `
        )
        .join("")}
    </div>
  `;
}

function renderSingleResult(data) {
  return `
    <div class="score-block">
      <div class="score">${escapeHtml(data.score)}</div>
      <div>
        <div class="meta">
          <span class="chip">${escapeHtml(data.agent || "agent")}</span>
        </div>
        <p class="summary">${escapeHtml(data.summary || "")}</p>
      </div>
    </div>
    ${renderFindings(data.findings || [])}
  `;
}

function renderFullResult(data) {
  const agents = (data.agents_run || []).map(
    (name) => `<span class="chip">${escapeHtml(name)}</span>`
  );
  const validation = data.validation
    ? `<span class="chip">validation score ${escapeHtml(data.validation.score)}</span>`
    : "";
  const imageParsed = data.image_parsed
    ? `<span class="chip">image parsed</span>`
    : "";

  return `
    <div class="score-block">
      <div class="score">${escapeHtml(data.overall_score)}</div>
      <div>
        <div class="meta">${agents.join("")}${validation}${imageParsed}</div>
        <p class="summary">${escapeHtml(data.summary || "")}</p>
      </div>
    </div>
    ${renderFindings(data.findings || [])}
  `;
}

function renderError(payload) {
  if (payload?.detail?.validation) {
    const reasons = (payload.detail.validation.reasons || [])
      .map((reason) => `<li>${escapeHtml(reason)}</li>`)
      .join("");
    return `
      <div class="error">
        <strong>${escapeHtml(payload.detail.message || "Validation failed")}</strong>
        <p>Validation score: ${escapeHtml(payload.detail.validation.score)}</p>
        <ul>${reasons}</ul>
      </div>
    `;
  }

  const message =
    typeof payload?.detail === "string"
      ? payload.detail
      : payload?.detail
        ? JSON.stringify(payload.detail)
        : payload?.message || "Request failed.";

  return `<div class="error">${escapeHtml(message)}</div>`;
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();

  const text = diagramText.value.trim();
  if (!text && !selectedImage) {
    setStatus("Add diagram text and/or an image.");
    resultsBody.innerHTML =
      '<div class="error">Provide diagram text and/or upload an architecture image.</div>';
    return;
  }

  const endpoint = `/api/v1/reviews/${reviewType.value}`;
  const body = {
    review_depth: reviewDepth.value,
    use_llm_validator: useLlmValidator.checked,
  };

  if (text) body.diagram_text = text;
  if (contextInput.value.trim()) body.context = contextInput.value.trim();
  if (selectedImage) {
    body.diagram_image_base64 = selectedImage.base64;
    body.diagram_image_media_type = selectedImage.mediaType;
  }

  submitBtn.disabled = true;
  setStatus("Running review...");
  resultsBody.innerHTML = '<p class="empty">Calling Arch Sentinel API...</p>';

  try {
    const response = await fetch(endpoint, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });

    const data = await response.json();
    if (!response.ok) {
      setStatus(`Failed (${response.status})`);
      resultsBody.innerHTML = renderError(data);
      return;
    }

    setStatus(`Completed via ${endpoint}`);
    resultsBody.innerHTML =
      reviewType.value === "full" ? renderFullResult(data) : renderSingleResult(data);
  } catch (error) {
    setStatus("Request failed");
    resultsBody.innerHTML = `<div class="error">${escapeHtml(error.message)}</div>`;
  } finally {
    submitBtn.disabled = false;
  }
});
