import { getSettings } from "./admin-store.js";

export async function maintenanceMiddleware(req, res, next) {
  const path = req.path || "";
  if (path === "/api/health" || path === "/api/admin/settings/public") {
    return next();
  }
  if (path.startsWith("/api/admin")) {
    return next();
  }
  try {
    const settings = await getSettings();
    if (settings.maintenanceMode) {
      return res.status(503).json({ error: "Platform is in maintenance mode" });
    }
  } catch (e) {
    next(e);
    return;
  }
  next();
}

export async function emergencyEnabledMiddleware(req, res, next) {
  try {
    const settings = await getSettings();
    if (!settings.emergencySosEnabled) {
      return res.status(503).json({ error: "Emergency features are temporarily disabled" });
    }
  } catch (e) {
    next(e);
    return;
  }
  next();
}
