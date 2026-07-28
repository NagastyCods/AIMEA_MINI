import { getDb, getServerStartTime } from "./db.js";
import { Binary, ObjectId } from "mongodb";

const MAX_LOG = 150;

async function incrementStat(key) {
  const db = getDb();
  await db.collection("platform").updateOne(
    { _id: "platform" },
    { $inc: { [`stats.${key}`]: 1 } },
  );
}

export async function recordEvent(type, summary, meta = {}) {
  const db = getDb();
  await db.collection("activity_log").insertOne({
    id: `${Date.now()}-${Math.random().toString(36).slice(2, 8)}`,
    type,
    summary,
    meta,
    at: new Date(),
  });
  const count = await db.collection("activity_log").countDocuments();
  if (count > MAX_LOG) {
    const excess = count - MAX_LOG;
    const oldest = await db
      .collection("activity_log")
      .find()
      .sort({ at: 1 })
      .limit(excess)
      .project({ _id: 1 })
      .toArray();
    if (oldest.length) {
      await db.collection("activity_log").deleteMany({
        _id: { $in: oldest.map((d) => d._id) },
      });
    }
  }
}

export async function recordContact({ name, email, subject, message }) {
  await incrementStat("contactMessages");
  const entry = {
    id: `C-${Date.now()}`,
    name,
    email,
    subject,
    message: message.slice(0, 500),
    at: new Date(),
    status: "new",
  };
  const db = getDb();
  await db.collection("contact_messages").insertOne(entry);
  await recordEvent("contact", `Contact form: ${subject}`, { email, name });
  return entry;
}

export async function recordChat(messagePreview) {
  await incrementStat("chatRequests");
  await recordEvent("chat", "AI chat message", {
    preview: messagePreview.slice(0, 80),
  });
}

export async function recordChatUpload({ email, message, imageDataUrl }) {
  const match = imageDataUrl.match(/^data:(image\/(?:jpeg|png|gif|webp));base64,(.+)$/is);
  if (!match) throw new Error("Invalid chat upload");

  const retentionDays = Math.max(1, Number(process.env.IMAGE_RETENTION_DAYS) || 30);
  const at = new Date();
  const expiresAt = new Date(at.getTime() + retentionDays * 24 * 60 * 60 * 1000);
  const imageBuffer = Buffer.from(match[2], "base64");
  const db = getDb();
  const result = await db.collection("chat_uploads").insertOne({
    email,
    message: String(message || "").slice(0, 500),
    mimeType: match[1],
    image: new Binary(imageBuffer),
    size: imageBuffer.length,
    at,
    expiresAt,
  });
  await recordEvent("chat", "Injury image uploaded", {
    email,
    uploadId: result.insertedId.toHexString(),
  });
  return result.insertedId.toHexString();
}

export async function listChatUploads() {
  const db = getDb();
  const rows = await db
    .collection("chat_uploads")
    .find({}, { projection: { image: 0 } })
    .sort({ at: -1 })
    .limit(30)
    .toArray();
  return rows.map((row) => ({
    id: row._id.toHexString(),
    email: row.email,
    message: row.message,
    mimeType: row.mimeType,
    size: row.size,
    at: row.at instanceof Date ? row.at.toISOString() : row.at,
    expiresAt: row.expiresAt instanceof Date ? row.expiresAt.toISOString() : row.expiresAt,
  }));
}

export async function getChatUploadImage(id) {
  if (!ObjectId.isValid(id)) return null;
  const db = getDb();
  const row = await db.collection("chat_uploads").findOne(
    { _id: new ObjectId(id) },
    { projection: { image: 1, mimeType: 1 } },
  );
  if (!row?.image) return null;
  const bytes = row.image instanceof Binary ? row.image.buffer : row.image;
  return { mimeType: row.mimeType, image: Buffer.from(bytes) };
}

export async function deleteChatUpload(id) {
  if (!ObjectId.isValid(id)) return false;
  const db = getDb();
  const result = await db.collection("chat_uploads").deleteOne({ _id: new ObjectId(id) });
  return result.deletedCount === 1;
}

export async function recordHospitalSearch(lat, lon, radius, count) {
  await incrementStat("hospitalSearches");
  await recordEvent("hospitals", `Hospital search (${count} results)`, { lat, lon, radius });
}

export async function recordLogin(email) {
  await incrementStat("userLogins");
  await recordEvent("auth", "User sign-in", { email });
}

export async function recordRegistration(email) {
  await incrementStat("registrations");
  await recordEvent("auth", "New registration", { email });
}

const SYMPTOM_LABELS = {
  chest: "Chest Pain",
  breath: "Breathing Difficulty",
  bleed: "Severe Bleeding",
  unconscious: "Unconscious Person",
  burn: "Burn Injury",
  fracture: "Fracture / Bone",
};

export async function recordSosActivation(meta = {}) {
  await incrementStat("sosActivations");
  await recordEvent("emergency", "SOS activated", meta);
}

export async function recordAmbulanceRequest(meta = {}) {
  await incrementStat("ambulanceRequests");
  await recordEvent("emergency", "Ambulance requested", meta);
}

export async function recordSymptomCheck(symptoms, meta = {}) {
  const labels = symptoms.map((s) => SYMPTOM_LABELS[s] || s);
  await recordEvent("emergency", `Symptom check: ${labels.join(", ")}`, { symptoms, ...meta });
}

export async function getUserDashboard(email) {
  const db = getDb();
  const platform = await db.collection("platform").findOne({ _id: "platform" });
  const stats = platform?.stats || {};

  const emergencyEvents = await db
    .collection("activity_log")
    .find({ type: "emergency" })
    .sort({ at: -1 })
    .limit(15)
    .toArray();

  const userAuthEvents = await db
    .collection("activity_log")
    .find({ type: "auth", "meta.email": email })
    .sort({ at: -1 })
    .limit(5)
    .toArray();

  const activeSos = emergencyEvents.filter((e) => e.summary?.includes("SOS activated")).length;
  const ambulanceEnRoute = emergencyEvents.filter((e) =>
    e.summary?.includes("Ambulance requested"),
  ).length;

  return {
    stats: {
      activeAlerts: activeSos,
      ambulancesEnRoute: ambulanceEnRoute,
      chatSessions: stats.chatRequests ?? 0,
      hospitalSearches: stats.hospitalSearches ?? 0,
    },
    notifications: [...emergencyEvents, ...userAuthEvents]
      .sort((a, b) => new Date(b.at) - new Date(a.at))
      .slice(0, 12)
      .map(formatActivity),
    emergencyHistory: emergencyEvents.slice(0, 8).map(formatActivity),
  };
}

export async function getSettings() {
  const db = getDb();
  const doc = await db.collection("platform").findOne({ _id: "platform" });
  return doc?.settings || {
    maintenanceMode: false,
    aiChatEnabled: true,
    emergencySosEnabled: true,
  };
}

export async function updateSettings(partial) {
  const allowed = ["maintenanceMode", "aiChatEnabled", "emergencySosEnabled"];
  const set = {};
  for (const key of allowed) {
    if (typeof partial[key] === "boolean") set[`settings.${key}`] = partial[key];
  }
  if (Object.keys(set).length) {
    const db = getDb();
    await db.collection("platform").updateOne({ _id: "platform" }, { $set: set });
  }
  const settings = await getSettings();
  await recordEvent("admin", "Platform settings updated", { ...settings });
  return settings;
}

export async function markContactRead(id) {
  const db = getDb();
  const row = await db.collection("contact_messages").findOneAndUpdate(
    { id },
    { $set: { status: "read" } },
    { returnDocument: "after" },
  );
  return row ? formatContact(row) : null;
}

function formatActivity(row) {
  return {
    id: row.id,
    type: row.type,
    summary: row.summary,
    meta: row.meta || {},
    at: row.at instanceof Date ? row.at.toISOString() : row.at,
  };
}

function formatContact(row) {
  return {
    id: row.id,
    name: row.name,
    email: row.email,
    subject: row.subject,
    message: row.message,
    at: row.at instanceof Date ? row.at.toISOString() : row.at,
    status: row.status,
  };
}

export async function getOverview() {
  const db = getDb();
  const platform = await db.collection("platform").findOne({ _id: "platform" });
  const activityLog = await db
    .collection("activity_log")
    .find()
    .sort({ at: -1 })
    .limit(40)
    .toArray();
  const contactInbox = await db
    .collection("contact_messages")
    .find()
    .sort({ at: -1 })
    .limit(20)
    .toArray();

  return {
    stats: platform?.stats || {
      chatRequests: 0,
      contactMessages: 0,
      userLogins: 0,
      hospitalSearches: 0,
      registrations: 0,
      sosActivations: 0,
      ambulanceRequests: 0,
    },
    settings: platform?.settings || {
      maintenanceMode: false,
      aiChatEnabled: true,
      emergencySosEnabled: true,
    },
    activityLog: activityLog.map(formatActivity),
    contactInbox: contactInbox.map(formatContact),
    uptimeSeconds: Math.floor((Date.now() - getServerStartTime()) / 1000),
  };
}
