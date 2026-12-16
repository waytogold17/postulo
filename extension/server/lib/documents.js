// Word document generation for the three deliverables of an application:
// tailored resume, cover letter and interview preparation sheet.
// Layout is single column, no tables, no images: ATS-safe and easy to edit.

import {
  AlignmentType,
  BorderStyle,
  Document,
  ExternalHyperlink,
  LevelFormat,
  Packer,
  Paragraph,
  TabStopPosition,
  TabStopType,
  TextRun,
} from "docx";

const FONT = "Calibri";
const TEXT = "262626";
const ACCENT = "1F4E79";
const MUTED = "595959";

const numbering = {
  config: [
    {
      reference: "bullets",
      levels: [
        {
          level: 0,
          format: LevelFormat.BULLET,
          text: "\u2022",
          alignment: AlignmentType.LEFT,
          style: { paragraph: { indent: { left: 360, hanging: 220 } } },
        },
      ],
    },
  ],
};

const baseStyles = {
  default: {
    document: { run: { font: FONT, size: 21, color: TEXT } },
  },
};

const page = {
  page: {
    size: { width: 11906, height: 16838 },
    margin: { top: 850, bottom: 850, left: 1000, right: 1000 },
  },
};

function run(text, opts = {}) {
  return new TextRun({ text: String(text ?? ""), ...opts });
}

function sectionTitle(text) {
  return new Paragraph({
    spacing: { before: 200, after: 80 },
    border: { bottom: { style: BorderStyle.SINGLE, size: 6, color: ACCENT, space: 2 } },
    children: [run(text.toUpperCase(), { bold: true, color: ACCENT, size: 22 })],
  });
}

function bullet(text, after = 20) {
  return new Paragraph({
    numbering: { reference: "bullets", level: 0 },
    spacing: { after },
    children: [run(text)],
  });
}

function para(text, opts = {}) {
  return new Paragraph({
    spacing: { after: opts.after ?? 80, line: opts.line },
    alignment: opts.align,
    children: [run(text, opts.run || {})],
  });
}

// Line with a left part and a right-aligned part (dates, place).
function splitLine(left, right, leftOpts = {}) {
  return new Paragraph({
    spacing: { before: 80, after: 20 },
    tabStops: [{ type: TabStopType.RIGHT, position: TabStopPosition.MAX }],
    children: [run(left, { bold: true, ...leftOpts }), run(right ? `\t${right}` : "", { color: MUTED })],
  });
}

function dateRange(start, end) {
  if (!start && !end) return "";
  if (!end) return String(start);
  if (!start || String(start) === String(end)) return String(end);
  return `${start} - ${end}`;
}

function linkRun(url) {
  // Only http(s) links become clickable; anything else stays plain text.
  let href;
  try {
    const u = new URL(/^[a-z][a-z0-9+.-]*:/i.test(url) ? url : `https://${url}`);
    if (u.protocol !== "https:" && u.protocol !== "http:") return run(url, { color: MUTED });
    href = u.toString();
  } catch {
    return run(url, { color: MUTED });
  }
  return new ExternalHyperlink({
    link: href,
    children: [run(url, { color: ACCENT })],
  });
}

export function buildResume(cv) {
  const c = cv.contact || {};
  const children = [];

  children.push(
    new Paragraph({
      alignment: AlignmentType.CENTER,
      spacing: { after: 40 },
      children: [run(cv.name, { bold: true, size: 36, color: ACCENT })],
    })
  );
  if (cv.title) {
    children.push(
      new Paragraph({
        alignment: AlignmentType.CENTER,
        spacing: { after: 60 },
        children: [run(cv.title, { bold: true, size: 24 })],
      })
    );
  }
  const contactBits = [c.city, c.phone, c.email].filter(Boolean);
  const contactChildren = [];
  contactBits.forEach((b, i) => {
    if (i) contactChildren.push(run("  |  ", { color: MUTED }));
    contactChildren.push(run(b, { color: MUTED }));
  });
  (c.links || []).forEach((l) => {
    if (contactChildren.length) contactChildren.push(run("  |  ", { color: MUTED }));
    contactChildren.push(linkRun(l));
  });
  if (contactChildren.length) {
    children.push(
      new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 120 }, children: contactChildren })
    );
  }

  if (cv.summary) {
    children.push(sectionTitle("Profil"));
    children.push(para(cv.summary, { after: 60 }));
  }

  const sectionOrder = cv.section_order || ["skills", "experiences", "projects", "education", "certifications", "languages", "interests"];

  for (const key of sectionOrder) {
    if (key === "skills" && cv.skills?.length) {
      children.push(sectionTitle(cv.labels?.skills || "Compétences"));
      for (const s of cv.skills) {
        children.push(
          new Paragraph({
            spacing: { after: 40 },
            children: [run(`${s.category} : `, { bold: true }), run((s.items || []).join(", "))],
          })
        );
      }
    }
    if (key === "experiences" && cv.experiences?.length) {
      children.push(sectionTitle(cv.labels?.experiences || "Expériences professionnelles"));
      for (const e of cv.experiences) {
        children.push(splitLine(`${e.role}${e.company ? ` - ${e.company}` : ""}`, [e.location, dateRange(e.start, e.end)].filter(Boolean).join("  |  ")));
        if (e.context) children.push(para(e.context, { after: 20, run: { italics: true, color: MUTED } }));
        for (const b of e.bullets || []) children.push(bullet(b));
      }
    }
    if (key === "projects" && cv.projects?.length) {
      children.push(sectionTitle(cv.labels?.projects || "Projets"));
      for (const p of cv.projects) {
        children.push(splitLine(p.name, p.date || ""));
        if (p.context) children.push(para(p.context, { after: 20, run: { italics: true, color: MUTED } }));
        for (const b of p.bullets || []) children.push(bullet(b));
      }
    }
    if (key === "education" && cv.education?.length) {
      children.push(sectionTitle(cv.labels?.education || "Formation"));
      for (const ed of cv.education) {
        children.push(splitLine(`${ed.degree}${ed.school ? ` - ${ed.school}` : ""}`, [ed.location, dateRange(ed.start, ed.end)].filter(Boolean).join("  |  ")));
        if (ed.details) children.push(para(ed.details, { after: 20, run: { color: MUTED } }));
      }
    }
    if (key === "certifications" && cv.certifications?.length) {
      children.push(sectionTitle(cv.labels?.certifications || "Certifications"));
      for (const x of cv.certifications) children.push(bullet(x));
    }
    if (key === "languages" && cv.languages?.length) {
      children.push(sectionTitle(cv.labels?.languages || "Langues"));
      children.push(para(cv.languages.join("  |  ")));
    }
    if (key === "interests" && cv.interests?.length) {
      children.push(sectionTitle(cv.labels?.interests || "Centres d'intérêt"));
      children.push(para(cv.interests.join("  |  ")));
    }
  }

  return new Document({
    creator: cv.name,
    title: `CV - ${cv.name}`,
    styles: baseStyles,
    numbering,
    sections: [{ properties: page, children }],
  });
}

export function buildLetter(l) {
  const s = l.sender || {};
  const r = l.recipient || {};
  const children = [];
  const line = (t, o = {}) => para(t, { after: 0, ...o });

  [s.name, s.address, s.phone, s.email].filter(Boolean).forEach((t, i) =>
    children.push(line(t, { run: i === 0 ? { bold: true } : {} }))
  );
  children.push(para("", { after: 120 }));

  [r.contact, r.company, r.address].filter(Boolean).forEach((t) =>
    children.push(line(t, { align: AlignmentType.RIGHT }))
  );
  children.push(para("", { after: 60 }));
  children.push(para(`${l.city ? `${l.city}, le ` : "Le "}${l.date || new Date().toLocaleDateString("fr-FR", { day: "numeric", month: "long", year: "numeric" })}`, { align: AlignmentType.RIGHT, after: 240 }));

  if (l.subject) {
    children.push(
      new Paragraph({ spacing: { after: 240 }, children: [run("Objet : ", { bold: true }), run(l.subject)] })
    );
  }
  children.push(para(l.salutation || "Madame, Monsieur,", { after: 160 }));
  for (const p of l.paragraphs || []) {
    children.push(para(p, { after: 160, align: AlignmentType.JUSTIFIED, line: 276 }));
  }
  if (l.closing) children.push(para(l.closing, { after: 360, align: AlignmentType.JUSTIFIED }));
  children.push(para(l.signature || s.name || "", { align: AlignmentType.RIGHT, run: { bold: true } }));

  return new Document({
    creator: s.name,
    title: `Lettre de motivation - ${r.company || ""}`,
    styles: baseStyles,
    numbering,
    sections: [
      {
        properties: { page: { ...page.page, margin: { top: 1134, bottom: 1134, left: 1247, right: 1247 } } },
        children,
      },
    ],
  });
}

export function buildPrep(p) {
  const children = [];
  children.push(
    new Paragraph({
      spacing: { after: 40 },
      children: [run("Préparation d'entretien", { bold: true, size: 32, color: ACCENT })],
    })
  );
  children.push(para([p.position, p.company].filter(Boolean).join(" - "), { run: { bold: true, size: 24 }, after: 160 }));

  if (p.company_summary) {
    children.push(sectionTitle("L'entreprise en bref"));
    children.push(para(p.company_summary));
  }
  if (p.pitch) {
    children.push(sectionTitle("Ton pitch (1 minute)"));
    children.push(para(p.pitch));
  }
  if (p.must_know?.length) {
    children.push(sectionTitle("Connaissances à maîtriser"));
    for (const k of p.must_know) {
      children.push(
        new Paragraph({
          spacing: { before: 80, after: 20 },
          children: [run(k.topic, { bold: true }), run(k.why ? `  (${k.why})` : "", { color: MUTED, italics: true })],
        })
      );
      for (const pt of k.key_points || []) children.push(bullet(pt));
    }
  }
  if (p.likely_questions?.length) {
    children.push(sectionTitle("Questions probables"));
    for (const q of p.likely_questions) {
      children.push(new Paragraph({ spacing: { before: 80, after: 20 }, children: [run(q.question, { bold: true })] }));
      if (q.angle) children.push(para(`Piste de réponse : ${q.angle}`, { after: 40, run: { color: MUTED } }));
    }
  }
  if (p.gaps_to_address?.length) {
    children.push(sectionTitle("Points faibles à préparer"));
    for (const g of p.gaps_to_address) {
      children.push(new Paragraph({ spacing: { before: 80, after: 20 }, children: [run(g.gap, { bold: true })] }));
      if (g.answer) children.push(para(g.answer, { after: 40 }));
    }
  }
  if (p.questions_to_ask?.length) {
    children.push(sectionTitle("Questions à poser au recruteur"));
    for (const q of p.questions_to_ask) children.push(bullet(q));
  }
  if (p.checklist?.length) {
    children.push(sectionTitle("Checklist veille d'entretien"));
    for (const c of p.checklist) children.push(bullet(`[ ] ${c}`));
  }

  return new Document({
    title: `Préparation entretien - ${p.company || ""}`,
    styles: baseStyles,
    numbering,
    sections: [{ properties: page, children }],
  });
}

export async function toBuffer(doc) {
  return Packer.toBuffer(doc);
}
