import "dotenv/config";
import express from "express";
import path from "path";
import { fileURLToPath } from "url";
import { connectMongo, getDb } from "./lib/db.js";
import { chatWithOpenAI } from "./lib/openai-chat.js";
import { findHospitalsNear, reverseGeocode } from "./lib/osm-hospitals.js";
import {
  recordChat,
  recordContact,
  recordHospitalSearch,
  recordLogin,
  recordRegistration,
  getOverview,
  getSettings,
  updateSettings,
  markContactRead,
  recordSosActivation,
  recordAmbulanceRequest,
  recordSymptomCheck,
  getUserDashboard,
  recordChatUpload,
  listChatUploads,
  getChatUploadImage,
  deleteChatUpload,
} from "./lib/admin-store.js";
import { adminLogin, adminLogout, adminAuthMiddleware, assertAdminConfigured } from "./lib/admin-auth.js";
import {
  loginUser,
  registerUser,
  logoutUser,
  userAuthMiddleware,
  verifyUserToken,
  updateUserProfile,
} from "./lib/user-auth.js";
import { maintenanceMiddleware, emergencyEnabledMiddleware } from "./lib/maintenance.js";
import { rateLimit } from "./lib/rate-limit.js";

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const app = express();
const PORT = Number(process.env.PORT) || 3000;

app.disable("x-powered-by");
app.use(express.json({ limit: "4mb" }));
app.use(express.static(path.join(__dirname, "public")));

let initializationPromise;

function initializeApplication() {
  if (!initializationPromise) {
    initializationPromise = (async () => {
      assertAdminConfigured();
      return connectMongo();
    })().catch((error) => {
      initializationPromise = undefined;
      throw error;
    });
  }
  return initializationPromise;
}

app.use("/api", async (_req, res, next) => {
  try {
    await initializeApplication();
    next();
  } catch (error) {
    console.error("Application initialization failed:", error);
    res.status(503).json({ error: "Service temporarily unavailable" });
  }
});

app.use("/api", maintenanceMiddleware);

const DEFAULT_LAT = Number(process.env.DEFAULT_LAT);
const DEFAULT_LON = Number(process.env.DEFAULT_LON);

const authRateLimit = rateLimit({ windowMs: 60_000, max: 20, message: "Too many auth attempts." });
const chatRateLimit = rateLimit({ windowMs: 60_000, max: 40 });
const contactRateLimit = rateLimit({ windowMs: 60_000, max: 10 });
const emergencyRateLimit = rateLimit({ windowMs: 60_000, max: 15 });

async function pingMongo() {
  try {
    await getDb().command({ ping: 1 });
    return true;
  } catch {
    return false;
  }
}

app.get("/api/health", async (_req, res) => {
  res.json({
    ok: true,
    service: "AIMEA",
    mongo: await pingMongo(),
    openai: Boolean(process.env.OPENAI_API_KEY),
    osm: true,
  });
});

app.get("/api/admin/settings/public", async (_req, res) => {
  const { maintenanceMode, aiChatEnabled, emergencySosEnabled } = await getSettings();
  res.json({ maintenanceMode, aiChatEnabled, emergencySosEnabled });
});

app.get("/api/location/reverse", async (req, res) => {
  const lat = Number(req.query.lat);
  const lon = Number(req.query.lon);
  if (!Number.isFinite(lat) || !Number.isFinite(lon)) {
    return res.status(400).json({ error: "lat and lon are required" });
  }
  try {
    const location = await reverseGeocode(lat, lon);
    res.json(location);
  } catch (e) {
    console.error(e);
    res.status(502).json({ error: "Could not reverse geocode location" });
  }
});

app.get("/api/hospitals", async (req, res) => {
  const radius = Number(req.query.radius) || 10;
  let lat = Number(req.query.lat);
  let lon = Number(req.query.lon);

  if (!Number.isFinite(lat) || !Number.isFinite(lon)) {
    lat = DEFAULT_LAT;
    lon = DEFAULT_LON;
  }

  try {
    const result = await findHospitalsNear(lat, lon, radius);
    await recordHospitalSearch(lat, lon, radius, result.hospitals.length);
    if (!result.hospitals.length) {
      return res.json({
        ...result,
        message: "No hospitals found in OpenStreetMap for this area. Try a larger radius.",
      });
    }
    res.json(result);
  } catch (e) {
    console.error(e);
    res.status(502).json({ error: "Hospital lookup failed. Try again in a moment." });
  }
});

app.post("/api/emergency/sos", emergencyRateLimit, emergencyEnabledMiddleware, async (req, res) => {
  const lat = Number(req.body?.lat);
  const lon = Number(req.body?.lon);
  const meta = {
    lat: Number.isFinite(lat) ? lat : null,
    lon: Number.isFinite(lon) ? lon : null,
    label: req.body?.label || null,
  };
  const header = req.headers.authorization || "";
  const token = header.startsWith("Bearer ") ? header.slice(7) : "";
  const user = await verifyUserToken(token);
  if (user?.email) meta.email = user.email;

  await recordSosActivation(meta);
  res.json({ ok: true, message: "SOS recorded. Call 911 if you are in immediate danger." });
});

app.post("/api/emergency/ambulance", emergencyRateLimit, emergencyEnabledMiddleware, async (req, res) => {
  const lat = Number(req.body?.lat);
  const lon = Number(req.body?.lon);
  const meta = {
    lat: Number.isFinite(lat) ? lat : null,
    lon: Number.isFinite(lon) ? lon : null,
  };
  const header = req.headers.authorization || "";
  const token = header.startsWith("Bearer ") ? header.slice(7) : "";
  const user = await verifyUserToken(token);
  if (user?.email) meta.email = user.email;

  await recordAmbulanceRequest(meta);
  res.json({ ok: true, message: "Ambulance request logged. Call 911 for real dispatch." });
});

app.post("/api/emergency/symptoms", emergencyRateLimit, emergencyEnabledMiddleware, async (req, res) => {
  const symptoms = Array.isArray(req.body?.symptoms) ? req.body.symptoms.map(String) : [];
  if (!symptoms.length) {
    return res.status(400).json({ error: "Select at least one symptom" });
  }

  const settings = await getSettings();
  if (!settings.aiChatEnabled) {
    return res.status(503).json({ error: "AI analysis is temporarily disabled" });
  }

  const prompt = `The user selected these emergency symptoms: ${symptoms.join(", ")}. Give urgency level, whether to call 911, and numbered first-aid steps. Be concise.`;

  await recordSymptomCheck(symptoms);

  const time = new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });

  try {
    const { reply, source, model } = await chatWithOpenAI(prompt, []);
    res.json({ reply, time, source, model });
  } catch (e) {
    console.error(e);
    res.status(502).json({
      error: "AI service unavailable",
      reply: "Call **911 immediately** if symptoms are severe. Try again shortly.",
      time,
      source: "error",
    });
  }
});

app.post("/api/chat", chatRateLimit, userAuthMiddleware, async (req, res) => {
  const message = String(req.body?.message || "").trim();
  const history = Array.isArray(req.body?.history) ? req.body.history : [];
  const rawImage = typeof req.body?.imageDataUrl === "string" ? req.body.imageDataUrl : "";
  const validImagePattern = /^data:image\/(jpeg|jpg|png|gif|webp);base64,[a-z0-9+/=\r\n]+$/i;
  if (rawImage && !validImagePattern.test(rawImage)) {
    return res.status(400).json({ error: "Upload a valid JPG, PNG, WebP, or GIF image" });
  }
  if (rawImage.length > 3_000_000) {
    return res.status(413).json({ error: "Image is too large. Upload a smaller image." });
  }
  const imageDataUrl = rawImage || null;

  if (!message && !imageDataUrl) {
    return res.status(400).json({ error: "message or image is required" });
  }

  const settings = await getSettings();
  if (!settings.aiChatEnabled) {
    return res.status(503).json({ error: "AI chat is temporarily disabled" });
  }

  if (imageDataUrl) {
    await recordChatUpload({
      email: req.user.email,
      message,
      imageDataUrl,
    });
  }
  await recordChat(message || "[image upload]");

  const time = new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });

  try {
    const { reply, source, model } = await chatWithOpenAI(message, history, imageDataUrl);
    res.json({ reply, time, source, model });
  } catch (e) {
    console.error(e);
    res.status(502).json({
      error: "AI service unavailable",
      reply:
        "I'm temporarily unavailable. For emergencies, **call 911 immediately**. Please try again shortly.",
      time,
      source: "error",
    });
  }
});

app.post("/api/auth/login", authRateLimit, async (req, res) => {
  const { email, password } = req.body || {};
  if (!email || !password) {
    return res.status(400).json({ error: "Email and password are required" });
  }
  try {
    const result = await loginUser({ email, password });
    if (!result.ok) return res.status(401).json({ error: result.error });
    res.json({ success: true, user: result.user, token: result.token });
    await recordLogin(result.user.email);
  } catch (e) {
    console.error(e);
    res.status(500).json({ error: "Login failed" });
  }
});

app.post("/api/auth/register", authRateLimit, async (req, res) => {
  const { username, email, password, confirm } = req.body || {};
  if (!username || !email || !password) {
    return res.status(400).json({ error: "All fields are required" });
  }
  if (password.length < 8) {
    return res.status(400).json({ error: "Password must be at least 8 characters" });
  }
  if (password !== confirm) {
    return res.status(400).json({ error: "Passwords do not match" });
  }
  try {
    const result = await registerUser({ username, email, password });
    if (!result.ok) return res.status(409).json({ error: result.error });
    res.json({ success: true, user: result.user, token: result.token });
    await recordRegistration(result.user.email);
  } catch (e) {
    console.error(e);
    res.status(500).json({ error: "Registration failed" });
  }
});

app.get("/api/auth/me", async (req, res) => {
  const header = req.headers.authorization || "";
  const token = header.startsWith("Bearer ") ? header.slice(7) : "";
  const user = await verifyUserToken(token);
  if (!user) return res.status(401).json({ error: "Not signed in" });
  res.json({ user, token });
});

app.patch("/api/auth/profile", userAuthMiddleware, async (req, res) => {
  const { username, password } = req.body || {};
  try {
    const result = await updateUserProfile(req.user.email, { username, password });
    if (!result.ok) return res.status(400).json({ error: result.error });
    res.json({ success: true, user: result.user });
  } catch (e) {
    console.error(e);
    res.status(500).json({ error: "Could not update profile" });
  }
});

app.get("/api/dashboard/overview", userAuthMiddleware, async (req, res) => {
  const overview = await getUserDashboard(req.user.email);
  res.json(overview);
});

app.post("/api/auth/logout", async (req, res) => {
  const header = req.headers.authorization || "";
  const token = header.startsWith("Bearer ") ? header.slice(7) : "";
  if (token) await logoutUser(token);
  res.json({ ok: true });
});

app.post("/api/contact", contactRateLimit, async (req, res) => {
  const { name, email, subject, message } = req.body || {};
  if (!name?.trim() || !email?.trim() || !subject?.trim() || !message?.trim()) {
    return res.status(400).json({ error: "All fields are required" });
  }
  if (!/\S+@\S+\.\S+/.test(email)) {
    return res.status(400).json({ error: "Enter a valid email" });
  }
  try {
    await recordContact({
      name: name.trim(),
      email: email.trim(),
      subject: subject.trim(),
      message: message.trim(),
    });
    res.json({ success: true, name: name.trim(), email: email.trim() });
  } catch (e) {
    console.error(e);
    res.status(500).json({ error: "Could not save message" });
  }
});

app.post("/api/admin/login", authRateLimit, async (req, res) => {
  const password = req.body?.password;
  const result = await adminLogin(password);
  if (!result.ok) return res.status(401).json({ error: result.error });
  res.json({ token: result.token });
});

app.post("/api/admin/logout", adminAuthMiddleware, async (req, res) => {
  await adminLogout(req.adminToken);
  res.json({ ok: true });
});

app.get("/api/admin/overview", adminAuthMiddleware, async (_req, res) => {
  const overview = await getOverview();
  const mongo = await pingMongo();
  res.json({
    ...overview,
    health: {
      openai: Boolean(process.env.OPENAI_API_KEY),
      osm: true,
      mongo,
      model: process.env.OPENAI_MODEL,
    },
  });
});

app.patch("/api/admin/settings", adminAuthMiddleware, async (req, res) => {
  const settings = await updateSettings(req.body || {});
  res.json({ settings });
});

app.patch("/api/admin/contact/:id/read", adminAuthMiddleware, async (req, res) => {
  const item = await markContactRead(req.params.id);
  if (!item) return res.status(404).json({ error: "Not found" });
  res.json({ item });
});

app.get("/api/admin/uploads", adminAuthMiddleware, async (_req, res) => {
  const uploads = await listChatUploads();
  res.json({ uploads });
});

app.get("/api/admin/uploads/:id/image", adminAuthMiddleware, async (req, res) => {
  const upload = await getChatUploadImage(req.params.id);
  if (!upload) return res.status(404).json({ error: "Image not found" });
  res.set({
    "Content-Type": upload.mimeType,
    "Content-Length": upload.image.length,
    "Cache-Control": "private, no-store",
    "X-Content-Type-Options": "nosniff",
  });
  res.send(upload.image);
});

app.delete("/api/admin/uploads/:id", adminAuthMiddleware, async (req, res) => {
  const deleted = await deleteChatUpload(req.params.id);
  if (!deleted) return res.status(404).json({ error: "Image not found" });
  res.json({ ok: true });
});

app.get(/^\/(?!api)(?!pages\/).*/, (_req, res) => {
  res.sendFile(path.join(__dirname, "public", "index.html"));
});

app.use((err, _req, res, _next) => {
  console.error(err);
  res.status(500).json({ error: "Internal server error" });
});

async function start() {
  await initializeApplication();
  app.listen(PORT, () => {
    console.log(`AIMEA server running at http://localhost:${PORT}`);
    if (!process.env.OPENAI_API_KEY) {
      console.warn("OPENAI_API_KEY not set — AI chat uses fallback responses.");
    }
    if (!process.env.ADMIN_PASSWORD && process.env.NODE_ENV !== "production") {
      console.warn("ADMIN_PASSWORD not set — using development default (change before production).");
    }
  });
}

const isDirectRun = process.argv[1] && path.resolve(process.argv[1]) === path.resolve(__filename);

if (!process.env.VERCEL && isDirectRun) {
  start().catch((err) => {
    console.error("Failed to start server:", err);
    process.exit(1);
  });
}

export default app;
