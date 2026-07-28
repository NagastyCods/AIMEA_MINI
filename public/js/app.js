import { icon, formatChatText, escapeHtml } from "./icons.js";

const SCREENS = ["home", "auth", "chat", "emergency", "dashboard", "admin", "contact"];
const NAV_LINKS = [
  { label: "Home", screen: "home" },
  { label: "AI Chat", screen: "chat" },
  { label: "Emergency", screen: "emergency", danger: true },
  { label: "Dashboard", screen: "dashboard" },
  { label: "Contact", screen: "contact" },
];

const PROTECTED_SCREENS = ["chat", "dashboard"];
const USER_SESSION_KEY = "aimea-user-session";
const AUTH_RETURN_KEY = "aimea-auth-return";

let platformSettings = {
  maintenanceMode: false,
  aiChatEnabled: true,
  emergencySosEnabled: true,
};

let currentScreen = "home";
let dark = localStorage.getItem("aimea-dark") === "true";
let mobileOpen = false;

const mainEl = document.getElementById("app-main");
const footerEl = document.getElementById("site-footer");
const mobileMenuEl = document.getElementById("mobile-menu");

function showPopup({ type = "info", title, message, buttonText = "OK" }) {
  const existing = document.querySelector(".aimea-popup-backdrop");
  if (existing) existing.remove();

  return new Promise((resolve) => {
    const icons = { success: "✓", error: "!", info: "i" };
    const overlay = document.createElement("div");
    overlay.className = "aimea-popup-backdrop";
    overlay.setAttribute("role", "dialog");
    overlay.setAttribute("aria-modal", "true");
    overlay.setAttribute("aria-labelledby", "aimea-popup-title");
    overlay.innerHTML = `
      <div class="aimea-popup aimea-popup-${type}">
        <div class="aimea-popup-icon" aria-hidden="true">${icons[type] || icons.info}</div>
        <h2 id="aimea-popup-title" class="aimea-popup-title">${escapeHtml(title)}</h2>
        <p class="aimea-popup-message">${escapeHtml(message)}</p>
        <button type="button" class="aimea-popup-close">${escapeHtml(buttonText)}</button>
      </div>`;

    const close = () => {
      document.removeEventListener("keydown", onKeydown);
      overlay.remove();
      resolve();
    };
    const onKeydown = (event) => {
      if (event.key === "Escape" || event.key === "Enter") close();
    };

    overlay.querySelector(".aimea-popup-close").addEventListener("click", close);
    overlay.addEventListener("click", (event) => {
      if (event.target === overlay) close();
    });
    document.addEventListener("keydown", onKeydown);
    document.body.appendChild(overlay);
    overlay.querySelector(".aimea-popup-close").focus();
  });
}

function showInvalidResponse(message, title = "Invalid response") {
  return showPopup({ type: "error", title, message });
}

function getSession() {
  try {
    const raw = localStorage.getItem(USER_SESSION_KEY);
    if (!raw) return null;
    const parsed = JSON.parse(raw);
    if (!parsed?.token || !parsed?.user?.email) return null;
    return parsed;
  } catch {
    return null;
  }
}

function setSession(token, user) {
  localStorage.setItem(USER_SESSION_KEY, JSON.stringify({ token, user }));
}

function clearSession() {
  localStorage.removeItem(USER_SESSION_KEY);
}

function isSignedIn() {
  return Boolean(getSession()?.token);
}

function getAuthHeaders(extra = {}) {
  const token = getSession()?.token;
  return {
    ...extra,
    ...(token ? { Authorization: `Bearer ${token}` } : {}),
  };
}

async function loadPlatformSettings() {
  try {
    const res = await fetch("/api/admin/settings/public");
    if (res.ok) platformSettings = await res.json();
  } catch {
    /* keep cached defaults */
  }
  const banner = document.getElementById("maintenance-banner");
  if (banner) banner.classList.toggle("page-hidden", !platformSettings.maintenanceMode);
}

function relativeTime(iso) {
  try {
    const diff = Date.now() - new Date(iso).getTime();
    const mins = Math.floor(diff / 60000);
    if (mins < 1) return "Just now";
    if (mins < 60) return `${mins} min ago`;
    const hrs = Math.floor(mins / 60);
    if (hrs < 48) return `${hrs}h ago`;
    return new Date(iso).toLocaleDateString();
  } catch {
    return iso;
  }
}

async function validateSession() {
  const session = getSession();
  if (!session?.token) return false;
  try {
    const res = await fetch("/api/auth/me", { headers: getAuthHeaders() });
    if (!res.ok) {
      clearSession();
      return false;
    }
    const data = await res.json();
    setSession(data.token || session.token, data.user);
    return true;
  } catch {
    return isSignedIn();
  }
}

function updateNavAuthActions() {
  const container = document.getElementById("nav-auth-actions");
  const signInBtn = document.getElementById("nav-sign-in-btn");
  if (!container) return;

  container.querySelectorAll(".nav-user-extra").forEach((el) => el.remove());

  const session = getSession();
  if (session?.user) {
    if (signInBtn) signInBtn.classList.add("page-hidden");
    const wrap = document.createElement("div");
    wrap.className = "nav-user-extra hidden md:flex items-center gap-2";
    wrap.innerHTML = `
      <span class="text-sm text-gray-600 dark:text-gray-400 max-w-[120px] truncate" title="${escapeHtml(session.user.email)}">Hi, ${escapeHtml(session.user.username || session.user.email.split("@")[0])}</span>
      <button type="button" data-nav="dashboard" class="px-3 py-2 text-sm font-medium text-[#0078FF] hover:bg-[#EEF4FF] dark:hover:bg-[#0078FF]/20 rounded-xl">Dashboard</button>
      <button type="button" id="nav-user-logout" class="px-3 py-2 text-sm font-medium text-gray-600 dark:text-gray-400 hover:bg-gray-100 dark:hover:bg-gray-800 rounded-xl">Logout</button>
    `;
    container.insertBefore(wrap, container.firstChild);
  } else if (signInBtn) {
    signInBtn.classList.remove("page-hidden");
  }
}

function applyTheme() {
  document.documentElement.classList.toggle("dark", dark);
  const toggle = document.getElementById("theme-toggle");
  if (toggle) toggle.innerHTML = dark ? icon("sun", 16) : icon("moon", 16);
}

function navLinkClass(link, active) {
  if (link.admin) {
    return active
      ? "px-4 py-2 rounded-xl text-sm font-medium bg-[#1a1a2e] text-white dark:bg-white dark:text-[#1a1a2e]"
      : "px-4 py-2 rounded-xl text-sm font-medium text-gray-600 dark:text-gray-400 hover:bg-gray-100 dark:hover:bg-gray-800/60";
  }
  if (link.danger) {
    return active
      ? "px-4 py-2 rounded-xl text-sm font-medium nav-link-danger-active shadow-sm"
      : "px-4 py-2 rounded-xl text-sm font-medium text-[#FF4757] hover:bg-red-50 dark:hover:bg-red-900/20";
  }
  return active
    ? "px-4 py-2 rounded-xl text-sm font-medium nav-link-active"
    : "px-4 py-2 rounded-xl text-sm font-medium text-gray-600 dark:text-gray-400 hover:bg-gray-50 dark:hover:bg-gray-800/60";
}

function buildNav() {
  document.getElementById("nav-logo-icon").innerHTML = icon("shield", 16, "text-white");
  document.getElementById("footer-logo-icon").innerHTML = icon("shield", 18, "text-white");
  document.getElementById("footer-phone-icon").innerHTML = icon("phone", 13);
  document.getElementById("footer-email-icon").innerHTML = icon("email", 13);
  document.getElementById("footer-pin-icon").innerHTML = icon("mapPin", 11);

  const desktop = document.getElementById("nav-desktop");
  desktop.innerHTML = NAV_LINKS.map(
    (l) =>
      `<button type="button" data-nav="${l.screen}" class="nav-desktop-link ${navLinkClass(l, l.screen === currentScreen)}">${l.label}</button>`,
  ).join("");

  const footerLinks = document.getElementById("footer-links");
  footerLinks.innerHTML = [
    { label: "Home", screen: "home" },
    { label: "AI Chat Assistant", screen: "chat" },
    { label: "Emergency SOS", screen: "emergency" },
    { label: "Dashboard", screen: "dashboard" },
    { label: "Contact", screen: "contact" },
  ]
    .map(
      (l) =>
        `<li><button type="button" data-nav="${l.screen}" class="text-sm text-gray-400 hover:text-white transition-colors">${l.label}</button></li>`,
    )
    .join("");

  updateMobileMenu();
  updateNavAuthActions();
  document.getElementById("mobile-menu-btn").innerHTML = mobileOpen
    ? icon("x", 18)
    : icon("menu", 18);
}

function updateMobileMenu() {
  if (!mobileOpen) {
    mobileMenuEl.classList.add("page-hidden");
    return;
  }
  mobileMenuEl.classList.remove("page-hidden");
  mobileMenuEl.innerHTML =
    NAV_LINKS.map(
      (l) =>
        `<button type="button" data-nav="${l.screen}" class="w-full text-left px-4 py-2.5 rounded-xl text-sm font-medium ${l.danger ? "text-[#FF4757]" : "text-gray-700 dark:text-gray-300"}">${l.label}</button>`,
    ).join("") +
    (isSignedIn()
      ? `<button type="button" id="mobile-user-logout" class="w-full px-4 py-2.5 bg-gray-100 dark:bg-gray-800 text-gray-700 dark:text-gray-300 rounded-xl text-sm font-semibold mt-2">Logout</button>`
      : `<button type="button" data-nav="auth" class="w-full px-4 py-2.5 bg-[#0078FF] text-white rounded-xl text-sm font-semibold mt-2">Sign In</button>`);
}

function updateNavActive() {
  document.querySelectorAll(".nav-desktop-link").forEach((btn) => {
    const s = btn.getAttribute("data-nav");
    const link = NAV_LINKS.find((l) => l.screen === s);
    if (link) btn.className = `nav-desktop-link ${navLinkClass(link, s === currentScreen)}`;
  });
  footerEl.classList.toggle("page-hidden", currentScreen === "auth" || currentScreen === "admin");
}

function readRouteScreen() {
  const path = location.pathname.replace(/\/+$/, "") || "/";
  if (path === "/admin") return "admin";
  const hash = location.hash.replace("#", "").trim();
  if (hash === "admin") return "admin";
  if (hash && SCREENS.includes(hash)) return hash;
  return "home";
}

function applyRouteUrl(screen) {
  if (screen === "admin") {
    history.replaceState({ screen: "admin" }, "", "/admin");
    return;
  }
  if (screen === "home") {
    history.replaceState({ screen: "home" }, "", "/");
    return;
  }
  history.replaceState({ screen }, "", `/#${screen}`);
}

export function navigate(screen, options = {}) {
  if (!SCREENS.includes(screen)) return;
  if (PROTECTED_SCREENS.includes(screen) && !isSignedIn()) {
    sessionStorage.setItem(AUTH_RETURN_KEY, screen);
    screen = "auth";
  }
  currentScreen = screen;
  mobileOpen = false;
  if (!options.skipUrl) applyRouteUrl(screen);
  loadScreen(screen);
  updateNavActive();
  buildNav();
  window.scrollTo({ top: 0, behavior: "smooth" });
}

async function loadScreen(screen) {
  const file = screen === "home" ? "home" : screen;
  const res = await fetch(`/pages/${file}.html`);
  if (!res.ok) {
    mainEl.innerHTML = `<div class="p-12 text-center text-gray-500">Could not load this page (${res.status}).</div>`;
    return;
  }
  const html = await res.text();
  if (html.includes("<!DOCTYPE html") || html.includes('id="app-main"')) {
    mainEl.innerHTML = `<div class="p-12 text-center text-gray-500">Page failed to load. Refresh or try again.</div>`;
    console.error("Received SPA shell instead of page fragment for", file);
    return;
  }
  mainEl.innerHTML = html;
  const inits = {
    auth: initAuth,
    chat: initChat,
    emergency: initEmergency,
    dashboard: initDashboard,
    admin: initAdmin,
    contact: initContact,
  };
  inits[screen]?.();
}

function initAuth() {
  if (isSignedIn()) {
    navigate(sessionStorage.getItem(AUTH_RETURN_KEY) || "dashboard");
    return;
  }

  let mode = "login";
  const form = document.getElementById("auth-form");
  const success = document.getElementById("auth-success");
  const usernameWrap = document.getElementById("auth-username-wrap");
  const confirmWrap = document.getElementById("auth-confirm-wrap");
  const btnLogin = document.getElementById("auth-mode-login");
  const btnRegister = document.getElementById("auth-mode-register");
  const toggle = document.getElementById("auth-toggle-mode");

  function setMode(m) {
    mode = m;
    form.classList.remove("page-hidden");
    success.classList.add("page-hidden");
    usernameWrap?.classList.toggle("page-hidden", mode !== "register");
    confirmWrap?.classList.toggle("page-hidden", mode !== "register");
    document.getElementById("auth-forgot-wrap")?.classList.toggle("page-hidden", mode !== "login");
    document.getElementById("auth-register-terms")?.classList.toggle("page-hidden", mode !== "register");
    btnLogin.className =
      mode === "login"
        ? "flex-1 py-2.5 rounded-lg text-sm font-semibold bg-white dark:bg-[#272626] text-[#0078FF] shadow-sm"
        : "flex-1 py-2.5 rounded-lg text-sm font-semibold text-gray-500 dark:text-gray-400";
    btnRegister.className =
      mode === "register"
        ? "flex-1 py-2.5 rounded-lg text-sm font-semibold bg-white dark:bg-[#272626] text-[#0078FF] shadow-sm"
        : "flex-1 py-2.5 rounded-lg text-sm font-semibold text-gray-500 dark:text-gray-400";
    const label = document.getElementById("auth-toggle-label");
    if (label) label.textContent = mode === "login" ? "Don't have an account? " : "Already registered? ";
    if (toggle) toggle.textContent = mode === "login" ? "Create one" : "Sign in";
    const submit = document.getElementById("auth-submit");
    if (submit) submit.textContent = mode === "login" ? "Sign In to AIMEA" : "Create My Account";
  }

  btnLogin?.addEventListener("click", () => setMode("login"));
  btnRegister?.addEventListener("click", () => setMode("register"));
  toggle?.addEventListener("click", () => setMode(mode === "login" ? "register" : "login"));

  document.getElementById("auth-forgot-btn")?.addEventListener("click", async () => {
    await showPopup({
      type: "info",
      title: "Password assistance",
      message:
        "Password reset is not available yet. Use the Contact page or email help@aimea.ai for account help.",
      buttonText: "Open Contact",
    });
    navigate("contact");
  });

  form?.addEventListener("submit", async (e) => {
    e.preventDefault();
    const email = document.getElementById("auth-email").value;
    const password = document.getElementById("auth-password").value;
    const username = document.getElementById("auth-username")?.value || "";
    const confirm = document.getElementById("auth-confirm")?.value || "";
    const submit = document.getElementById("auth-submit");

    if (!email.trim() || !password) {
      await showInvalidResponse("Enter both your email address and password.", "Missing details");
      return;
    }
    if (!/^\S+@\S+\.\S+$/.test(email)) {
      await showInvalidResponse("Enter a valid email address.", "Invalid email");
      return;
    }
    if (mode === "register" && !username.trim()) {
      await showInvalidResponse("Choose a username to create your account.", "Username required");
      return;
    }
    if (mode === "register" && password.length < 8) {
      await showInvalidResponse(
        "Your password must contain at least 8 characters.",
        "Password too short",
      );
      return;
    }
    if (mode === "register" && password !== confirm) {
      await showInvalidResponse("The password confirmation does not match.", "Passwords do not match");
      return;
    }

    submit.disabled = true;

    const endpoint = mode === "login" ? "/api/auth/login" : "/api/auth/register";
    const body =
      mode === "login"
        ? { email, password }
        : { username, email, password, confirm };

    try {
      const res = await fetch(endpoint, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body),
      });
      const data = await res.json();
      if (!res.ok) {
        await showInvalidResponse(
          data.error || "Authentication failed. Check your details and try again.",
          mode === "login" ? "Sign-in failed" : "Registration failed",
        );
        submit.disabled = false;
        return;
      }
      form.classList.add("page-hidden");
      success.classList.remove("page-hidden");
      const successTitle = document.getElementById("auth-success-title");
      if (successTitle) {
        successTitle.textContent = mode === "login" ? "Welcome back!" : "Account created!";
      }
      setSession(data.token, data.user);
      buildNav();
      const returnTo = sessionStorage.getItem(AUTH_RETURN_KEY) || "dashboard";
      sessionStorage.removeItem(AUTH_RETURN_KEY);
      await showPopup({
        type: "success",
        title: mode === "login" ? "Sign-in successful" : "Account created",
        message:
          mode === "login"
            ? `Welcome back, ${data.user?.username || data.user?.email || "user"}.`
            : "Your AIMEA account was created successfully.",
        buttonText: "Continue",
      });
      navigate(returnTo);
    } catch {
      await showInvalidResponse(
        "The server could not be reached. Check your connection and try again.",
        "Connection error",
      );
      submit.disabled = false;
    }
  });

  setMode("login");
}

function initChat() {
  if (!isSignedIn()) {
    navigate("auth");
    return;
  }

  const messagesEl = document.getElementById("chat-messages");
  const loadingEl = document.getElementById("chat-loading");
  const input = document.getElementById("chat-input");
  const sendBtn = document.getElementById("chat-send");
  const fileInput = document.getElementById("chat-file");
  const preview = document.getElementById("chat-upload-preview");
  const dropzone = document.getElementById("chat-compose-dropzone");
  let uploadData = null;
  let uploadName = "";
  const chatHistory = [];
  const supportedImageTypes = new Set(["image/jpeg", "image/png", "image/webp", "image/gif"]);
  const maxSourceBytes = 12 * 1024 * 1024;
  // Keep the JSON request below Vercel's serverless body-size limit.
  const maxEncodedChars = 3_000_000;

  loadPlatformSettings().then(() => {
    if (!platformSettings.aiChatEnabled) {
      appendMessage(
        "ai",
        "AI chat is temporarily disabled by the administrator. Call **911** for emergencies.",
        new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }),
      );
      input?.setAttribute("disabled", "true");
      sendBtn?.setAttribute("disabled", "true");
    }
  });

  function scrollBottom() {
    messagesEl.scrollTop = messagesEl.scrollHeight;
  }

  function appendMessage(role, text, time, image) {
    const wrap = document.createElement("div");
    wrap.className = `flex gap-3 ${role === "user" ? "flex-row-reverse" : ""}`;
    const avatar =
      role === "ai"
        ? `<div class="w-8 h-8 rounded-xl bg-gradient-to-br from-[#0078FF] to-[#0D47A1] flex items-center justify-center text-white">${icon("shield", 14)}</div>`
        : `<div class="w-8 h-8 rounded-xl bg-gray-100 dark:bg-gray-700 flex items-center justify-center">${icon("user", 14, "text-gray-500")}</div>`;
    const img = image
      ? `<div class="rounded-2xl overflow-hidden mb-1 max-w-[200px]"><img src="${image}" alt="Upload" class="w-full h-auto"/></div>`
      : "";
    const bubble =
      role === "user"
        ? "bg-[#0078FF] text-white rounded-tr-sm"
        : "bg-[#F0F4FF] dark:bg-[#1D1F29] text-gray-800 dark:text-gray-200 rounded-tl-sm border border-blue-100 dark:border-gray-700";
    wrap.innerHTML = `${avatar}<div class="max-w-[80%] flex flex-col gap-1 ${role === "user" ? "items-end" : "items-start"}">${img}<div class="px-4 py-3 rounded-2xl text-sm leading-relaxed ${bubble}">${formatChatText(text)}</div><p class="text-xs text-gray-400 px-1">${time}</p></div>`;
    messagesEl.insertBefore(wrap, loadingEl);
    scrollBottom();
  }

  function fileToDataUrl(file) {
    return new Promise((resolve, reject) => {
      const reader = new FileReader();
      reader.onload = () => resolve(String(reader.result || ""));
      reader.onerror = () => reject(new Error("Could not read image"));
      reader.readAsDataURL(file);
    });
  }

  function loadImage(dataUrl) {
    return new Promise((resolve, reject) => {
      const image = new Image();
      image.onload = () => resolve(image);
      image.onerror = () => reject(new Error("Invalid image"));
      image.src = dataUrl;
    });
  }

  async function prepareImage(file) {
    if (!supportedImageTypes.has(file.type)) {
      throw new Error("Choose a JPG, PNG, WebP, or GIF image.");
    }
    if (file.size > maxSourceBytes) {
      throw new Error("The selected image is too large. Choose an image under 12 MB.");
    }

    const originalData = await fileToDataUrl(file);
    const image = await loadImage(originalData);
    const maxDimension = 1600;
    const scale = Math.min(1, maxDimension / Math.max(image.naturalWidth, image.naturalHeight));
    const canvas = document.createElement("canvas");
    canvas.width = Math.max(1, Math.round(image.naturalWidth * scale));
    canvas.height = Math.max(1, Math.round(image.naturalHeight * scale));
    const context = canvas.getContext("2d");
    if (!context) throw new Error("Image processing is not supported in this browser.");
    context.drawImage(image, 0, 0, canvas.width, canvas.height);

    let quality = 0.88;
    let dataUrl = canvas.toDataURL("image/jpeg", quality);
    while (dataUrl.length > maxEncodedChars && quality > 0.5) {
      quality -= 0.08;
      dataUrl = canvas.toDataURL("image/jpeg", quality);
    }
    if (dataUrl.length > maxEncodedChars) {
      throw new Error("The image could not be reduced enough. Choose a smaller image.");
    }
    return dataUrl;
  }

  async function selectImage(file) {
    if (!file) return;
    try {
      const trigger = document.getElementById("chat-file-trigger");
      trigger?.setAttribute("disabled", "true");
      uploadData = await prepareImage(file);
      uploadName = file.name || "Injury photo";
      const consent = document.getElementById("chat-image-consent");
      if (consent) consent.checked = false;
      const img = document.getElementById("chat-upload-preview-img");
      const name = document.getElementById("chat-upload-name");
      const size = document.getElementById("chat-upload-size");
      if (img) img.src = uploadData;
      if (name) name.textContent = uploadName;
      if (size) size.textContent = `${Math.max(1, Math.round(uploadData.length / 1024))} KB · Ready to analyze`;
      preview?.classList.remove("page-hidden");
    } catch (error) {
      uploadData = null;
      uploadName = "";
      if (fileInput) fileInput.value = "";
      await showInvalidResponse(error.message || "Could not process this image.", "Invalid image");
    } finally {
      document.getElementById("chat-file-trigger")?.removeAttribute("disabled");
    }
  }

  async function send(text) {
    const userText = text.trim();
    if (!userText && !uploadData) return;
    if (uploadData && !document.getElementById("chat-image-consent")?.checked) {
      await showInvalidResponse(
        "Confirm that you consent to secure admin review before sending this image.",
        "Consent required",
      );
      return;
    }
    const messageForApi = uploadData
      ? userText
        ? `${userText}\n\n[User attached an injury photo for context.]`
        : "[User attached an injury photo. Please ask what symptoms or injuries they see and give general first-aid guidance.]"
      : userText;
    const now = new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
    const imageForApi = uploadData;
    appendMessage("user", userText || "Image attached", now, uploadData);
    input.value = "";
    uploadData = null;
    uploadName = "";
    if (fileInput) fileInput.value = "";
    const consent = document.getElementById("chat-image-consent");
    if (consent) consent.checked = false;
    preview?.classList.add("page-hidden");
    loadingEl?.classList.remove("page-hidden");
    if (sendBtn) sendBtn.disabled = true;
    scrollBottom();

    try {
      const res = await fetch("/api/chat", {
        method: "POST",
        headers: getAuthHeaders({ "Content-Type": "application/json" }),
        body: JSON.stringify({
          message: messageForApi,
          history: chatHistory,
          ...(imageForApi ? { imageDataUrl: imageForApi } : {}),
        }),
      });
      const data = await res.json();
      loadingEl?.classList.add("page-hidden");
      if (res.status === 401) {
        clearSession();
        buildNav();
        appendMessage("ai", "Your session expired. Please **sign in** again to use AI chat.", now);
        setTimeout(() => navigate("auth"), 1500);
        return;
      }
      const replyText =
        data.reply ||
        data.error ||
        "Sorry, I could not generate a response. Call 911 for emergencies.";
      chatHistory.push({ role: "user", content: messageForApi });
      chatHistory.push({ role: "assistant", content: replyText });
      if (chatHistory.length > 24) chatHistory.splice(0, chatHistory.length - 24);
      appendMessage("ai", replyText, data.time || now);
    } catch {
      loadingEl?.classList.add("page-hidden");
      appendMessage("ai", "Sorry, I could not reach the server. Call 911 for emergencies.", now);
    } finally {
      if (sendBtn && platformSettings.aiChatEnabled) sendBtn.disabled = false;
    }
  }

  document.querySelectorAll(".quick-prompt").forEach((btn) => {
    btn.addEventListener("click", () => send(btn.getAttribute("data-prompt") || ""));
  });
  sendBtn?.addEventListener("click", () => send(input.value));
  input?.addEventListener("keydown", (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      send(input.value);
    }
  });
  fileInput?.addEventListener("change", async () => {
    await selectImage(fileInput.files?.[0]);
  });
  document.getElementById("chat-upload-clear")?.addEventListener("click", () => {
    uploadData = null;
    uploadName = "";
    if (fileInput) fileInput.value = "";
    const consent = document.getElementById("chat-image-consent");
    if (consent) consent.checked = false;
    preview?.classList.add("page-hidden");
  });
  document.getElementById("chat-file-trigger")?.addEventListener("click", () => fileInput?.click());

  ["dragenter", "dragover"].forEach((eventName) => {
    dropzone?.addEventListener(eventName, (event) => {
      event.preventDefault();
      dropzone.classList.add("ring-2", "ring-[#0078FF]", "bg-blue-50", "dark:bg-blue-900/20");
    });
  });
  ["dragleave", "drop"].forEach((eventName) => {
    dropzone?.addEventListener(eventName, (event) => {
      event.preventDefault();
      dropzone.classList.remove(
        "ring-2",
        "ring-[#0078FF]",
        "bg-blue-50",
        "dark:bg-blue-900/20",
      );
    });
  });
  dropzone?.addEventListener("drop", async (event) => {
    const files = [...(event.dataTransfer?.files || [])];
    const image = files.find((file) => file.type.startsWith("image/"));
    if (!image) {
      await showInvalidResponse("Drop a JPG, PNG, WebP, or GIF image.", "Invalid file");
      return;
    }
    await selectImage(image);
  });
}

function initEmergency() {
  const SOS_DURATION = 3000;
  let sosState = "idle";
  let progress = 0;
  let intervalId = null;
  const checked = new Set();
  let radius = 10;
  let userLat = null;
  let userLon = null;
  let sosEnabled = true;

  loadPlatformSettings().then(() => {
    sosEnabled = platformSettings.emergencySosEnabled !== false;
    const disabledBanner = document.getElementById("emergency-sos-disabled");
    const sosControls = document.getElementById("emergency-sos-controls");
    disabledBanner?.classList.toggle("page-hidden", sosEnabled);
    sosControls?.classList.toggle("page-hidden", !sosEnabled);
    const ambulanceBtn = document.getElementById("ambulance-btn");
    if (ambulanceBtn && !sosEnabled) {
      ambulanceBtn.disabled = true;
      ambulanceBtn.classList.add("opacity-50", "cursor-not-allowed");
    }
  });

  function formatCoords(lat, lon) {
    const latH = lat >= 0 ? "N" : "S";
    const lonH = lon >= 0 ? "E" : "W";
    return `${Math.abs(lat).toFixed(4)}° ${latH}, ${Math.abs(lon).toFixed(4)}° ${lonH}`;
  }

  async function updateLocationDisplay(lat, lon, accuracy) {
    userLat = lat;
    userLon = lon;
    const addrEl = document.getElementById("location-address");
    const coordsEl = document.getElementById("location-coords");
    if (coordsEl) {
      const acc = accuracy != null ? ` · Accuracy: ±${Math.round(accuracy)}m` : "";
      coordsEl.textContent = `${formatCoords(lat, lon)}${acc}`;
    }
    if (addrEl) addrEl.textContent = "Looking up address…";
    try {
      const res = await fetch(`/api/location/reverse?lat=${encodeURIComponent(lat)}&lon=${encodeURIComponent(lon)}`);
      if (res.ok) {
        const data = await res.json();
        if (addrEl && data.label) addrEl.textContent = data.label;
      } else if (addrEl) {
        addrEl.textContent = "Location acquired";
      }
    } catch {
      if (addrEl) addrEl.textContent = "Location acquired (address lookup failed)";
    }
  }

  function startGeolocation() {
    const statusEl = document.getElementById("gps-status-text");
    if (!navigator.geolocation) {
      if (statusEl) statusEl.textContent = "GPS not supported";
      return;
    }
    navigator.geolocation.watchPosition(
      (pos) => updateLocationDisplay(pos.coords.latitude, pos.coords.longitude, pos.coords.accuracy),
      () => {
        if (statusEl) {
          statusEl.textContent = "GPS denied — hospital search uses server default area";
          statusEl.classList.remove("text-green-600", "dark:text-green-400");
          statusEl.classList.add("text-amber-600", "dark:text-amber-400");
        }
      },
      { enableHighAccuracy: true, maximumAge: 30000, timeout: 15000 },
    );
  }
  startGeolocation();

  function renderHospitalCard(h) {
    const phone = h.phone
      ? `<a href="tel:${escapeHtml(h.phone.replace(/\s/g, ""))}" class="inline-flex items-center gap-1 px-3 py-1.5 bg-[#0078FF] text-white rounded-xl text-xs font-semibold">Call</a>`
      : "";
    return `
      <div class="bg-white dark:bg-[#2E3042] border border-gray-100 dark:border-gray-700/60 rounded-2xl p-5">
        <div class="flex items-start justify-between gap-2 mb-2">
          <h3 class="font-heading font-semibold text-sm text-[#1a1a2e] dark:text-white">${escapeHtml(h.name)}</h3>
          <span class="text-xs px-2 py-0.5 rounded-full bg-blue-50 dark:bg-blue-900/20 text-[#0078FF] font-semibold shrink-0">${escapeHtml(h.distance)}</span>
        </div>
        <p class="text-xs text-gray-500">${escapeHtml(h.type)}</p>
        <p class="text-xs text-gray-500 mt-2">${escapeHtml(h.address)}</p>
        <p class="text-[10px] text-gray-400 mt-2">Data: OpenStreetMap</p>
        <div class="flex flex-wrap gap-2 mt-3">
          ${phone}
          <a href="${escapeHtml(h.directionsUrl)}" target="_blank" rel="noopener noreferrer" class="inline-flex px-3 py-1.5 bg-gray-100 dark:bg-gray-800 text-gray-700 dark:text-gray-300 rounded-xl text-xs font-semibold">Directions</a>
          <a href="${escapeHtml(h.mapUrl)}" target="_blank" rel="noopener noreferrer" class="inline-flex px-3 py-1.5 bg-green-100 dark:bg-green-900/30 text-[#28A745] rounded-xl text-xs font-semibold">View map</a>
        </div>
      </div>`;
  }

  const sosBtn = document.getElementById("sos-button");
  const ringProgress = document.getElementById("sos-ring-progress");
  const activePanel = document.getElementById("sos-active-panel");
  const statusText = document.getElementById("sos-status-text");
  const statusDot = document.getElementById("sos-status-dot");
  const R = 52;
  const circ = 2 * Math.PI * R;

  function updateRing() {
    if (ringProgress) {
      const dash = circ * (progress / 100);
      ringProgress.setAttribute("stroke-dasharray", `${dash} ${circ}`);
    }
  }

  function setSosState(state) {
    sosState = state;
    statusText.textContent = state === "active" ? "SOS ACTIVATED" : "Standby — Inactive";
    statusDot.className = `w-3 h-3 rounded-full mx-auto mb-2 ${state === "active" ? "bg-red-300 animate-pulse" : "bg-green-400 animate-pulse"}`;
    activePanel?.classList.toggle("page-hidden", state !== "active");
    sosBtn.className = `w-[136px] h-[136px] rounded-full flex flex-col items-center justify-center text-white font-heading select-none cursor-pointer transition-all active:scale-95 ${
      state === "active" ? "bg-[#28A745] sos-activated" : state === "holding" ? "bg-[#D32F2F] sos-pulsing" : "bg-[#FF4757] hover:bg-[#D32F2F]"
    }`;
    if (state === "active") {
      fetch("/api/emergency/sos", {
        method: "POST",
        headers: getAuthHeaders({ "Content-Type": "application/json" }),
        body: JSON.stringify({
          lat: userLat,
          lon: userLon,
          label: document.getElementById("location-address")?.textContent || null,
        }),
      }).catch(() => {});
      loadEmergencyHistory();
    }
  }

  function startHold() {
    if (sosState === "active" || !sosEnabled) return;
    setSosState("holding");
    progress = 0;
    intervalId = setInterval(() => {
      progress += 100 / (SOS_DURATION / 100);
      if (progress >= 100) {
        progress = 100;
        clearInterval(intervalId);
        setSosState("active");
      }
      updateRing();
    }, 100);
  }

  function cancelHold() {
    if (sosState === "active") return;
    clearInterval(intervalId);
    setSosState("idle");
    progress = 0;
    updateRing();
  }

  sosBtn?.addEventListener("pointerdown", startHold);
  sosBtn?.addEventListener("pointerup", cancelHold);
  sosBtn?.addEventListener("pointerleave", cancelHold);
  document.getElementById("sos-cancel")?.addEventListener("click", () => {
    setSosState("idle");
    progress = 0;
    updateRing();
  });

  document.getElementById("ambulance-btn")?.addEventListener("click", async (e) => {
    if (!sosEnabled) return;
    const btn = e.currentTarget;
    try {
      await fetch("/api/emergency/ambulance", {
        method: "POST",
        headers: getAuthHeaders({ "Content-Type": "application/json" }),
        body: JSON.stringify({ lat: userLat, lon: userLon }),
      });
    } catch {
      /* still show UI feedback */
    }
    btn.className =
      "flex items-center justify-center gap-2.5 py-3.5 rounded-2xl font-heading font-semibold text-sm bg-green-100 dark:bg-green-900/30 text-[#28A745]";
    btn.textContent = "Ambulance Requested";
    loadEmergencyHistory();
  });

  function updateSymptomAnalyzeBtn() {
    const btn = document.getElementById("symptom-analyze");
    if (btn) btn.disabled = checked.size === 0;
  }

  document.querySelectorAll(".symptom-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      const id = btn.getAttribute("data-symptom");
      if (checked.has(id)) checked.delete(id);
      else checked.add(id);
      btn.classList.toggle("border-2", checked.has(id));
      btn.classList.toggle("border-[#0078FF]", checked.has(id));
      updateSymptomAnalyzeBtn();
    });
  });

  document.getElementById("symptom-analyze")?.addEventListener("click", async () => {
    if (!checked.size || !sosEnabled) return;
    const result = document.getElementById("symptom-result");
    const resultBody = document.getElementById("symptom-result-body");
    const analyzeBtn = document.getElementById("symptom-analyze");
    if (analyzeBtn) {
      analyzeBtn.disabled = true;
      analyzeBtn.textContent = "Analyzing…";
    }
    try {
      const res = await fetch("/api/emergency/symptoms", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ symptoms: [...checked] }),
      });
      const data = await res.json();
      if (resultBody) {
        resultBody.innerHTML = formatChatText(data.reply || data.error || "Could not analyze symptoms.");
      }
      result?.classList.remove("page-hidden");
      loadEmergencyHistory();
    } catch {
      if (resultBody) resultBody.textContent = "Could not reach the server. Call 911 if this is urgent.";
      result?.classList.remove("page-hidden");
    } finally {
      if (analyzeBtn) {
        analyzeBtn.textContent = "Analyze Symptoms";
        updateSymptomAnalyzeBtn();
      }
    }
  });

  async function loadEmergencyHistory() {
    const list = document.getElementById("emergency-history-list");
    if (!list) return;
    try {
      const res = await fetch("/api/dashboard/overview", { headers: getAuthHeaders() });
      if (!res.ok) {
        list.innerHTML = `<p class="text-xs text-gray-400 text-center py-2">Sign in to view your emergency history.</p>`;
        return;
      }
      const data = await res.json();
      const items = data.emergencyHistory || [];
      if (!items.length) {
        list.innerHTML = `<p class="text-xs text-gray-400 text-center py-2">No emergency events logged yet.</p>`;
        return;
      }
      list.innerHTML = items
        .map(
          (ev) => `
        <div class="flex items-center gap-3 p-3 bg-gray-50 dark:bg-[#1D1F29] rounded-xl">
          <div class="w-8 h-8 rounded-xl flex items-center justify-center flex-shrink-0 bg-red-100 dark:bg-red-900/30 text-[#FF4757]">${icon("shield", 14)}</div>
          <div class="flex-1 min-w-0">
            <p class="text-xs font-semibold text-[#1a1a2e] dark:text-white">${escapeHtml(ev.summary)}</p>
            <p class="text-xs text-gray-400">${escapeHtml(relativeTime(ev.at))}</p>
          </div>
        </div>`,
        )
        .join("");
    } catch {
      list.innerHTML = `<p class="text-xs text-gray-400 text-center py-2">Could not load history.</p>`;
    }
  }

  loadEmergencyHistory();

  document.querySelectorAll(".radius-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      radius = Number(btn.getAttribute("data-radius"));
      const radiusLabel = document.getElementById("find-hospitals-radius");
      if (radiusLabel) radiusLabel.textContent = String(radius);
      document.querySelectorAll(".radius-btn").forEach((b) => {
        b.className =
          Number(b.getAttribute("data-radius")) === radius
            ? "px-3 py-1.5 rounded-xl text-xs font-semibold bg-[#0078FF] text-white"
            : "px-3 py-1.5 rounded-xl text-xs font-semibold bg-gray-100 dark:bg-gray-800 text-gray-600 dark:text-gray-400";
      });
    });
  });

  document.getElementById("find-hospitals")?.addEventListener("click", async () => {
    const list = document.getElementById("hospital-list");
    const findBtn = document.getElementById("find-hospitals");
    if (!list || !findBtn) return;
    findBtn.disabled = true;
    const prevLabel = findBtn.innerHTML;
    findBtn.textContent = "Searching OpenStreetMap…";
    list.innerHTML = `<p class="text-xs text-gray-500 text-center py-4">Loading hospitals…</p>`;

    const params = new URLSearchParams({ radius: String(radius) });
    if (userLat != null && userLon != null) {
      params.set("lat", String(userLat));
      params.set("lon", String(userLon));
    }

    try {
      const res = await fetch(`/api/hospitals?${params}`);
      const data = await res.json();
      if (!res.ok) {
        list.innerHTML = `<p class="text-xs text-[#FF4757] text-center py-4">${escapeHtml(data.error || "Search failed")}</p>`;
        return;
      }
      if (!data.hospitals?.length) {
        list.innerHTML = `<p class="text-xs text-gray-500 text-center py-4">${escapeHtml(data.message || "No hospitals found. Try a larger radius.")}</p>`;
        return;
      }
      list.innerHTML = data.hospitals.map(renderHospitalCard).join("");
      list.classList.add("fade-in-up");
    } catch {
      list.innerHTML = `<p class="text-xs text-[#FF4757] text-center py-4">Could not reach hospital search. Try again.</p>`;
    } finally {
      findBtn.disabled = false;
      findBtn.innerHTML = prevLabel;
    }
  });
}

function initDashboard() {
  if (!isSignedIn()) {
    navigate("auth");
    return;
  }

  const session = getSession();
  const usernameInput = document.getElementById("dash-username");
  const emailInput = document.getElementById("dash-email");
  const passwordInput = document.getElementById("dash-password");
  if (session?.user) {
    if (usernameInput) usernameInput.value = session.user.username || "";
    if (emailInput) {
      emailInput.value = session.user.email || "";
      emailInput.readOnly = true;
    }
    const loggedInAs = document.getElementById("dash-logged-in-as");
    if (loggedInAs) loggedInAs.textContent = session.user.username || session.user.email;
  }

  async function loadDashboardOverview() {
    const lastUpdated = document.getElementById("dash-last-updated");
    if (lastUpdated) lastUpdated.textContent = new Date().toLocaleTimeString();

    try {
      const res = await fetch("/api/dashboard/overview", { headers: getAuthHeaders() });
      if (!res.ok) return;
      const data = await res.json();
      const s = data.stats || {};
      const statsRow = document.getElementById("dash-stats-row");
      if (statsRow) {
        statsRow.innerHTML = `
          <div class="bg-red-50 dark:bg-red-900/20 rounded-2xl p-5 border border-white/60 dark:border-white/5">
            <p class="font-heading font-bold text-3xl text-[#FF4757]">${s.activeAlerts ?? 0}</p>
            <p class="text-gray-500 dark:text-gray-400 text-xs mt-1">Recent SOS Events</p>
          </div>
          <div class="bg-blue-50 dark:bg-blue-900/20 rounded-2xl p-5 border border-white/60 dark:border-white/5">
            <p class="font-heading font-bold text-3xl text-[#0078FF]">${s.ambulancesEnRoute ?? 0}</p>
            <p class="text-gray-500 dark:text-gray-400 text-xs mt-1">Ambulance Requests</p>
          </div>
          <div class="bg-green-50 dark:bg-green-900/20 rounded-2xl p-5 border border-white/60 dark:border-white/5">
            <p class="font-heading font-bold text-3xl text-[#28A745]">${s.hospitalSearches ?? 0}</p>
            <p class="text-gray-500 dark:text-gray-400 text-xs mt-1">Hospital Searches</p>
          </div>
          <div class="bg-purple-50 dark:bg-purple-900/20 rounded-2xl p-5 border border-white/60 dark:border-white/5">
            <p class="font-heading font-bold text-3xl text-purple-600 dark:text-purple-400">${s.chatSessions ?? 0}</p>
            <p class="text-gray-500 dark:text-gray-400 text-xs mt-1">Platform AI Sessions</p>
          </div>`;
      }

      const notifications = data.notifications || [];
      const countEl = document.getElementById("dash-notifications-count");
      if (countEl) countEl.textContent = `${notifications.length} events`;
      const listEl = document.getElementById("dash-notifications-list");
      if (listEl) {
        listEl.innerHTML = notifications.length
          ? notifications
              .map(
                (n) => `
          <div class="px-6 py-4 hover:bg-gray-50 dark:hover:bg-gray-800/30 flex items-start gap-4">
            <span class="text-[10px] uppercase font-semibold px-2 py-0.5 rounded-md bg-gray-100 dark:bg-gray-800 text-gray-500 shrink-0">${escapeHtml(n.type)}</span>
            <div class="min-w-0 flex-1">
              <p class="font-semibold text-sm text-[#1a1a2e] dark:text-white">${escapeHtml(n.summary)}</p>
              <p class="text-xs text-gray-400 mt-0.5">${escapeHtml(relativeTime(n.at))}</p>
            </div>
          </div>`,
              )
              .join("")
          : `<p class="px-6 py-8 text-sm text-gray-400 text-center">No recent activity.</p>`;
      }
    } catch {
      /* ignore */
    }
  }

  loadDashboardOverview();
  document.getElementById("dash-refresh")?.addEventListener("click", () => loadDashboardOverview());

  document.getElementById("dash-logout")?.addEventListener("click", async () => {
    try {
      await fetch("/api/auth/logout", { method: "POST", headers: getAuthHeaders() });
    } catch {
      /* ignore */
    }
    clearSession();
    buildNav();
    navigate("auth");
  });

  const analysisInput = document.getElementById("dash-analysis");
  const analyzeBtn = document.getElementById("dash-analyze");
  analysisInput?.addEventListener("input", () => {
    if (analyzeBtn) analyzeBtn.disabled = !analysisInput.value.trim();
  });
  if (analyzeBtn) analyzeBtn.disabled = !analysisInput?.value.trim();

  analyzeBtn?.addEventListener("click", async () => {
    const text = analysisInput?.value.trim();
    if (!text) return;
    const placeholder = document.getElementById("dash-analysis-placeholder");
    const result = document.getElementById("dash-analysis-result");
    analyzeBtn.disabled = true;
    analyzeBtn.textContent = "Analyzing…";
    placeholder?.classList.add("page-hidden");
    result?.classList.remove("page-hidden");
    const resultBody = document.getElementById("dash-analysis-output");
    if (resultBody) resultBody.innerHTML = `<p class="text-xs text-gray-500">Running AI analysis…</p>`;

    try {
      const res = await fetch("/api/chat", {
        method: "POST",
        headers: getAuthHeaders({ "Content-Type": "application/json" }),
        body: JSON.stringify({
          message: `Symptom analysis request for dashboard:\n\n${text}`,
          history: [],
        }),
      });
      const data = await res.json();
      if (resultBody) {
        resultBody.innerHTML = formatChatText(
          data.reply || data.error || "Analysis unavailable. Call 911 for emergencies.",
        );
      }
    } catch {
      if (resultBody) resultBody.textContent = "Could not reach AI service.";
    } finally {
      analyzeBtn.textContent = "Run AI Analysis";
      analyzeBtn.disabled = !analysisInput?.value.trim();
    }
  });

  document.getElementById("dash-save")?.addEventListener("click", async (e) => {
    const btn = e.currentTarget;
    const username = usernameInput?.value || "";
    const password = passwordInput?.value || "";
    btn.disabled = true;
    try {
      const res = await fetch("/api/auth/profile", {
        method: "PATCH",
        headers: getAuthHeaders({ "Content-Type": "application/json" }),
        body: JSON.stringify({ username, ...(password ? { password } : {}) }),
      });
      const data = await res.json();
      if (!res.ok) {
        await showInvalidResponse(data.error || "Could not save your profile.", "Update failed");
        return;
      }
      setSession(getSession()?.token, data.user);
      buildNav();
      if (passwordInput) passwordInput.value = "";
      await showPopup({
        type: "success",
        title: "Profile updated",
        message: "Your account changes were saved successfully.",
      });
      btn.textContent = "Saved";
      btn.className =
        "w-full py-2.5 rounded-xl text-xs font-heading font-semibold bg-green-100 dark:bg-green-900/30 text-[#28A745]";
      setTimeout(() => {
        btn.textContent = "Save Changes";
        btn.className =
          "w-full py-2.5 rounded-xl text-xs font-heading font-semibold bg-[#0078FF] hover:bg-[#0B57D0] text-white";
      }, 2000);
    } catch {
      await showInvalidResponse(
        "The server could not be reached. Check your connection and try again.",
        "Connection error",
      );
    } finally {
      btn.disabled = false;
    }
  });
}

const ADMIN_TOKEN_KEY = "aimea-admin-token";

function getAdminToken() {
  return sessionStorage.getItem(ADMIN_TOKEN_KEY);
}

function setAdminToken(token) {
  if (token) sessionStorage.setItem(ADMIN_TOKEN_KEY, token);
  else sessionStorage.removeItem(ADMIN_TOKEN_KEY);
}

function formatUptime(seconds) {
  const h = Math.floor(seconds / 3600);
  const m = Math.floor((seconds % 3600) / 60);
  if (h > 0) return `${h}h ${m}m`;
  return `${m}m ${seconds % 60}s`;
}

function formatActivityTime(iso) {
  try {
    return new Date(iso).toLocaleString();
  } catch {
    return iso;
  }
}

function initAdmin() {
  const loginScreen = document.getElementById("admin-login-screen");
  const dashboard = document.getElementById("admin-dashboard");
  const loginForm = document.getElementById("admin-login-form");
  const loginError = document.getElementById("admin-login-error");
  let adminUploadObjectUrls = [];

  function showDashboard(show) {
    loginScreen?.classList.toggle("page-hidden", show);
    dashboard?.classList.toggle("page-hidden", !show);
  }

  async function adminFetch(path, options = {}) {
    const token = getAdminToken();
    const headers = {
      ...(options.headers || {}),
      Authorization: `Bearer ${token}`,
    };
    if (options.body && !headers["Content-Type"]) {
      headers["Content-Type"] = "application/json";
    }
    return fetch(path, { ...options, headers });
  }

  function clearAdminUploadUrls() {
    adminUploadObjectUrls.forEach((url) => URL.revokeObjectURL(url));
    adminUploadObjectUrls = [];
  }

  async function loadAdminUploads() {
    const gallery = document.getElementById("admin-upload-gallery");
    const count = document.getElementById("admin-upload-count");
    if (!gallery) return;

    clearAdminUploadUrls();
    try {
      const res = await adminFetch("/api/admin/uploads");
      if (!res.ok) {
        gallery.innerHTML = `<p class="text-sm text-red-500 sm:col-span-2 lg:col-span-3 text-center py-6">Could not load injury images.</p>`;
        return;
      }
      const data = await res.json();
      const uploads = data.uploads || [];
      if (count) count.textContent = `${uploads.length} image${uploads.length === 1 ? "" : "s"}`;
      if (!uploads.length) {
        gallery.innerHTML = `<p class="text-sm text-gray-400 sm:col-span-2 lg:col-span-3 text-center py-6">No injury images uploaded.</p>`;
        return;
      }

      gallery.innerHTML = uploads
        .map(
          (upload) => `
          <article class="overflow-hidden rounded-2xl border border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-[#1D1F29]">
            <a data-upload-link="${escapeHtml(upload.id)}" target="_blank" rel="noopener" class="block aspect-video bg-gray-200 dark:bg-gray-800">
              <img data-upload-image="${escapeHtml(upload.id)}" alt="Injury image uploaded by ${escapeHtml(upload.email)}" class="w-full h-full object-cover" />
            </a>
            <div class="p-4 space-y-2">
              <div class="flex items-start justify-between gap-2">
                <p class="text-xs font-semibold text-[#1a1a2e] dark:text-white truncate" title="${escapeHtml(upload.email)}">${escapeHtml(upload.email)}</p>
                <span class="text-[10px] text-gray-400 shrink-0">${Math.max(1, Math.round((upload.size || 0) / 1024))} KB</span>
              </div>
              <p class="text-xs text-gray-500 dark:text-gray-400 line-clamp-2">${escapeHtml(upload.message || "Image uploaded without a description")}</p>
              <p class="text-[10px] text-gray-400">${escapeHtml(formatActivityTime(upload.at))}</p>
              <button type="button" data-delete-upload="${escapeHtml(upload.id)}" class="w-full py-2 rounded-xl bg-red-50 dark:bg-red-900/20 text-[#FF4757] text-xs font-semibold hover:bg-red-100 dark:hover:bg-red-900/30">Delete image</button>
            </div>
          </article>`,
        )
        .join("");

      await Promise.all(
        uploads.map(async (upload) => {
          const imageRes = await adminFetch(`/api/admin/uploads/${encodeURIComponent(upload.id)}/image`);
          if (!imageRes.ok) return;
          const objectUrl = URL.createObjectURL(await imageRes.blob());
          adminUploadObjectUrls.push(objectUrl);
          const image = gallery.querySelector(`[data-upload-image="${upload.id}"]`);
          const link = gallery.querySelector(`[data-upload-link="${upload.id}"]`);
          if (image) image.src = objectUrl;
          if (link) link.href = objectUrl;
        }),
      );
    } catch {
      gallery.innerHTML = `<p class="text-sm text-red-500 sm:col-span-2 lg:col-span-3 text-center py-6">Could not load injury images.</p>`;
    }
  }

  function renderOverview(data) {
    const h = data.health || {};
    const openaiEl = document.getElementById("admin-status-openai");
    if (openaiEl) {
      openaiEl.textContent = h.openai ? "Connected" : "Not configured";
      openaiEl.className = `font-heading font-bold text-lg ${h.openai ? "text-[#28A745]" : "text-amber-500"}`;
    }
    const uptimeEl = document.getElementById("admin-uptime");
    if (uptimeEl) uptimeEl.textContent = formatUptime(data.uptimeSeconds || 0);

    const s = data.stats || {};
    document.getElementById("admin-stat-chat").textContent = String(s.chatRequests ?? 0);
    document.getElementById("admin-stat-contact").textContent = String(s.contactMessages ?? 0);
    document.getElementById("admin-stat-hospitals").textContent = String(s.hospitalSearches ?? 0);
    document.getElementById("admin-stat-logins").textContent = String(s.userLogins ?? 0);
    document.getElementById("admin-stat-registrations").textContent = String(s.registrations ?? 0);

    const settings = data.settings || {};
    document.getElementById("admin-toggle-maintenance").checked = !!settings.maintenanceMode;
    document.getElementById("admin-toggle-ai").checked = settings.aiChatEnabled !== false;
    document.getElementById("admin-toggle-sos").checked = settings.emergencySosEnabled !== false;
    const maintLabel = document.getElementById("admin-maintenance-label");
    if (maintLabel) {
      maintLabel.textContent = settings.maintenanceMode ? "On" : "Off";
      maintLabel.className = `font-heading font-bold text-lg ${settings.maintenanceMode ? "text-[#FF4757]" : "text-[#28A745]"}`;
    }

    const activities = data.activityLog || [];
    document.getElementById("admin-activity-count").textContent = `${activities.length} events`;
    const list = document.getElementById("admin-activity-list");
    if (list) {
      list.innerHTML = activities
        .map(
          (a) => `
        <div class="px-6 py-3.5 flex gap-3 items-start hover:bg-gray-50 dark:hover:bg-gray-800/30">
          <span class="text-[10px] uppercase font-semibold px-2 py-0.5 rounded-md bg-gray-100 dark:bg-gray-800 text-gray-500 shrink-0">${escapeHtml(a.type)}</span>
          <div class="min-w-0 flex-1">
            <p class="text-sm text-[#1a1a2e] dark:text-white">${escapeHtml(a.summary)}</p>
            <p class="text-xs text-gray-400 mt-0.5">${escapeHtml(formatActivityTime(a.at))}</p>
          </div>
        </div>`,
        )
        .join("");
    }

    const inbox = data.contactInbox || [];
    const tbody = document.getElementById("admin-inbox-body");
    const empty = document.getElementById("admin-inbox-empty");
    if (inbox.length === 0) {
      if (tbody) tbody.innerHTML = "";
      empty?.classList.remove("page-hidden");
    } else {
      empty?.classList.add("page-hidden");
      if (tbody) {
        tbody.innerHTML = inbox
          .map(
            (c) => `
          <tr class="hover:bg-gray-50 dark:hover:bg-gray-800/30">
            <td class="px-6 py-3 text-xs text-gray-500 whitespace-nowrap">${escapeHtml(formatActivityTime(c.at))}</td>
            <td class="px-6 py-3">
              <p class="font-medium text-[#1a1a2e] dark:text-white">${escapeHtml(c.name)}</p>
              <p class="text-xs text-gray-400">${escapeHtml(c.email)}</p>
            </td>
            <td class="px-6 py-3 text-gray-600 dark:text-gray-300 max-w-xs truncate" title="${escapeHtml(c.subject)}">${escapeHtml(c.subject)}</td>
            <td class="px-6 py-3">
              <span class="text-xs px-2 py-0.5 rounded-lg ${c.status === "new" ? "bg-blue-100 text-[#0078FF]" : "bg-gray-100 text-gray-500"}">${escapeHtml(c.status)}</span>
              ${
                c.status === "new"
                  ? `<button type="button" data-mark-read="${escapeHtml(c.id)}" class="ml-2 text-xs text-[#0078FF] hover:underline">Mark read</button>`
                  : ""
              }
            </td>
          </tr>`,
          )
          .join("");
      }
    }

    const sync = document.getElementById("admin-last-sync");
    if (sync) sync.textContent = new Date().toLocaleTimeString();
  }

  async function loadOverview() {
    const res = await adminFetch("/api/admin/overview");
    if (res.status === 401) {
      setAdminToken(null);
      showDashboard(false);
      return;
    }
    const data = await res.json();
    renderOverview(data);
    await loadAdminUploads();
  }

  loginForm?.addEventListener("submit", async (e) => {
    e.preventDefault();
    loginError?.classList.add("page-hidden");
    const password = document.getElementById("admin-password")?.value || "";
    const submit = document.getElementById("admin-login-submit");
    if (!password) {
      await showInvalidResponse("Enter the administrator password.", "Password required");
      return;
    }
    submit.disabled = true;
    try {
      const res = await fetch("/api/admin/login", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ password }),
      });
      const data = await res.json();
      if (!res.ok) {
        loginError.textContent = data.error || "Login failed";
        loginError.classList.remove("page-hidden");
        await showInvalidResponse(
          data.error || "The administrator password is invalid.",
          "Admin sign-in failed",
        );
        return;
      }
      setAdminToken(data.token);
      showDashboard(true);
      await loadOverview();
      await showPopup({
        type: "success",
        title: "Admin sign-in successful",
        message: "Welcome to the AIMEA administration dashboard.",
        buttonText: "Continue",
      });
    } catch {
      loginError.textContent = "Network error";
      loginError.classList.remove("page-hidden");
      await showInvalidResponse(
        "The server could not be reached. Check your connection and try again.",
        "Connection error",
      );
    } finally {
      submit.disabled = false;
    }
  });

  document.getElementById("admin-logout")?.addEventListener("click", async () => {
    try {
      await adminFetch("/api/admin/logout", { method: "POST" });
    } catch {
      /* ignore */
    }
    setAdminToken(null);
    showDashboard(false);
    navigate("home");
  });

  document.getElementById("admin-refresh")?.addEventListener("click", () => loadOverview());

  document.getElementById("admin-inbox-body")?.addEventListener("click", async (e) => {
    const btn = e.target.closest("[data-mark-read]");
    if (!btn) return;
    const id = btn.getAttribute("data-mark-read");
    await adminFetch(`/api/admin/contact/${encodeURIComponent(id)}/read`, { method: "PATCH" });
    await loadOverview();
  });

  document.getElementById("admin-upload-gallery")?.addEventListener("click", async (e) => {
    const btn = e.target.closest("[data-delete-upload]");
    if (!btn) return;
    const id = btn.getAttribute("data-delete-upload");
    btn.disabled = true;
    const res = await adminFetch(`/api/admin/uploads/${encodeURIComponent(id)}`, {
      method: "DELETE",
    });
    if (!res.ok) {
      btn.disabled = false;
      await showInvalidResponse("The image could not be deleted.", "Delete failed");
      return;
    }
    await loadAdminUploads();
    await showPopup({
      type: "success",
      title: "Image deleted",
      message: "The uploaded medical image was permanently deleted.",
    });
  });

  document.getElementById("admin-save-settings")?.addEventListener("click", async () => {
    const body = {
      maintenanceMode: document.getElementById("admin-toggle-maintenance")?.checked,
      aiChatEnabled: document.getElementById("admin-toggle-ai")?.checked,
      emergencySosEnabled: document.getElementById("admin-toggle-sos")?.checked,
    };
    try {
      const res = await adminFetch("/api/admin/settings", {
        method: "PATCH",
        body: JSON.stringify(body),
      });
      const data = await res.json();
      if (!res.ok) {
        await showInvalidResponse(data.error || "Settings could not be saved.", "Save failed");
        return;
      }
      const msg = document.getElementById("admin-settings-msg");
      msg?.classList.remove("page-hidden");
      setTimeout(() => msg?.classList.add("page-hidden"), 2000);
      await loadOverview();
      await showPopup({
        type: "success",
        title: "Settings saved",
        message: "Platform settings were updated successfully.",
      });
    } catch {
      await showInvalidResponse(
        "The server could not be reached. Check your connection and try again.",
        "Connection error",
      );
    }
  });

  if (getAdminToken()) {
    showDashboard(true);
    loadOverview();
  } else {
    showDashboard(false);
  }
}

function initContact() {
  const form = document.getElementById("contact-form");
  const success = document.getElementById("contact-success");
  form?.addEventListener("submit", async (e) => {
    e.preventDefault();
    const body = {
      name: document.getElementById("contact-name").value,
      email: document.getElementById("contact-email").value,
      subject: document.getElementById("contact-subject").value,
      message: document.getElementById("contact-message").value,
    };
    const submit = document.getElementById("contact-submit");

    if (!body.name.trim() || !body.email.trim() || !body.subject.trim() || !body.message.trim()) {
      await showInvalidResponse("Complete every field before sending your message.", "Missing details");
      return;
    }
    if (!/^\S+@\S+\.\S+$/.test(body.email)) {
      await showInvalidResponse("Enter a valid email address.", "Invalid email");
      return;
    }

    submit.disabled = true;
    try {
      const res = await fetch("/api/contact", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body),
      });
      const data = await res.json();
      if (!res.ok) {
        await showInvalidResponse(data.error || "Your message could not be sent.", "Send failed");
        submit.disabled = false;
        return;
      }
      form.classList.add("page-hidden");
      success.classList.remove("page-hidden");
      const successText = document.getElementById("contact-success-text");
      if (successText) {
        successText.innerHTML = `Thank you, <strong>${data.name}</strong>. Our team will contact you at <strong>${data.email}</strong> within 2 hours.`;
      }
      await showPopup({
        type: "success",
        title: "Message sent",
        message: `Thank you, ${data.name}. Your message was submitted successfully.`,
      });
    } catch {
      await showInvalidResponse(
        "The server could not be reached. Check your connection and try again.",
        "Connection error",
      );
      submit.disabled = false;
    }
  });
}

document.addEventListener("click", (e) => {
  if (e.target.closest("#nav-user-logout") || e.target.closest("#mobile-user-logout")) {
    (async () => {
      try {
        await fetch("/api/auth/logout", { method: "POST", headers: getAuthHeaders() });
      } catch {
        /* ignore */
      }
      clearSession();
      buildNav();
      if (PROTECTED_SCREENS.includes(currentScreen)) navigate("home");
      else buildNav();
    })();
    return;
  }
  const nav = e.target.closest("[data-nav]");
  if (nav) {
    navigate(nav.getAttribute("data-nav"));
    return;
  }
  if (e.target.closest("#theme-toggle")) {
    dark = !dark;
    localStorage.setItem("aimea-dark", String(dark));
    applyTheme();
    buildNav();
    return;
  }
  if (e.target.closest("#mobile-menu-btn")) {
    mobileOpen = !mobileOpen;
    buildNav();
  }
});

window.addEventListener("hashchange", () => {
  if (location.pathname === "/admin") return;
  const screen = readRouteScreen();
  if (SCREENS.includes(screen) && screen !== currentScreen) {
    navigate(screen, { skipUrl: true });
  }
});

window.addEventListener("popstate", () => {
  const screen = readRouteScreen();
  if (SCREENS.includes(screen) && screen !== currentScreen) {
    navigate(screen, { skipUrl: true });
  }
});

applyTheme();
Promise.all([validateSession(), loadPlatformSettings()]).then(() => {
  buildNav();
  const initial = readRouteScreen();
  if (initial === "admin") applyRouteUrl("admin");
  navigate(SCREENS.includes(initial) ? initial : "home", { skipUrl: true });
});
