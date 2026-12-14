/* Module 1 : Ingestion du showlist (.csv) et appariement des fichiers MP3 (Web). */
(function (globalScope) {
  function parseDuration(text) {
    const clean = (text || "").trim();
    if (!clean) return null;
    const parts = clean.split(":");
    if (parts.length === 3) return Number(parts[0]) * 3600 + Number(parts[1]) * 60 + Number(parts[2]);
    if (parts.length === 2) return Number(parts[0]) * 60 + Number(parts[1]);
    return Number(clean);
  }

  function decodeCsvBuffer(buffer) {
    try {
      return new TextDecoder("utf-8", { fatal: true }).decode(buffer).replace(/^\uFEFF/, "");
    } catch (_err) {
      return new TextDecoder("windows-1252").decode(buffer);
    }
  }

  function splitCsvLine(line, sep) {
    const out = [];
    let cur = "", inQuotes = false;
    for (let i = 0; i < line.length; i += 1) {
      const ch = line[i];
      if (ch === '"') inQuotes = !inQuotes;
      else if (ch === sep && !inQuotes) { out.push(cur.trim()); cur = ""; }
      else cur += ch;
    }
    out.push(cur.trim());
    return out;
  }

  function buildShowlist(csvText, mp3Entries, folderName, csvName) {
    const rawLines = csvText.split(/\r?\n/);
    const first = rawLines[0] || "";
    const sep = (first.split(";").length >= first.split(",").length) ? ";" : ",";
    const rows = rawLines.map((l) => splitCsvLine(l, sep)).filter((r) => r.some(Boolean));
    const mp3Index = {};
    for (const item of [...mp3Entries].sort((a, b) => a.name.localeCompare(b.name))) {
      if (!item.name.toLowerCase().endsWith(".mp3") || !/^\d{2}/.test(item.name)) continue;
      const key = item.name.slice(0, 2);
      if (!mp3Index[key]) mp3Index[key] = [];
      mp3Index[key].push(item);
    }
    const infos = { title: folderName || "Showtime", date: "", venue: "" };
    let startIdx = 0, lastArtist = "";
    for (let i = 0; i < rows.length; i += 1) {
      const head = (rows[i][0] || "").toLowerCase(), val = rows[i][1] || "";
      if (head.includes("nom du spectacle") && val) infos.title = val;
      else if (head.includes("date du spectacle") && val) infos.date = val;
      else if (head.includes("lieu du spectacle") && val) infos.venue = val;
      else if (head === "#" || rows[i].some((c) => c.toLowerCase() === "artiste")) {
        startIdx = i + 1;
        break;
      }
    }
    const cues = [];
    for (const row of rows.slice(startIdx)) {
      const [seqRaw = "", artist = "", title = "", durTxt = ""] = row;
      if (!seqRaw && !artist && !title) continue;
      const duration_s = parseDuration(durTxt), up = artist.toUpperCase();
      if (up.includes("**ANIMATION**") || up.includes("**ENTRACTE**")) {
        const kind = up.includes("ENTRACTE") ? "entracte" : "animation";
        cues.push({ seq: "—", kind, artist, title: title || lastArtist, duration_s,
                    mp3_path: null, filename: "", status: "NO_AUDIO", alert: "" });
        continue;
      }
      const seq = /^\d+$/.test(seqRaw) ? seqRaw.padStart(2, "0") : seqRaw;
      if (artist && !up.includes("**INTRO**")) lastArtist = artist;
      const matches = mp3Index[seq] || [];
      if (matches.length === 1) {
        cues.push({ seq, kind: "audio", artist, title, duration_s,
                    mp3_path: matches[0].url, filename: matches[0].name, status: "OK", alert: "" });
      } else {
        const isDup = matches.length > 1;
        cues.push({ seq, kind: "audio", artist, title, duration_s, mp3_path: null, filename: "",
                    status: isDup ? "DUPLICATE" : "MISSING",
                    alert: isDup ? "DOUBLON " + seq : "MP3 MANQUANT" });
      }
    }
    return { title: infos.title, date: infos.date, venue: infos.venue, csv_name: csvName, cues };
  }

  async function readFromDirHandle(dirHandle, prevUrls) {
    for (const u of prevUrls) URL.revokeObjectURL(u);
    const csvFiles = [], mp3s = [], urls = [];
    for await (const entry of dirHandle.values()) {
      if (entry.kind !== "file") continue;
      const low = entry.name.toLowerCase();
      if (low.endsWith(".csv")) csvFiles.push(await entry.getFile());
      else if (low.endsWith(".mp3")) {
        const f = await entry.getFile(), url = URL.createObjectURL(f);
        urls.push(url);
        mp3s.push({ name: entry.name, url });
      }
    }
    if (!csvFiles.length) throw new Error("Aucun fichier .csv trouve dans le dossier.");
    if (csvFiles.length > 1) throw new Error("Plusieurs fichiers .csv trouvés : 1 seul showlist par dossier.");
    const csvFile = csvFiles[0];
    const text = decodeCsvBuffer(await csvFile.arrayBuffer());
    return { show: buildShowlist(text, mp3s, dirHandle.name, csvFile.name), urls };
  }

  async function readFromFileList(fileList, prevUrls) {
    for (const u of prevUrls) URL.revokeObjectURL(u);
    const files = [...fileList].sort((a, b) => a.name.localeCompare(b.name));
    const csvFiles = files.filter((f) => f.name.toLowerCase().endsWith(".csv"));
    if (!csvFiles.length) throw new Error("Aucun fichier .csv trouve dans la selection.");
    if (csvFiles.length > 1) throw new Error("Plusieurs fichiers .csv trouvés : 1 seul showlist par dossier.");
    const csvFile = csvFiles[0];
    const mp3s = [], urls = [];
    for (const f of files) {
      if (f.name.toLowerCase().endsWith(".mp3")) {
        const url = URL.createObjectURL(f);
        urls.push(url);
        mp3s.push({ name: f.name, url });
      }
    }
    const rel = (csvFile.webkitRelativePath || "").split("/")[0];
    const text = decodeCsvBuffer(await csvFile.arrayBuffer());
    return { show: buildShowlist(text, mp3s, rel || "Show", csvFile.name), urls };
  }

  const api = { parseDuration, decodeCsvBuffer, buildShowlist, readFromDirHandle, readFromFileList };
  if (typeof module !== "undefined") module.exports = api;
  else globalScope.M1Showlist = api;
}(typeof window !== "undefined" ? window : globalThis));
