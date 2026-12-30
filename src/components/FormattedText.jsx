import katex from 'katex'
import 'katex/dist/katex.min.css'

function renderMath(tex, displayMode) {
  try {
    return katex.renderToString(tex.trim(), { displayMode, throwOnError: false })
  } catch {
    return tex
  }
}

export function FormattedText({ text }) {
  if (!text) return null
  const parts = String(text).split(/(```[\s\S]*?```|\$\$[\s\S]*?\$\$|\\\[[\s\S]*?\\\]|`[^`\n]+`|\$[^$\n]+\$|\\\([\s\S]*?\\\))/g)
  return (
    <>
      {parts.map((part, i) => {
        if (!part) return null
        if (part.startsWith('```') && part.endsWith('```')) {
          const body = part.slice(3, -3).replace(/^[a-zA-Z0-9_+-]+\n/, '')
          return <pre key={i} className="code-block"><code>{body}</code></pre>
        }
        if ((part.startsWith('$$') && part.endsWith('$$')) || (part.startsWith('\\[') && part.endsWith('\\]'))) {
          const tex = part.slice(2, -2)
          return <span key={i} className="math-block" dangerouslySetInnerHTML={{ __html: renderMath(tex, true) }} />
        }
        if ((part.startsWith('$') && part.endsWith('$')) || (part.startsWith('\\(') && part.endsWith('\\)'))) {
          const tex = part.startsWith('$') ? part.slice(1, -1) : part.slice(2, -2)
          return <span key={i} dangerouslySetInnerHTML={{ __html: renderMath(tex, false) }} />
        }
        if (part.startsWith('`') && part.endsWith('`')) {
          return <code key={i} className="inline-code">{part.slice(1, -1)}</code>
        }
        return <span key={i}>{part}</span>
      })}
    </>
  )
}
