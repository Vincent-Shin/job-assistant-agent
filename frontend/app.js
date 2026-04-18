function getBaseUrl() {
  return document.getElementById("baseUrl").value.trim().replace(/\/$/, "");
}

function getApiKey() {
  return document.getElementById("apiKey").value.trim();
}

function toLines(value) {
  return value
    .split("\n")
    .map((x) => x.trim())
    .filter(Boolean);
}

function toCsv(value) {
  return value
    .split(",")
    .map((x) => x.trim())
    .filter(Boolean);
}

function userProfilePayload() {
  return {
    name: document.getElementById("name").value.trim(),
    email: document.getElementById("email").value.trim(),
    phone: document.getElementById("phone").value.trim() || null,
    location: document.getElementById("location").value.trim() || null,
    work_history: toLines(document.getElementById("workHistory").value),
    education: toLines(document.getElementById("education").value),
    skills: toCsv(document.getElementById("skills").value),
  };
}

async function apiRequest(path, method = "GET", body = null) {
  const headers = { "Content-Type": "application/json" };
  const key = getApiKey();
  if (key) headers["x-api-key"] = key;

  const response = await fetch(`${getBaseUrl()}${path}`, {
    method,
    headers,
    body: body ? JSON.stringify(body) : null,
  });

  const text = await response.text();
  let parsed;
  try {
    parsed = JSON.parse(text);
  } catch {
    parsed = text;
  }

  if (!response.ok) {
    throw new Error(`HTTP ${response.status}: ${JSON.stringify(parsed, null, 2)}`);
  }
  return parsed;
}

async function apiMultipartRequest(path, formData) {
  const headers = {};
  const key = getApiKey();
  if (key) headers["x-api-key"] = key;

  const response = await fetch(`${getBaseUrl()}${path}`, {
    method: "POST",
    headers,
    body: formData,
  });

  const text = await response.text();
  let parsed;
  try {
    parsed = JSON.parse(text);
  } catch {
    parsed = text;
  }

  if (!response.ok) {
    throw new Error(`HTTP ${response.status}: ${JSON.stringify(parsed, null, 2)}`);
  }
  return parsed;
}

function writeOutput(id, value) {
  document.getElementById(id).textContent = typeof value === "string" ? value : JSON.stringify(value, null, 2);
}

function bindEvents() {
  document.getElementById("btnHealth").addEventListener("click", async () => {
    try {
      const result = await apiRequest("/status");
      writeOutput("healthOutput", result);
    } catch (err) {
      writeOutput("healthOutput", String(err));
    }
  });

  document.getElementById("btnCreateUser").addEventListener("click", async () => {
    try {
      const result = await apiRequest("/api/users", "POST", userProfilePayload());
      writeOutput("userOutput", result);
      if (result.id) {
        document.getElementById("getUserId").value = result.id;
        document.getElementById("applicationUserId").value = result.id;
        document.getElementById("listApplicationsUserId").value = result.id;
      }
    } catch (err) {
      writeOutput("userOutput", String(err));
    }
  });

  document.getElementById("btnGetUser").addEventListener("click", async () => {
    try {
      const id = document.getElementById("getUserId").value.trim();
      const result = await apiRequest(`/api/users/${id}`);
      writeOutput("userOutput", result);
    } catch (err) {
      writeOutput("userOutput", String(err));
    }
  });

  document.getElementById("btnAutofill").addEventListener("click", async () => {
    try {
      const result = await apiRequest("/api/autofill/preview", "POST", { user_profile: userProfilePayload() });
      writeOutput("autofillOutput", result);
    } catch (err) {
      writeOutput("autofillOutput", String(err));
    }
  });

  document.getElementById("btnAnalyze").addEventListener("click", async () => {
    try {
      const payload = {
        resume_text: document.getElementById("resumeText").value.trim(),
      };
      const jdText = document.getElementById("jobDescriptionText").value.trim();
      const jobUrl = document.getElementById("jobUrlAnalyze").value.trim();
      if (jdText) payload.job_description_text = jdText;
      if (jobUrl) payload.job_url = jobUrl;
      const result = await apiRequest("/api/resume/analyze", "POST", payload);
      writeOutput("analyzeOutput", result);
    } catch (err) {
      writeOutput("analyzeOutput", String(err));
    }
  });

  document.getElementById("btnAnalyzeFile").addEventListener("click", async () => {
    try {
      const fileInput = document.getElementById("resumeFile");
      const file = fileInput.files && fileInput.files[0];
      if (!file) {
        throw new Error("Please choose a resume file first.");
      }
      const formData = new FormData();
      formData.append("resume_file", file);
      const jdText = document.getElementById("jobDescriptionTextFile").value.trim();
      const jobUrl = document.getElementById("jobUrlAnalyzeFile").value.trim();
      if (jdText) formData.append("job_description_text", jdText);
      if (jobUrl) formData.append("job_url", jobUrl);
      const result = await apiMultipartRequest("/api/resume/analyze/file", formData);
      writeOutput("analyzeFileOutput", result);
    } catch (err) {
      writeOutput("analyzeFileOutput", String(err));
    }
  });

  document.getElementById("btnGenerateAnswer").addEventListener("click", async () => {
    try {
      const payload = {
        question: document.getElementById("question").value.trim(),
        user_profile: userProfilePayload(),
      };
      const jdText = document.getElementById("answerJobText").value.trim();
      const jobUrl = document.getElementById("jobUrlAnswer").value.trim();
      if (jdText) payload.job_description_text = jdText;
      if (jobUrl) payload.job_url = jobUrl;
      const result = await apiRequest("/api/generate/answer", "POST", payload);
      writeOutput("answerOutput", result);
    } catch (err) {
      writeOutput("answerOutput", String(err));
    }
  });

  document.getElementById("btnCreateApplication").addEventListener("click", async () => {
    try {
      const payload = {
        user_id: Number(document.getElementById("applicationUserId").value),
        company: document.getElementById("company").value.trim(),
        role: document.getElementById("role").value.trim(),
        status: document.getElementById("status").value,
        job_url: document.getElementById("applicationJobUrl").value.trim() || null,
        notes: document.getElementById("notes").value.trim() || null,
      };
      const result = await apiRequest("/api/applications", "POST", payload);
      writeOutput("applicationOutput", result);
    } catch (err) {
      writeOutput("applicationOutput", String(err));
    }
  });

  document.getElementById("btnListApplications").addEventListener("click", async () => {
    try {
      const id = document.getElementById("listApplicationsUserId").value.trim();
      const result = await apiRequest(`/api/users/${id}/applications`);
      writeOutput("applicationOutput", result);
    } catch (err) {
      writeOutput("applicationOutput", String(err));
    }
  });
}

bindEvents();
