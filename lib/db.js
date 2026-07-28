import { MongoClient } from "mongodb";

const uri = (process.env.MONGODB_URI || "mongodb://127.0.0.1:27017/aimea").trim();

const PLACEHOLDER_PATTERN = /<(db_username|password)>|REPLACE_WITH_ATLAS_USERNAME|YOUR_MONGODB_USER/i;

function assertValidUri(connectionUri) {
  if (PLACEHOLDER_PATTERN.test(connectionUri)) {
    throw new Error(
      "MONGODB_URI contains a placeholder username. In MongoDB Atlas go to Database Access, create or open a database user, and put that exact username in MONGODB_URI (not your Atlas login email).",
    );
  }
}

function redactUri(connectionUri) {
  return connectionUri.replace(/\/\/([^:@/]+):([^@/]+)@/, "//***:***@");
}

let client;
let db;
const startTime = Date.now();

export function getServerStartTime() {
  return startTime;
}

export async function connectMongo() {
  if (db) return db;
  assertValidUri(uri);
  client = new MongoClient(uri);
  try {
    await client.connect();
  } catch (err) {
    if (err?.code === 8000 || err?.codeName === "AtlasError") {
      console.error("\nMongoDB Atlas authentication failed. Check:");
      console.error("  • Database Access username and password in MONGODB_URI (not Atlas account email)");
      console.error("  • URL-encode special characters in the password (@ # : / ? → %40 %23 %3A %2F %3F)");
      console.error("  • Network Access allows your IP (or 0.0.0.0/0 for development)");
      console.error(`  • Connection: ${redactUri(uri)}\n`);
    }
    throw err;
  }
  db = client.db();
  await ensureIndexes();
  await seedPlatform();
  console.log(`MongoDB connected (${uri.replace(/\/\/.*@/, "//***@")})`);
  return db;
}

export function getDb() {
  if (!db) throw new Error("MongoDB not connected. Call connectMongo() first.");
  return db;
}

async function ensureIndexes() {
  const database = getDb();
  await database.collection("users").createIndex({ email: 1 }, { unique: true });
  await database.collection("user_sessions").createIndex({ token: 1 }, { unique: true });
  await database.collection("user_sessions").createIndex({ expiresAt: 1 }, { expireAfterSeconds: 0 });
  await database.collection("admin_sessions").createIndex({ token: 1 }, { unique: true });
  await database.collection("admin_sessions").createIndex({ expiresAt: 1 }, { expireAfterSeconds: 0 });
  await database.collection("activity_log").createIndex({ at: -1 });
  await database.collection("contact_messages").createIndex({ at: -1 });
  await database.collection("chat_uploads").createIndex({ at: -1 });
  await database.collection("chat_uploads").createIndex({ expiresAt: 1 }, { expireAfterSeconds: 0 });
}

async function seedPlatform() {
  const database = getDb();
  const platform = database.collection("platform");
  await platform.updateOne(
    { _id: "platform" },
    {
      $setOnInsert: {
        settings: {
          maintenanceMode: false,
          aiChatEnabled: true,
          emergencySosEnabled: true,
        },
        stats: {
          chatRequests: 0,
          contactMessages: 0,
          userLogins: 0,
          hospitalSearches: 0,
          registrations: 0,
          sosActivations: 0,
          ambulanceRequests: 0,
        },
        startedAt: new Date(),
      },
    },
    { upsert: true },
  );

  const activityCount = await database.collection("activity_log").countDocuments();
  if (activityCount === 0) {
    await database.collection("activity_log").insertMany([
      {
        id: `sys-${Date.now()}`,
        type: "system",
        summary: "AIMEA platform connected to MongoDB",
        meta: {},
        at: new Date(),
      },
      {
        id: `sys-${Date.now() + 1}`,
        type: "emergency",
        summary: "SOS standby — all regions nominal",
        meta: { severity: "info" },
        at: new Date(),
      },
    ]);
  }
}

export async function closeMongo() {
  if (client) {
    await client.close();
    client = undefined;
    db = undefined;
  }
}
