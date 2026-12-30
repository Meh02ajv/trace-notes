import { mkdir, writeFile } from 'node:fs/promises'
import { resolve } from 'node:path'

const root = resolve(import.meta.dirname, '..')
const publicDir = resolve(root, 'public')
const baseUrl = (process.env.SITE_BASE_URL || process.env.VITE_SITE_BASE_URL || 'http://localhost:5173').replace(/\/$/, '')
const controllerName = process.env.CONTROLLER_NAME || process.env.VITE_CONTROLLER_NAME || 'Trace Notes local operator'
const controllerEmail = process.env.CONTROLLER_EMAIL || process.env.VITE_CONTROLLER_EMAIL || 'privacy@localhost.invalid'
const dpcRegistration = process.env.DPC_REGISTRATION_NUMBER || process.env.VITE_DPC_REGISTRATION || 'Pending before launch'
const processors = (process.env.PROCESSORS || process.env.VITE_PROCESSORS || 'No external providers configured').split('|').join(', ')
const disclosure = '<meta content="Made with AI" name="MSRAI_Label_c3feb43e-95d4-42a1-ae97-85d136991a95_AI_Disclosure"/>'
const escapeHtml = value => String(value).replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;').replaceAll('"', '&quot;')

const shell = (title, description, body) => `<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>${escapeHtml(title)}</title><meta name="description" content="${escapeHtml(description)}"><link rel="canonical" href="${baseUrl}${title === 'Trace Notes' ? '/' : `/${title.toLowerCase().split(' ')[0]}/`}">${disclosure}</head><body><main>${body}</main></body></html>\n`

const index = `<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="theme-color" content="#FAFAF7"><meta name="description" content="Trace Notes — lecture and meeting intelligence with source-linked answers."><link rel="manifest" href="/manifest.webmanifest"><link rel="icon" href="/icon.svg" type="image/svg+xml"><link rel="canonical" href="${baseUrl}/"><title>Trace Notes — Source-linked lecture and meeting notes</title><script type="application/ld+json">${JSON.stringify({'@context':'https://schema.org','@graph':[{'@type':'Organization','name':'Trace Notes','url':`${baseUrl}/`,'email':controllerEmail},{'@type':'SoftwareApplication','name':'Trace Notes','applicationCategory':'EducationalApplication','operatingSystem':'Web','description':'Lecture and meeting intelligence with source-linked transcripts, summaries and answers.'}]})}</script>${disclosure}</head><body><div id="root"><main><h1>Notes that understand how you actually talk</h1><p>Trace Notes turns permitted lecture and meeting recordings or uploads into source-linked transcripts, summaries and answers.</p><nav><a href="/pricing/">Pricing</a> <a href="/privacy/">Privacy Policy</a> <a href="/terms/">Terms and Conditions</a> <a href="/consent/">Recording consent</a></nav></main></div><script type="module" src="/src/main.jsx"></script></body></html>\n`

const pages = {
  privacy: shell('Privacy Policy — Trace Notes', 'Trace Notes privacy, retention, data rights and storage practices.', `<h1>Privacy Policy</h1><p>Last updated: 11 December 2026</p><h2>Controller</h2><p>${escapeHtml(controllerName)}, <a href="mailto:${escapeHtml(controllerEmail)}">${escapeHtml(controllerEmail)}</a>. DPC registration: ${escapeHtml(dpcRegistration)}.</p><h2>Data and purpose</h2><p>Account details, consent records, recordings, uploads, transcripts, outputs, settings, security logs and usage events are processed to provide and secure the service. User content is not used to train models.</p><h2>Processors</h2><p>${escapeHtml(processors)}.</p><h2>Retention</h2><p>Security logs are retained for up to 90 days. Audio is deleted after processing when enabled. Transcripts and outputs remain until deleted by the account owner. IndexedDB chunks are deleted after server acknowledgement.</p><h2>Your rights</h2><p>You can correct transcripts, export all account data, change retention preferences and delete your account in Settings.</p><p><a href="/">Return to Trace Notes</a></p>`),
  terms: shell('Terms — Trace Notes', 'Trace Notes terms and conditions.', '<h1>Terms and Conditions</h1><p>Last updated: 11 December 2026</p><h2>Permission</h2><p>Record or upload content only with the required permission.</p><h2>Accuracy</h2><p>Transcripts and generated outputs can contain errors. Verify important points against the source.</p><h2>Refunds</h2><p>No paid checkout is enabled. Before paid plans launch, applicable withdrawal and refund periods must be published at checkout.</p><h2>Account closure</h2><p>You may export your information and delete your account and stored files from Settings.</p><p><a href="/">Return to Trace Notes</a></p>'),
  cookies: shell('Cookies — Trace Notes', 'Trace Notes cookie and local-storage policy.', '<h1>Cookie and Local Storage Policy</h1><p>The local MVP uses no advertising or analytics cookies. Theme and the persistent login credential are stored in localStorage. Live audio chunks are stored temporarily in IndexedDB and removed after acknowledgement.</p><p><a href="/">Return to Trace Notes</a></p>'),
  consent: shell('Consent — Trace Notes', 'Trace Notes recording consent notice.', '<h1>Recording consent notice</h1><p>The meeting organizer is using Trace Notes to record this session.</p><h2>What may be captured</h2><p>Audio, transcript text, timestamps, speaker labels and marked moments.</p><h2>Your choice</h2><p>If you do not consent, tell the organizer before recording and request a non-recorded alternative.</p><p><a href="/privacy/">Read the Privacy Policy</a></p>'),
  pricing: shell('Pricing — Trace Notes', 'Trace Notes plan information.', '<h1>Trace Notes plans</h1><p>Free, Student and Professional plans are planned. Prices are not published because provider-cost and willingness-to-pay validation is incomplete.</p><p><a href="/">Return to Trace Notes</a></p>')
}

await writeFile(resolve(root, 'index.html'), index)
for (const [name, html] of Object.entries(pages)) {
  const directory = resolve(publicDir, name)
  await mkdir(directory, { recursive: true })
  await writeFile(resolve(directory, 'index.html'), html)
}
const routes = ['', 'pricing/', 'privacy/', 'terms/', 'cookies/', 'consent/']
await writeFile(resolve(publicDir, 'sitemap.xml'), `<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n${routes.map(route => `  <url><loc>${baseUrl}/${route}</loc></url>`).join('\n')}\n</urlset>\n`)
await writeFile(resolve(publicDir, 'robots.txt'), `User-agent: *\nAllow: /\nDisallow: /api/\nSitemap: ${baseUrl}/sitemap.xml\n`)
console.log(`Generated public metadata for ${baseUrl}`)
