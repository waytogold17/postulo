// Job offer retrieval: fetch a posting from a URL, or search
// apprenticeship offers through the public La bonne alternance API.

import { safeGet } from "./safefetch.js";

const UA =
  "Mozilla/5.0 (compatible; Postulo/0.1; +https://github.com/waytogold17/postulo)";

const LBA_BASE = "https://api.apprentissage.beta.gouv.fr/api";

function decodeEntities(s) {
  return s
    .replace(/&nbsp;/g, " ")
    .replace(/&amp;/g, "&")
    .replace(/&lt;/g, "<")
    .replace(/&gt;/g, ">")
    .replace(/&quot;/g, '"')
    .replace(/&#39;|&apos;/g, "'")
    .replace(/&#(\d+);/g, (_, n) => String.fromCodePoint(Number(n)));
}

const MAX_HTML = 1024 * 1024;

// Linear-time removal of <tag>...</tag> blocks (no backtracking regex on
// attacker-controlled input).
function stripBlocks(html, tags) {
  const lower = html.replace(/[A-Z]/g, (c) => c.toLowerCase());
  let out = "";
  let i = 0;
  while (i < html.length) {
    let next = -1;
    let tag = "";
    for (const t of tags) {
      const k = lower.indexOf(`<${t}`, i);
      if (k !== -1 && (next === -1 || k < next)) {
        next = k;
        tag = t;
      }
    }
    if (next === -1) {
      out += html.slice(i);
      break;
    }
    out += html.slice(i, next) + " ";
    const close = lower.indexOf(`</${tag}`, next);
    if (close === -1) break;
    const gt = lower.indexOf(">", close);
    i = gt === -1 ? html.length : gt + 1;
  }
  return out;
}

function extractJsonLd(html) {
  const lower = html.replace(/[A-Z]/g, (c) => c.toLowerCase());
  const blocks = [];
  let i = 0;
  while (blocks.length < 20) {
    const k = lower.indexOf("application/ld+json", i);
    if (k === -1) break;
    const start = lower.indexOf(">", k);
    const end = lower.indexOf("</script", start);
    if (start === -1 || end === -1) break;
    blocks.push(html.slice(start + 1, end));
    i = end;
  }
  return blocks;
}

export function htmlToText(input, depth = 0) {
  const html = String(input).slice(0, MAX_HTML);
  // Prefer structured JobPosting data when the page exposes it.
  if (depth === 0) {
    for (const raw of extractJsonLd(html)) {
      try {
        const data = JSON.parse(raw);
        const items = Array.isArray(data) ? data : data["@graph"] || [data];
        const job = items.find((x) => x && x["@type"] === "JobPosting");
        if (job) {
          const org = job.hiringOrganization?.name || "";
          const loc = job.jobLocation?.address?.addressLocality || "";
          const desc = htmlToText(String(job.description || ""), 1);
          return [`Titre : ${job.title || ""}`, `Entreprise : ${org}`, `Lieu : ${loc}`, "", desc].join("\n").trim();
        }
      } catch {
        // Ignore malformed JSON-LD blocks.
      }
    }
  }
  const text = stripBlocks(html, ["script", "style", "noscript", "svg", "header", "footer", "nav"])
    .replace(/<br\s*\/?>/gi, "\n")
    .replace(/<\/(p|div|li|h[1-6]|tr|section)>/gi, "\n")
    .replace(/<li[^>]*>/gi, "- ")
    .replace(/<[^>]*>/g, " ");
  return decodeEntities(text)
    .split("\n")
    .map((l) => l.replace(/\s+/g, " ").trim())
    .filter(Boolean)
    .join("\n");
}

export async function fetchOffer(url) {
  const res = await safeGet(url, { "User-Agent": UA, "Accept-Language": "fr-FR,fr;q=0.9", Accept: "text/html,text/plain" });
  if (res.status < 200 || res.status >= 300) {
    throw new Error(
      `Le site a refusé la lecture (HTTP ${res.status}). Demande à l'utilisateur de copier-coller le texte de l'offre.`
    );
  }
  const text = htmlToText(res.body).slice(0, 20000);
  if (text.length < 300) {
    throw new Error(
      "La page ne contient presque pas de texte lisible (site dynamique ou protégé). Demande à l'utilisateur de copier-coller le texte de l'offre."
    );
  }
  return text;
}

function pick(obj, pathStr) {
  return pathStr.split(".").reduce((o, k) => (o == null ? undefined : o[k]), obj);
}

function compactJob(j) {
  const desc = String(pick(j, "offer.description") || "");
  return {
    id: pick(j, "identifier.id") || pick(j, "identifier.partner_job_id") || null,
    titre: pick(j, "offer.title") || null,
    entreprise:
      pick(j, "workplace.brand") || pick(j, "workplace.name") || pick(j, "workplace.legal_name") || null,
    lieu: pick(j, "workplace.location.address") || null,
    contrat: pick(j, "contract.type") || null,
    debut: pick(j, "contract.start") || null,
    duree_mois: pick(j, "contract.duration") || null,
    diplome_vise: pick(j, "offer.target_diploma.label") || null,
    lien: pick(j, "apply.url") || null,
    source: pick(j, "identifier.partner_label") || null,
    extrait: desc.length > 600 ? `${desc.slice(0, 600)}...` : desc,
  };
}

export async function searchApprenticeships(token, params) {
  if (!token || token.includes("${")) {
    throw new Error(
      "Aucun jeton La bonne alternance configuré. Il est gratuit : créer un compte sur https://api.apprentissage.beta.gouv.fr puis le coller dans les réglages de l'extension Postulo (Claude Desktop) ou relancer install.sh avec --lba-token (Linux). En attendant, l'utilisateur peut coller des liens ou des textes d'offres."
    );
  }
  const qs = new URLSearchParams();
  if (params.romes?.length) qs.set("romes", params.romes.join(","));
  if (params.rncp) qs.set("rncp", params.rncp);
  if (params.latitude != null && params.longitude != null) {
    qs.set("latitude", String(params.latitude));
    qs.set("longitude", String(params.longitude));
    qs.set("radius", String(params.radius_km ?? 30));
  }
  if (params.target_diploma_level) qs.set("target_diploma_level", params.target_diploma_level);
  for (const d of params.departements || []) qs.append("departements", d);

  const res = await fetch(`${LBA_BASE}/job/v1/search?${qs}`, {
    headers: { Authorization: `Bearer ${token}`, "User-Agent": UA },
    signal: AbortSignal.timeout(30000),
  });
  if (res.status === 401 || res.status === 403) {
    throw new Error("Jeton La bonne alternance refusé : vérifier qu'il est bien copié dans les réglages.");
  }
  if (!res.ok) {
    const body = (await res.text()).slice(0, 300);
    throw new Error(`Recherche impossible (HTTP ${res.status}) : ${body}`);
  }
  const data = await res.json();
  const jobs = (data.jobs || []).map(compactJob);
  const limit = Math.min(Math.max(params.limit ?? 20, 1), 50);
  return {
    total: jobs.length,
    offres: jobs.slice(0, limit),
    avertissements: data.warnings || [],
  };
}
