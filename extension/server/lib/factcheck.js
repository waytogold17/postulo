// Lightweight fidelity check: flags numbers and technical-looking terms that
// appear in the generated resume or letter but nowhere in the stored profile.
// It is a safety net against invented facts, not a full verification.

const STOP = new Set([
  "CV", "PROFIL", "LE", "LA", "LES", "DE", "DES", "DU", "ET", "EN", "UN", "UNE", "AU", "AUX",
  "POUR", "AVEC", "SUR", "DANS", "PAR", "MON", "MA", "MES", "JE", "NOUS", "VOUS", "IL", "ELLE",
  "SEPTEMBRE", "OCTOBRE", "NOVEMBRE", "DECEMBRE", "JANVIER", "FEVRIER", "MARS", "AVRIL", "MAI",
  "JUIN", "JUILLET", "AOUT", "MADAME", "MONSIEUR", "CORDIALEMENT", "OBJET", "BAC",
]);

function norm(s) {
  return String(s)
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .toLowerCase();
}

function collectStrings(value, out = []) {
  if (value == null) return out;
  if (typeof value === "string") out.push(value);
  else if (Array.isArray(value)) value.forEach((v) => collectStrings(v, out));
  else if (typeof value === "object") Object.values(value).forEach((v) => collectStrings(v, out));
  else out.push(String(value));
  return out;
}

function claimsFrom(text) {
  const claims = new Set();
  // Numbers with optional unit: 30%, 120k, 3 ans, x10
  for (const m of text.matchAll(/(?<![\w.])(\d+(?:[.,]\d+)?)\s?(%|k€|k|M€|€|x)?/g)) {
    const n = m[1];
    if (/^(19|20)\d{2}$/.test(n)) continue; // years are checked through dates elsewhere
    if (n.length === 1 && !m[2]) continue; // single digits are mostly noise
    claims.add(m[2] ? `${n}${m[2]}` : n);
  }
  // Acronyms and tool-like tokens: ISO, SQL, Node.js, C++, Power BI pieces
  for (const m of text.matchAll(/\b([A-Z][A-Za-z0-9]*[A-Z0-9][A-Za-z0-9+#.]*|[A-Za-z]+\.(?:js|io|net)|C\+\+|C#)\b/g)) {
    const t = m[1].replace(/\.$/, "");
    if (t.length < 2 || STOP.has(t.toUpperCase())) continue;
    claims.add(t);
  }
  return claims;
}

export function findUnsupportedClaims(cv, profile, letter, allowed = []) {
  const profileText = norm(collectStrings([profile, allowed]).join(" \n "));
  const profileNumbers = new Set([...profileText.matchAll(/\d+(?:[.,]\d+)?/g)].map((m) => m[0].replace(",", ".")));
  const generated = [cv, letter]
    .filter(Boolean)
    .map((d) => collectStrings({ ...d, contact: undefined, sender: undefined, recipient: undefined, date: undefined }).join("\n"))
    .join("\n");

  const missing = [];
  for (const claim of claimsFrom(generated)) {
    const c = norm(claim);
    const isNumber = /^\d/.test(c);
    const found = isNumber
      ? profileNumbers.has(c.replace(/[%€kmx]+$/g, "").replace(",", "."))
      : profileText.includes(c);
    if (!found) missing.push(claim);
  }
  return missing.slice(0, 40).map((m) => `"${m}" n'apparaît pas dans le profil : à confirmer par l'utilisateur ou à retirer.`);
}
