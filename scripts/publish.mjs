// Publica en Instagram los posteos de queue/ con approved:true. Máximo 1 por corrida.
// Formato de queue/<id>.json: { "caption": "...", "image": "media/x.jpg", "approved": true }
// DRY_RUN=1 valida y no publica.
import { readdirSync, readFileSync, writeFileSync, unlinkSync, mkdirSync, existsSync } from 'node:fs';

const { IG_TOKEN, IG_USER_ID, GITHUB_REPOSITORY, DRY_RUN } = process.env;
const API = 'https://graph.facebook.com/v21.0';
if (!IG_TOKEN || !IG_USER_ID) throw new Error('faltan IG_TOKEN / IG_USER_ID');

const call = async (path, body) => {
  const res = await fetch(`${API}/${path}`, {
    method: body ? 'POST' : 'GET',
    headers: { authorization: `Bearer ${IG_TOKEN}`, ...(body && { 'content-type': 'application/json' }) },
    body: body && JSON.stringify(body),
  });
  const json = await res.json();
  if (json.error) throw new Error(`${path}: ${json.error.message}`);
  return json;
};

mkdirSync('published', { recursive: true });
const file = existsSync('queue') ? readdirSync('queue').filter(f => f.endsWith('.json')).sort()
  .find(f => JSON.parse(readFileSync(`queue/${f}`, 'utf8')).approved === true) : null;
if (!file) { console.log('nada aprobado en queue/'); process.exit(0); }

const post = JSON.parse(readFileSync(`queue/${file}`, 'utf8'));
const hashtags = (post.caption.match(/#\w+/g) || []).length;
if (!post.caption || post.caption.length > 2200 || hashtags > 30) throw new Error(`${file}: caption inválido`);
const imageUrl = post.image.startsWith('http') ? post.image
  : `https://raw.githubusercontent.com/${GITHUB_REPOSITORY}/main/${post.image}`;
if (!/\.jpe?g(\?|$)/i.test(imageUrl)) throw new Error(`${file}: Instagram pide JPEG`);

if (DRY_RUN) { console.log(`DRY_RUN ok: ${file}\n${imageUrl}\n${post.caption.slice(0, 120)}…`); process.exit(0); }

const { id: creation } = await call(`${IG_USER_ID}/media`, { image_url: imageUrl, caption: post.caption });
for (let i = 0; i < 10; i++) { // ponytail: espera simple, imágenes suelen estar listas al instante
  const { status_code } = await call(`${creation}?fields=status_code`);
  if (status_code === 'FINISHED') break;
  if (status_code === 'ERROR' || i === 9) throw new Error(`${file}: contenedor ${status_code}`);
  await new Promise(r => setTimeout(r, 3000));
}
const { id: mediaId } = await call(`${IG_USER_ID}/media_publish`, { creation_id: creation });
writeFileSync(`published/${file}`, JSON.stringify({ ...post, mediaId, publishedAt: new Date().toISOString() }, null, 2));
unlinkSync(`queue/${file}`);
console.log(`publicado ${file} -> ${mediaId}`);
