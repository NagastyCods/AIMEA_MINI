import crypto from "crypto";
import { getDb } from "./db.js";
import { hashPassword, verifyPassword } from "./password.js";

const SESSION_TTL_MS = 7 * 24 * 60 * 60 * 1000;

function sessionExpiry() {
  return new Date(Date.now() + SESSION_TTL_MS);
}

export async function registerUser({ username, email, password }) {
  const db = getDb();
  const normalizedEmail = email.trim().toLowerCase();
  const existing = await db.collection("users").findOne({ email: normalizedEmail });
  if (existing) {
    return { ok: false, error: "An account with this email already exists" };
  }
  const passwordHash = await hashPassword(password);
  const user = {
    email: normalizedEmail,
    username: username.trim(),
    passwordHash,
    createdAt: new Date(),
  };
  await db.collection("users").insertOne(user);
  const token = await createUserSession({
    email: user.email,
    username: user.username,
  });
  return {
    ok: true,
    user: { email: user.email, username: user.username },
    token,
  };
}

export async function loginUser({ email, password }) {
  const db = getDb();
  const normalizedEmail = email.trim().toLowerCase();
  const doc = await db.collection("users").findOne({ email: normalizedEmail });
  if (!doc) {
    return { ok: false, error: "Invalid email or password" };
  }
  const valid = await verifyPassword(password, doc.passwordHash);
  if (!valid) {
    return { ok: false, error: "Invalid email or password" };
  }
  const token = await createUserSession({
    email: doc.email,
    username: doc.username,
  });
  return {
    ok: true,
    user: { email: doc.email, username: doc.username },
    token,
  };
}

export async function createUserSession(user) {
  const db = getDb();
  const token = crypto.randomBytes(32).toString("hex");
  await db.collection("user_sessions").insertOne({
    token,
    email: user.email,
    username: user.username,
    createdAt: new Date(),
    expiresAt: sessionExpiry(),
  });
  return token;
}

export async function verifyUserToken(token) {
  if (!token) return null;
  const db = getDb();
  const session = await db.collection("user_sessions").findOne({
    token,
    expiresAt: { $gt: new Date() },
  });
  if (!session) return null;
  return { email: session.email, username: session.username };
}

export async function logoutUser(token) {
  if (!token) return;
  const db = getDb();
  await db.collection("user_sessions").deleteOne({ token });
}

export async function updateUserProfile(email, { username, password }) {
  const db = getDb();
  const update = {};
  if (typeof username === "string" && username.trim()) {
    update.username = username.trim();
  }
  if (password != null && String(password).length > 0) {
    if (String(password).length < 8) {
      return { ok: false, error: "Password must be at least 8 characters" };
    }
    update.passwordHash = await hashPassword(password);
  }
  if (!Object.keys(update).length) {
    return { ok: false, error: "Nothing to update" };
  }
  const result = await db.collection("users").updateOne({ email }, { $set: update });
  if (result.matchedCount === 0) {
    return { ok: false, error: "User not found" };
  }
  const doc = await db.collection("users").findOne({ email });
  if (update.username) {
    await db.collection("user_sessions").updateMany({ email }, { $set: { username: doc.username } });
  }
  return {
    ok: true,
    user: { email: doc.email, username: doc.username },
  };
}

export async function userAuthMiddleware(req, res, next) {
  try {
    const header = req.headers.authorization || "";
    const token = header.startsWith("Bearer ") ? header.slice(7) : "";
    const user = await verifyUserToken(token);
    if (!user) {
      return res.status(401).json({ error: "Sign in required to use this feature" });
    }
    req.user = user;
    req.userToken = token;
    next();
  } catch (e) {
    next(e);
  }
}
