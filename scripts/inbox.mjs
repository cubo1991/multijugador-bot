// Junta noticias de RSS y deja las candidatas en inbox/<fecha>.md. Sin IA: solo filtro y puntaje simple.
import { readFileSync, writeFileSync, mkdirSync, existsSync } from 'node:fs';

const FEEDS = {
  'IGN España': 'https://es.ign.com/feed.xml',
  'Eurogamer España': 'https://www.eurogamer.es/feed',
  'PlayStation Blog': 'https://blog.es.playstation.com/feed/',
  'Nintenderos': 'https://www.nintenderos.com/feed/',
};
// ponytail: puntaje por palabras clave, subir a algo mejor si las candidatas salen flojas
const HOT = /anunci|tráiler|trailer|fecha de (lanzamiento|salida)|gratis|dlc|temporada|remake|remaster|state of play|direct|showcase|confirmad|filtra|nuevo juego|secuela/i;
const MAX_AGE_H = 48;
const TOP = 10;

const tag = (s, t) => {
  const m = s.match(new RegExp(`<${t}[^>]*>([\\s\\S]*?)</${t}>`, 'i'));
  if (!m) return '';
  return m[1].replace(/<!\[CDATA\[|\]\]>/g, '').replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/<[^>]+>/g, ' ').replace(/&amp;/g, '&').replace(/&quot;/g, '"').replace(/&#8217;|&#039;/g, "'").replace(/\s+/g, ' ').trim();
};

const seenFile = 'state/seen.json';
mkdirSync('state', { recursive: true });
mkdirSync('inbox', { recursive: true });
const seen = new Set(existsSync(seenFile) ? JSON.parse(readFileSync(seenFile, 'utf8')) : []);

const items = [];
for (const [source, url] of Object.entries(FEEDS)) {
  try {
    const res = await fetch(url, { headers: { 'user-agent': 'Mozilla/5.0' }, signal: AbortSignal.timeout(20000) });
    const xml = await res.text();
    for (const raw of xml.split(/<item[ >]/i).slice(1)) {
      const link = tag(raw, 'link') || tag(raw, 'guid');
      const date = new Date(tag(raw, 'pubDate'));
      if (!link || isNaN(date) || (Date.now() - date) / 36e5 > MAX_AGE_H || seen.has(link)) continue;
      const title = tag(raw, 'title');
      const summary = tag(raw, 'description').slice(0, 280);
      items.push({ source, title, link, date, summary, score: (HOT.test(title) ? 2 : 0) + (HOT.test(summary) ? 1 : 0) });
    }
  } catch (e) {
    console.error(`feed falló: ${source}: ${e.message}`);
  }
}

items.sort((a, b) => b.score - a.score || b.date - a.date);
const top = items.slice(0, TOP);
if (!top.length) { console.log('sin candidatas nuevas'); process.exit(0); }

const day = new Date().toISOString().slice(0, 10);
const md = `# Candidatas ${day}\n\n` + top.map((i, n) =>
  `## ${n + 1}. ${i.title}\n- Fuente: ${i.source} · ${i.date.toISOString().slice(0, 16).replace('T', ' ')} UTC · puntaje ${i.score}\n- ${i.link}\n- ${i.summary}\n`).join('\n');
writeFileSync(`inbox/${day}.md`, md);
for (const i of items) seen.add(i.link);
writeFileSync(seenFile, JSON.stringify([...seen].slice(-2000), null, 1));
console.log(`${top.length} candidatas en inbox/${day}.md`);
