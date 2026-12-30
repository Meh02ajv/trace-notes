import { useState } from 'react'
import { ArrowRight, Eye, EyeOff, FileText, Search, ShieldCheck, Upload } from './Icons'
import { api } from '../api'
import { siteConfig } from '../siteConfig'

const copy = {
  en: { login: 'Log in', create: 'Create account', pricing: 'Pricing', privacy: 'Privacy', headline: 'Notes that understand how you actually talk', support: 'Record or upload a lecture or meeting. Get a transcript, a summary and answers linked to the exact moment.', trial: 'Try one upload without an account' },
  fr: { login: 'Se connecter', create: 'Créer un compte', pricing: 'Tarifs', privacy: 'Confidentialité', headline: 'Des notes qui comprennent votre façon de parler', support: 'Enregistrez ou téléversez un cours ou une réunion. Obtenez une transcription, un résumé et des réponses liées au moment exact.', trial: 'Essayer un téléversement sans compte' }
}

const legal = {
  privacy: { title: 'Privacy Policy', sections: [['Controller', `${siteConfig.controllerName}, ${siteConfig.controllerEmail}. DPC registration: ${siteConfig.dpcRegistration}.`], ['Data and purpose', 'Account details, consent records, recordings, uploads, transcripts, outputs, settings, security logs and usage events are processed to provide and secure the service. User content is not used to train models.'], ['Processors', `Configured processors: ${siteConfig.processors.join(', ')}.`], ['Retention', 'Security logs: up to 90 days. Audio: deleted after processing when enabled. Transcripts and outputs: retained until deleted by the account owner. IndexedDB chunks: deleted after server acknowledgement.'], ['Your rights', 'You can correct transcripts, export all account data, change retention preferences and delete your account from Settings. Contact the controller for unresolved requests.']] },
  terms: { title: 'Terms and Conditions', sections: [['Permission', 'Record or upload content only with the required permission.'], ['Accuracy', 'Transcripts and generated outputs can contain errors. Verify important points against the source.'], ['Refunds', 'No paid checkout is enabled. Before paid plans launch, applicable withdrawal and refund periods must be published at checkout.'], ['Closure', 'You may export your information and delete your account and stored files from Settings.']] },
  cookies: { title: 'Cookie and Local Storage Policy', sections: [['Storage', 'The local MVP uses no advertising or analytics cookies. Theme and the persistent login credential are stored in localStorage.'], ['IndexedDB', 'Live audio chunks are stored temporarily in IndexedDB and removed after acknowledgement.'], ['Third parties', 'Inter is self-hosted. Public pages make no Google Fonts, social-widget or advertising requests.']] }
}

export function PublicPage({ type, navigate, onAuth, locale = 'en', setLocale }) {
  const c = copy[locale] || copy.en
  if (legal[type]) {
    const item = legal[type]
    return <Shell navigate={navigate} locale={locale} setLocale={setLocale}><article className="legal-page"><h1>{item.title}</h1><p>Last updated: 11 December 2026</p>{item.sections.map(([heading, body]) => <section key={heading}><h2>{heading}</h2><p>{body}</p></section>)}</article></Shell>
  }
  if (type === 'consent') return <Shell navigate={navigate} locale={locale} setLocale={setLocale}><article className="legal-page"><h1>Recording consent notice</h1><p>The meeting organizer is using Trace Notes to record this session.</p><h2>What may be captured</h2><p>Audio, transcript text, timestamps, speaker labels and marked moments.</p><h2>Purpose and retention</h2><p>The source creates traceable notes and is not used for model training. Audio is deleted after processing when enabled.</p><h2>Your choice</h2><p>If you do not consent, tell the organizer before recording and request a non-recorded alternative.</p></article></Shell>
  if (type === 'signup') return <Signup navigate={navigate} onAuth={onAuth} locale={locale} setLocale={setLocale} />
  if (type === 'login') return <Login navigate={navigate} onAuth={onAuth} locale={locale} setLocale={setLocale} />
  if (type === 'trial') return <Trial navigate={navigate} locale={locale} setLocale={setLocale} />
  if (type === 'pricing') return <Shell navigate={navigate} locale={locale} setLocale={setLocale}><main className="public-main"><h1>{c.pricing}</h1><p>Prices are not published because provider-cost and willingness-to-pay validation is incomplete.</p><div className="pricing-grid">{['Free', 'Student', 'Professional'].map(plan => <article className="card" key={plan}><h2>{plan}</h2><p>Usage-based features with source-linked outputs.</p><button className="secondary-button" onClick={() => navigate('/signup')}>Choose {plan}</button></article>)}</div></main></Shell>
  if (type === '404') return <Shell navigate={navigate} locale={locale} setLocale={setLocale}><main className="auth-card"><h1>Page not found</h1><button className="primary-button" onClick={() => navigate('/')}>Go home</button></main></Shell>
  return <Shell navigate={navigate} locale={locale} setLocale={setLocale}><main className="public-main"><section className="hero"><div><p className="eyebrow">Source-linked notes</p><h1>{c.headline}</h1><p>{c.support}</p><div><button className="primary-button" onClick={() => navigate('/trial')}>{c.trial}</button><button className="secondary-button" onClick={() => navigate('/signup')}>{c.create}</button></div></div><div className="product-preview card"><FileText/><h2>Every claim has a source</h2><p>Review exact transcript passages and timestamps.</p></div></section><section><h2>How it works</h2><div className="three-grid">{[[Upload, 'Record or upload'], [Search, 'Review and edit'], [ArrowRight, 'Ask and export']].map(([Icon, title]) => <article className="card" key={title}><Icon/><h3>{title}</h3><p>Move from source material to verifiable notes.</p></article>)}</div></section><section className="trust"><ShieldCheck/><div><h2>Private by default</h2><p>Consent tools, configurable retention and no training on your content.</p></div></section></main></Shell>
}

function PasswordField({ label = 'Password', value, onChange, autoComplete, minLength }) {
  const [show, setShow] = useState(false)
  return <label>{label}<div className="password-field"><input type={show ? 'text' : 'password'} required minLength={minLength} autoComplete={autoComplete} value={value} onChange={onChange}/><button type="button" className="password-toggle" aria-label={show ? 'Hide password' : 'Show password'} onClick={() => setShow(s => !s)}>{show ? <EyeOff/> : <Eye/>}</button></div></label>
}

function Signup({ navigate, onAuth, locale, setLocale }) {
  const [form, setForm] = useState({ email: '', password: '', name: '', over_18: false, accept_terms: false, marketing_opt_in: false })
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const update = (key, value) => setForm(current => ({ ...current, [key]: value }))
  const submit = async event => { event.preventDefault(); setBusy(true); try { onAuth(await api.signup(form)) } catch (err) { setError(err.message) } finally { setBusy(false) } }
  return <Shell navigate={navigate} locale={locale} setLocale={setLocale}><main className="auth-card card"><h1>Create account</h1><form onSubmit={submit}><label>Email<input type="email" required autoComplete="email" value={form.email} onChange={e => update('email', e.target.value)}/></label><label>Optional name<input autoComplete="name" value={form.name} onChange={e => update('name', e.target.value)}/></label><PasswordField minLength="12" autoComplete="new-password" value={form.password} onChange={e => update('password', e.target.value)}/><p className="helper">At least 12 characters.</p><fieldset><legend>Are you 18 or older?</legend><label><input type="radio" name="age" onChange={() => update('over_18', true)}/> Yes</label><label><input type="radio" name="age" onChange={() => update('over_18', false)}/> No</label></fieldset><label className="consent-check"><input type="checkbox" checked={form.accept_terms} onChange={e => update('accept_terms', e.target.checked)}/><span>I accept the Terms and Privacy Policy.</span></label><label className="consent-check"><input type="checkbox" checked={form.marketing_opt_in} onChange={e => update('marketing_opt_in', e.target.checked)}/><span>Send optional product news.</span></label>{error&&<p className="field-error">{error}</p>}<button className="primary-button" disabled={busy}>{busy ? 'Creating…' : 'Create account'}</button></form></main></Shell>
}

function Login({ navigate, onAuth, locale, setLocale }) {
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const submit = async event => { event.preventDefault(); setBusy(true); try { onAuth(await api.login({ email, password })) } catch (err) { setError(err.message) } finally { setBusy(false) } }
  return <Shell navigate={navigate} locale={locale} setLocale={setLocale}><main className="auth-card card"><h1>Log in</h1><form onSubmit={submit}><label>Email<input type="email" required autoComplete="email" value={email} onChange={e => setEmail(e.target.value)}/></label><PasswordField autoComplete="current-password" value={password} onChange={e => setPassword(e.target.value)}/>{error&&<p className="field-error">{error}</p>}<button className="primary-button" disabled={busy}>{busy ? 'Signing in…' : 'Log in'}</button></form><button className="text-button" onClick={() => navigate('/signup')}>Create an account</button></main></Shell>
}

function Trial({ navigate, locale, setLocale }) {
  const [file, setFile] = useState(null)
  const [consent, setConsent] = useState(false)
  const [result, setResult] = useState(null)
  const [error, setError] = useState('')
  const submit = async () => { try { setResult(await api.trialUpload(file, consent)) } catch (err) { setError(err.message) } }
  return <Shell navigate={navigate} locale={locale} setLocale={setLocale}><main className="auth-card card"><h1>Try one upload</h1><label>Choose a file<input type="file" accept=".mp3,.wav,.m4a,.pdf,.pptx" onChange={e => setFile(e.target.files?.[0] || null)}/></label><label className="consent-check"><input type="checkbox" checked={consent} onChange={e => setConsent(e.target.checked)}/><span>I have permission to upload this content.</span></label>{error&&<p className="field-error">{error}</p>}{result&&<p className="success-message">{result.message}</p>}<button className="primary-button" disabled={!file||!consent} onClick={submit}>Validate upload</button></main></Shell>
}

function Shell({ children, navigate, locale, setLocale }) {
  const c = copy[locale] || copy.en
  return <div><a className="skip-link" href="#public-main">Skip to content</a><header className="public-header"><button className="wordmark" onClick={() => navigate('/')}>Trace Notes</button><nav><a href="/pricing/">{c.pricing}</a><a href="/privacy/">{c.privacy}</a><label><span className="sr-only">Language</span><select value={locale} onChange={e => setLocale?.(e.target.value)}><option value="en">English</option><option value="fr">Français</option></select></label><button className="secondary-button" onClick={() => navigate('/login')}>{c.login}</button></nav></header><div id="public-main">{children}</div><footer className="public-footer"><a href="/privacy/">Privacy Policy</a><a href="/terms/">Terms</a><a href="/cookies/">Cookie Policy</a><a href={`mailto:${siteConfig.controllerEmail}`}>{siteConfig.controllerEmail}</a></footer></div>
}
