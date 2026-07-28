import crypto from "crypto";
import { getDb } from "./db.js";

const SESSION_TTL_MS = 8 * 60 * 60 * 1000;

function adminPassword() {
  const configured = process.env.ADMIN_PASSWORD;
  if (configured) return configured;
  if (process.env.NODE_ENV === "production") {
    throw new Error("ADMIN_PASSWORD must be set when NODE_ENV=production");
  }
  return "aimea-admin";
}

function sessionExpiry() {
  return new Date(Date.now() + SESSION_TTL_MS);
}

function verifyAdminPassword(input) {
  const expected = adminPassword();
  const a = crypto.createHash("sha256").update(String(input)).digest();
  const b = crypto.createHash("sha256").update(expected).digest();
  return crypto.timingSafeEqual(a, b);
}

export function assertAdminConfigured() {
  adminPassword();
}

export async function adminLogin(password) {
  if (!verifyAdminPassword(password)) {
    return { ok: false, error: "Invalid admin password" };
  }
  const token = crypto.randomBytes(32).toString("hex");
  const db = getDb();
  await db.collection("admin_sessions").insertOne({
    token,
    createdAt: new Date(),
    expiresAt: sessionExpiry(),
  });
  return { ok: true, token };
}

export async function verifyAdminToken(token) {
  if (!token) return false;
  const db = getDb();
  const session = await db.collection("admin_sessions").findOne({
    token,
    expiresAt: { $gt: new Date() },
  });
  return Boolean(session);
}

export async function adminLogout(token) {
  if (!token) return;
  const db = getDb();
  await db.collection("admin_sessions").deleteOne({ token });
}

export async function adminAuthMiddleware(req, res, next) {
  try {
    const header = req.headers.authorization || "";
    const token = header.startsWith("Bearer ") ? header.slice(7) : "";
    if (!(await verifyAdminToken(token))) {
      return res.status(401).json({ error: "Admin authentication required" });
    }
    req.adminToken = token;
    next();
  } catch (e) {
    next(e);
  }
}
