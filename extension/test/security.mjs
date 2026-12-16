// Security regression tests (offline).
import assert from "node:assert/strict";
import { isPublicAddress, validateUrl, safeGet } from "../server/lib/safefetch.js";
import { htmlToText } from "../server/lib/offers.js";

const blockedUrls = [
  "file:///etc/passwd",
  "ftp://example.com/x",
  "http://localhost/",
  "http://127.0.0.1/",
  "http://2130706433/",
  "http://0x7f.0.0.1/",
  "http://[::1]/",
  "http://[::ffff:127.0.0.1]/",
  "http://169.254.169.254/latest/meta-data/",
  "http://192.168.1.1/",
  "http://10.0.0.1/",
  "http://100.64.0.1/",
  "http://printer.local/",
  "http://router/",
  "https://user:pass@example.com/",
  "https://example.com:8443/",
  "https://example.com/" + "a".repeat(3000),
];
for (const u of blockedUrls) {
  assert.throws(() => validateUrl(u), undefined, `should block ${u.slice(0, 60)}`);
}
assert.equal(validateUrl("https://www.welcometothejungle.com/fr/jobs?q=1").hostname, "www.welcometothejungle.com");

for (const ip of ["127.0.0.1", "10.1.2.3", "172.20.0.1", "192.168.0.10", "169.254.1.1", "0.0.0.0", "::1", "fe80::1", "fd00::1", "::ffff:10.0.0.1", "224.0.0.1"]) {
  assert.equal(isPublicAddress(ip), false, ip);
}
for (const ip of ["8.8.8.8", "151.101.1.1", "2606:4700::1111"]) assert.equal(isPublicAddress(ip), true, ip);

await assert.rejects(() => safeGet("http://127.0.0.1:80/"), /interne/);

// Pathological HTML must be processed in linear time.
const t = Date.now();
htmlToText("<script".repeat(200000) + "<style".repeat(200000));
assert.ok(Date.now() - t < 2000, "htmlToText too slow on hostile input");

console.log(`security tests passed (${blockedUrls.length} blocked URLs)`);
