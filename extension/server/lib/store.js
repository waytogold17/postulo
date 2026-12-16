// Local storage for the candidate profile and the application tracker.
// Everything stays on the user's machine, in plain JSON files.

import { promises as fs } from "node:fs";
import path from "node:path";
import os from "node:os";

export function resolveWorkspace() {
  const raw = (process.env.POSTULO_WORKSPACE || "").trim();
  // Unresolved template variables mean the host did not substitute them.
  if (raw && !raw.includes("${")) return raw;
  return path.join(os.homedir(), "Documents", "Postulo");
}

export async function ensureDir(dir) {
  await fs.mkdir(dir, { recursive: true });
  return dir;
}

async function readJson(file, fallback) {
  try {
    return JSON.parse(await fs.readFile(file, "utf8"));
  } catch (err) {
    if (err.code === "ENOENT") return fallback;
    throw new Error(`Cannot read ${path.basename(file)}: ${err.message}`);
  }
}

async function writeJson(file, data) {
  await ensureDir(path.dirname(file));
  const tmp = `${file}.tmp`;
  await fs.writeFile(tmp, JSON.stringify(data, null, 2), "utf8");
  await fs.rename(tmp, file);
}

export class Store {
  constructor(workspace) {
    this.workspace = workspace;
    this.dataDir = path.join(workspace, ".data");
    this.profileFile = path.join(this.dataDir, "profil.json");
    this.trackerFile = path.join(this.dataDir, "candidatures.json");
  }

  async getProfile() {
    return readJson(this.profileFile, null);
  }

  async saveProfile(profile) {
    const current = (await this.getProfile()) || {};
    const merged = {
      ...current,
      ...profile,
      updated_at: new Date().toISOString(),
    };
    await writeJson(this.profileFile, merged);
    return merged;
  }

  async listApplications() {
    return readJson(this.trackerFile, []);
  }

  async upsertApplication(entry) {
    const list = await this.listApplications();
    const now = new Date().toISOString();
    let item = entry.id ? list.find((a) => a.id === entry.id) : null;
    if (item) {
      Object.assign(item, entry, { updated_at: now });
      if (entry.status) {
        item.history = item.history || [];
        item.history.push({ status: entry.status, at: now });
      }
    } else {
      item = {
        id: `c${Date.now().toString(36)}`,
        status: "a_envoyer",
        created_at: now,
        updated_at: now,
        ...entry,
      };
      item.history = [{ status: item.status, at: now }];
      list.push(item);
    }
    await writeJson(this.trackerFile, list);
    return item;
  }
}
