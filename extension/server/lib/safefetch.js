// Hardened HTTP GET for untrusted URLs.
// - http/https only, default ports only, no credentials in the URL
// - every DNS answer is checked inside the socket lookup itself, so a host
//   cannot resolve to a public IP at validation time and a private one at
//   connection time (DNS rebinding)
// - redirects are followed manually and each hop is re-validated
// - response size, content type and total time are bounded

import http from "node:http";
import https from "node:https";
import dns from "node:dns";
import net from "node:net";

const MAX_URL_LENGTH = 2048;
const MAX_REDIRECTS = 5;
const MAX_BYTES = 3 * 1024 * 1024;
const TIMEOUT_MS = 20000;

function ipv4ToInt(ip) {
  return ip.split(".").reduce((acc, o) => (acc << 8) + Number(o), 0) >>> 0;
}

const V4_BLOCKS = [
  ["0.0.0.0", 8],
  ["10.0.0.0", 8],
  ["100.64.0.0", 10],
  ["127.0.0.0", 8],
  ["169.254.0.0", 16],
  ["172.16.0.0", 12],
  ["192.0.0.0", 24],
  ["192.0.2.0", 24],
  ["192.168.0.0", 16],
  ["198.18.0.0", 15],
  ["198.51.100.0", 24],
  ["203.0.113.0", 24],
  ["224.0.0.0", 4],
  ["240.0.0.0", 4],
].map(([base, bits]) => [ipv4ToInt(base), bits]);

export function isPublicAddress(ip) {
  const family = net.isIP(ip);
  if (family === 4) {
    const n = ipv4ToInt(ip);
    return !V4_BLOCKS.some(([base, bits]) => {
      const mask = bits === 0 ? 0 : (0xffffffff << (32 - bits)) >>> 0;
      return (n & mask) === (base & mask);
    });
  }
  if (family === 6) {
    const a = ip.toLowerCase();
    if (a === "::" || a === "::1") return false;
    const mapped = a.match(/^::ffff:(\d+\.\d+\.\d+\.\d+)$/);
    if (mapped) return isPublicAddress(mapped[1]);
    if (a.startsWith("::ffff:")) return false;
    const first = parseInt(a.split(":")[0] || "0", 16);
    if ((first & 0xfe00) === 0xfc00) return false; // fc00::/7 unique local
    if ((first & 0xffc0) === 0xfe80) return false; // fe80::/10 link local
    if ((first & 0xff00) === 0xff00) return false; // ff00::/8 multicast
    if (a.startsWith("64:ff9b:") || a.startsWith("2001:db8:")) return false;
    return true;
  }
  return false;
}

// DNS lookup used by the socket: rejects any non-public answer.
function guardedLookup(hostname, options, callback) {
  dns.lookup(hostname, { ...options, all: true }, (err, addresses) => {
    if (err) return callback(err);
    const list = Array.isArray(addresses) ? addresses : [{ address: addresses, family: options.family || 4 }];
    const bad = list.find((a) => !isPublicAddress(a.address));
    if (bad || list.length === 0) {
      const e = new Error("Adresse réseau interne refusée.");
      e.code = "EBLOCKED";
      return callback(e);
    }
    if (options.all) return callback(null, list);
    return callback(null, list[0].address, list[0].family);
  });
}

export function validateUrl(raw) {
  if (typeof raw !== "string" || raw.length > MAX_URL_LENGTH) throw new Error("Lien trop long ou invalide.");
  let u;
  try {
    u = new URL(raw);
  } catch {
    throw new Error("Lien invalide.");
  }
  if (u.protocol !== "http:" && u.protocol !== "https:") throw new Error("Seuls les liens http(s) sont acceptés.");
  if (u.username || u.password) throw new Error("Les liens contenant des identifiants sont refusés.");
  if (u.port && !((u.protocol === "https:" && u.port === "443") || (u.protocol === "http:" && u.port === "80"))) {
    throw new Error("Port non standard refusé.");
  }
  const host = u.hostname.replace(/^\[|\]$/g, "");
  if (net.isIP(host) && !isPublicAddress(host)) throw new Error("Adresse réseau interne refusée.");
  if (/^(localhost|.*\.localhost|.*\.local|.*\.internal|.*\.lan|.*\.home\.arpa)$/i.test(host)) {
    throw new Error("Nom d'hôte local refusé.");
  }
  if (!host.includes(".") && !net.isIP(host)) throw new Error("Nom d'hôte invalide.");
  return u;
}

function getOnce(u, headers) {
  return new Promise((resolve, reject) => {
    const mod = u.protocol === "https:" ? https : http;
    const req = mod.get(
      u,
      { headers, lookup: guardedLookup, timeout: TIMEOUT_MS, agent: false },
      (res) => {
        const status = res.statusCode || 0;
        if (status >= 300 && status < 400 && res.headers.location) {
          res.resume();
          return resolve({ redirect: res.headers.location, status });
        }
        const type = String(res.headers["content-type"] || "");
        if (status >= 200 && status < 300 && type && !/text\/html|text\/plain|application\/xhtml|application\/(ld\+)?json/i.test(type)) {
          res.destroy();
          return reject(new Error(`Type de contenu non pris en charge (${type.split(";")[0]}).`));
        }
        const declared = Number(res.headers["content-length"] || 0);
        if (declared > MAX_BYTES) {
          res.destroy();
          return reject(new Error("Page trop volumineuse."));
        }
        const chunks = [];
        let size = 0;
        res.on("data", (c) => {
          size += c.length;
          if (size > MAX_BYTES) {
            res.destroy();
            reject(new Error("Page trop volumineuse."));
          } else chunks.push(c);
        });
        res.on("end", () => resolve({ status, body: Buffer.concat(chunks).toString("utf8") }));
        res.on("error", reject);
      }
    );
    req.on("timeout", () => req.destroy(new Error("Délai dépassé.")));
    req.on("error", (e) => reject(e.code === "EBLOCKED" ? new Error("Adresse réseau interne refusée.") : e));
  });
}

export async function safeGet(rawUrl, headers = {}) {
  let u = validateUrl(rawUrl);
  const deadline = Date.now() + TIMEOUT_MS * 2;
  for (let hop = 0; hop <= MAX_REDIRECTS; hop++) {
    if (Date.now() > deadline) throw new Error("Délai dépassé.");
    const r = await getOnce(u, headers);
    if (r.redirect) {
      u = validateUrl(new URL(r.redirect, u).toString());
      continue;
    }
    return { status: r.status, body: r.body, finalUrl: u.toString() };
  }
  throw new Error("Trop de redirections.");
}
