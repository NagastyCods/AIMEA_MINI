const USER_AGENT =
  process.env.OSM_USER_AGENT || "AIMEA-Emergency-App/1.0 (medical emergency assistant)";

function haversineKm(lat1, lon1, lat2, lon2) {
  const R = 6371;
  const dLat = ((lat2 - lat1) * Math.PI) / 180;
  const dLon = ((lon2 - lon1) * Math.PI) / 180;
  const a =
    Math.sin(dLat / 2) ** 2 +
    Math.cos((lat1 * Math.PI) / 180) *
      Math.cos((lat2 * Math.PI) / 180) *
      Math.sin(dLon / 2) ** 2;
  return R * 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a));
}

function formatCoords(lat, lon) {
  const latH = lat >= 0 ? "N" : "S";
  const lonH = lon >= 0 ? "E" : "W";
  return `${Math.abs(lat).toFixed(4)}° ${latH}, ${Math.abs(lon).toFixed(4)}° ${lonH}`;
}

function buildAddress(tags) {
  const parts = [
    tags["addr:housenumber"],
    tags["addr:street"],
    tags["addr:city"] || tags["addr:town"] || tags["addr:village"],
    tags["addr:state"],
  ].filter(Boolean);
  if (parts.length) return parts.join(", ");
  return tags["addr:full"] || tags["address"] || "";
}

function elementToHospital(el, userLat, userLon) {
  const lat = el.lat ?? el.center?.lat;
  const lon = el.lon ?? el.center?.lon;
  if (lat == null || lon == null) return null;
  const tags = el.tags || {};
  const dist = haversineKm(userLat, userLon, lat, lon);
  const phone = tags.phone || tags["contact:phone"] || tags["contact:mobile"] || "";
  return {
    name: tags.name || tags["name:en"] || "Medical facility",
    distance: `${dist.toFixed(1)} km`,
    distanceKm: dist,
    address: buildAddress(tags) || "Address not listed on OpenStreetMap",
    phone,
    lat,
    lon,
    type: tags.healthcare || tags.amenity || "hospital",
    open: tags.opening_hours ? !/closed|off/i.test(tags.opening_hours) : true,
    mapUrl: `https://www.openstreetmap.org/?mlat=${lat}&mlon=${lon}#map=17/${lat}/${lon}`,
    directionsUrl: `https://www.openstreetmap.org/directions?engine=fossgis_osrm_car&route=${userLat}%2C${userLon}%3B${lat}%2C${lon}`,
  };
}

export async function reverseGeocode(lat, lon) {
  const url = new URL("https://nominatim.openstreetmap.org/reverse");
  url.searchParams.set("lat", String(lat));
  url.searchParams.set("lon", String(lon));
  url.searchParams.set("format", "json");
  url.searchParams.set("addressdetails", "1");

  const res = await fetch(url, { headers: { "User-Agent": USER_AGENT } });
  if (!res.ok) throw new Error("Reverse geocode failed");
  const data = await res.json();
  const label =
    data.display_name ||
    [data.address?.road, data.address?.city || data.address?.town, data.address?.country]
      .filter(Boolean)
      .join(", ");
  return { label, coords: formatCoords(lat, lon), raw: data };
}

export async function findHospitalsNear(lat, lon, radiusKm = 10) {
  const radiusM = Math.min(Math.max(radiusKm, 1), 50) * 1000;
  const query = `[out:json][timeout:30];
(
  node["amenity"~"hospital|clinic"](around:${radiusM},${lat},${lon});
  way["amenity"~"hospital|clinic"](around:${radiusM},${lat},${lon});
);
out center tags 25;`;

  const endpoints = [
    "https://overpass-api.de/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
  ];

  let data = null;
  let lastErr = null;

  for (const endpoint of endpoints) {
    try {
      const res = await fetch(endpoint, {
        method: "POST",
        headers: {
          "Content-Type": "application/x-www-form-urlencoded",
          Accept: "application/json",
          "User-Agent": USER_AGENT,
        },
        body: `data=${encodeURIComponent(query)}`,
      });
      if (!res.ok) {
        const text = await res.text();
        lastErr = `${endpoint} ${res.status}: ${text.slice(0, 120)}`;
        continue;
      }
      data = await res.json();
      break;
    } catch (e) {
      lastErr = e.message;
    }
  }

  if (!data) {
    console.error("Overpass error:", lastErr);
    throw new Error("OpenStreetMap hospital search failed");
  }

  const hospitals = (data.elements || [])
    .map((el) => elementToHospital(el, lat, lon))
    .filter(Boolean)
    .sort((a, b) => a.distanceKm - b.distanceKm)
    .slice(0, 15);

  return {
    hospitals,
    radius: radiusKm,
    center: { lat, lon },
    source: "openstreetmap",
  };
}

export { formatCoords, haversineKm };
